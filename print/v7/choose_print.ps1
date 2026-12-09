# Dixit dial 1-10: choose size, nozzle and case materials; the file is checked, then opened in Bambu Studio.
# Start it with "Choose and open in Bambu Studio.bat" (same folder).
# Without the window (checks every file and lists it): powershell -NoProfile -File choose_print.ps1 -Test
# Only files that follow the v7 naming are offered, so a combination that was never sliced cannot be picked.
# Before opening, the file itself is read and must match the choice: H2C, nozzle size, plate (Textured PEI
# for *_PEI files, Cool Plate SuperTack for *_ST files), filament
# types, sliced; for a PLA + PETG mix also bed 60 C on both filaments and PLA at 230 C (Bambu's mixed recipe).
# The file must also be PRINT-READY (no model inside): Bambu Studio then opens it in Preview, cannot re-slice it,
# and prints exactly this G-code. A file with the model inside would be re-sliced after Sync with Studio's own
# filament presets, which silently drops settings such as bed 60 / PLA 230 (seen 2026-11-24).
param([string]$Folder = $PSScriptRoot, [switch]$Test)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem

$Studio = 'C:\Program Files\Bambu Studio\bambu-studio.exe'
$SizeText = @{ '100' = '100 %  (case 75 mm)'; '080' = '80 %  (case 60 mm)'; '070' = '70 %  (case 53 mm)' }
# file suffix -> plate in Studio, its bed-temperature key, the text shown
$PlateInfo = @{
    'PEI' = @{ Bed = 'Textured PEI Plate'; Key = 'textured_plate_temp'; Text = 'Textured PEI  (matte textured face)' }
    'ST'  = @{ Bed = 'Supertack Plate'; Key = 'supertack_plate_temp'; Text = 'Cool Plate SuperTack  (smooth face, best grip)' }
}

function Get-Prints {
    $list = @()
    foreach ($f in Get-ChildItem -LiteralPath $Folder -Filter '*.gcode.3mf') {
        $m = [regex]::Match($f.Name, '^dixit-dial10-v7-s(\d{3})_(disc|case)_(.+)_H2C-(0\.[24])_(PEI|ST)\.gcode\.3mf$')
        if (-not $m.Success) { continue }
        $part = $m.Groups[2].Value
        $tok = $m.Groups[3].Value
        if ($part -eq 'disc') {
            if ($tok -ne 'PETG-white-black') { continue }
            $body = 'PETG'; $letters = 'PETG'
        } else {
            $c = [regex]::Match($tok, '^(PLA|PETG)-black(?:_(PLA|PETG))?-white-logo$')
            if (-not $c.Success) { continue }
            $body = $c.Groups[1].Value
            if ($c.Groups[2].Success) { $letters = $c.Groups[2].Value } else { $letters = $body }
        }
        $list += [pscustomobject]@{ Path = $f.FullName; Name = $f.Name; Size = $m.Groups[1].Value; Part = $part
                                    Nozzle = $m.Groups[4].Value; Plate = $m.Groups[5].Value; Body = $body; Letters = $letters }
    }
    return $list
}

function Read-Entry($zip, [string]$name) {
    $e = $zip.GetEntry($name)
    if ($null -eq $e) { return $null }
    $r = New-Object IO.StreamReader($e.Open())
    try { return $r.ReadToEnd() } finally { $r.Close() }
}

function Test-Print($p) {
    # returns @{ Ok; Problems; Time; Weight }
    $probs = @()
    $time = '?'; $weight = '?'
    try {
        $zip = [IO.Compression.ZipFile]::OpenRead($p.Path)
        try {
            $cfgText = Read-Entry $zip 'Metadata/project_settings.config'
            $sliceText = Read-Entry $zip 'Metadata/slice_info.config'
            $sliced = $null -ne $zip.GetEntry('Metadata/plate_1.gcode')
            $modelText = Read-Entry $zip '3D/3dmodel.model'
        } finally { $zip.Dispose() }
    } catch {
        return @{ Ok = $false; Problems = @("cannot read the file (" + $_.Exception.Message + ")"); Time = $time; Weight = $weight }
    }
    if (-not $cfgText) { return @{ Ok = $false; Problems = @('no print settings inside the file'); Time = $time; Weight = $weight } }
    $cfg = $cfgText | ConvertFrom-Json
    if ($cfg.printer_model -ne 'Bambu Lab H2C') { $probs += "made for '$($cfg.printer_model)', not the H2C" }
    foreach ($d in @($cfg.nozzle_diameter)) {
        if ([double]$d -ne [double]$p.Nozzle) { $probs += "sliced for a $d mm nozzle, not $($p.Nozzle)" ; break }
    }
    $wantBed = $PlateInfo[$p.Plate].Bed
    if ($cfg.curr_bed_type -ne $wantBed) { $probs += "plate is '$($cfg.curr_bed_type)', not $wantBed" }
    $bk = $PlateInfo[$p.Plate].Key
    $types = @($cfg.filament_type)
    $want = @($p.Body, $p.Letters)
    if ($types.Count -ne 2 -or $types[0] -ne $want[0] -or $types[1] -ne $want[1]) {
        $probs += "filaments inside are " + ($types -join ' + ') + ", expected " + ($want -join ' + ')
    }
    if ($p.Body -ne $p.Letters) {
        for ($i = 0; $i -lt 2; $i++) {
            if (@($cfg.$bk)[$i] -ne '60' -or @($cfg."$($bk)_initial_layer")[$i] -ne '60') {
                $probs += "filament $($i + 1): bed is not 60 C (PLA + PETG needs 60 on both)"
            }
            if ($want[$i] -eq 'PLA') {
                $n = @($cfg.nozzle_temperature).Count / 2
                for ($k = $i * $n; $k -lt ($i + 1) * $n; $k++) {
                    if (@($cfg.nozzle_temperature)[$k] -ne '230' -or @($cfg.nozzle_temperature_initial_layer)[$k] -ne '230') {
                        $probs += "PLA nozzle is not 230 C"; break
                    }
                }
            }
        }
    }
    if (-not $sliced) { $probs += 'not sliced' }
    if ($null -eq $modelText -or $modelText -match '<object[ >]') {
        $probs += 'not print-ready: the model is inside, so Studio would re-slice it with its own presets'
    }
    # the parts inside must be this part at this size (objects are named disc_s080, cap_s080, base_s080)
    if ($p.Part -eq 'disc') { $wantObj = @("disc_s$($p.Size)") } else { $wantObj = @("base_s$($p.Size)", "cap_s$($p.Size)") }
    $objs = @()
    if ($sliceText) {
        try {
            $x = [xml]$sliceText
            foreach ($md in $x.config.plate.metadata) {
                if ($md.key -eq 'prediction') { $mins = [int][math]::Round([double]$md.value / 60); $time = '{0} h {1:00}' -f [math]::Floor($mins / 60), ($mins % 60) }
                if ($md.key -eq 'weight') { $weight = ('{0:0.0} g' -f [double]$md.value) }
            }
            $objs = @($x.config.plate.object | ForEach-Object { $_.name } | Sort-Object)
        } catch { }
    }
    if (($objs -join ',') -ne (($wantObj | Sort-Object) -join ',')) {
        $probs += "parts inside are '" + ($objs -join ', ') + "', expected '" + ($wantObj -join ', ') + "'"
    }
    return @{ Ok = ($probs.Count -eq 0); Problems = $probs; Time = $time; Weight = $weight }
}

function Get-CaseLabel($body, $letters) {
    if ($body -eq $letters) {
        if ($body -eq 'PETG') { return 'PETG case + PETG letters  (recommended)' }
        return "$body case + $letters letters"
    }
    return "$body case + $letters letters  (letters bond weakly)"
}

$Prints = Get-Prints

if ($Test) {
    foreach ($p in ($Prints | Sort-Object Size, Nozzle, Part, Body, Letters)) {
        $r = Test-Print $p
        $state = 'OK'
        if (-not $r.Ok) { $state = 'PROBLEM: ' + ($r.Problems -join '; ') }
        '{0,-70} {1,8} {2,8}  {3}' -f $p.Name, $r.Time, $r.Weight, $state
    }
    "files offered: $($Prints.Count)"
    exit 0
}

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()

$form = New-Object Windows.Forms.Form
$form.Text = 'Dixit dial 1-10: what to print'
$form.ClientSize = New-Object Drawing.Size(660, 680)
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.Font = New-Object Drawing.Font('Segoe UI', 10)

function New-Label([string]$text, [int]$x, [int]$y, [int]$w) {
    $l = New-Object Windows.Forms.Label
    $l.Text = $text; $l.Location = New-Object Drawing.Point($x, $y); $l.Size = New-Object Drawing.Size($w, 24)
    $form.Controls.Add($l); return $l
}
function New-Combo([int]$y) {
    $c = New-Object Windows.Forms.ComboBox
    $c.DropDownStyle = 'DropDownList'; $c.Location = New-Object Drawing.Point(150, $y); $c.Size = New-Object Drawing.Size(360, 28)
    $form.Controls.Add($c); return $c
}

[void](New-Label '1. Size' 20 23 120)
$cbSize = New-Combo 20
[void](New-Label '2. Nozzle' 20 63 120)
$cbNozzle = New-Combo 60
[void](New-Label '3. Plate' 20 103 120)
$cbPlate = New-Combo 100
[void](New-Label '4. Case' 20 143 120)
$cbCase = New-Combo 140
$lblNozzle = New-Label '' 150 172 480
$lblNozzle.ForeColor = [Drawing.Color]::DarkRed
$lblNozzle.Font = New-Object Drawing.Font('Segoe UI', 10, [Drawing.FontStyle]::Bold)

$btnDisc = New-Object Windows.Forms.Button
$btnDisc.Location = New-Object Drawing.Point(20, 205); $btnDisc.Size = New-Object Drawing.Size(300, 44)
$form.Controls.Add($btnDisc)
$btnCase = New-Object Windows.Forms.Button
$btnCase.Location = New-Object Drawing.Point(340, 205); $btnCase.Size = New-Object Drawing.Size(300, 44)
$form.Controls.Add($btnCase)

$txt = New-Object Windows.Forms.TextBox
$txt.Multiline = $true; $txt.ReadOnly = $true; $txt.ScrollBars = 'Vertical'; $txt.WordWrap = $true
$txt.Location = New-Object Drawing.Point(20, 262); $txt.Size = New-Object Drawing.Size(620, 400)
$txt.Font = New-Object Drawing.Font('Consolas', 9.5)
$txt.BackColor = [Drawing.Color]::White
$form.Controls.Add($txt)

$script:sizeVals = @(); $script:nozVals = @(); $script:plateVals = @(); $script:caseVals = @()
$script:disc = $null; $script:case = $null; $script:discRes = $null; $script:caseRes = $null

function Fill-Sizes {
    $script:sizeVals = @($Prints | Select-Object -ExpandProperty Size -Unique | Sort-Object -Descending)
    $cbSize.Items.Clear()
    foreach ($s in $script:sizeVals) { [void]$cbSize.Items.Add($SizeText[$s]) }
    $i = [array]::IndexOf($script:sizeVals, '080'); if ($i -lt 0) { $i = 0 }
    if ($cbSize.Items.Count -gt 0) { $cbSize.SelectedIndex = $i }
}
function Fill-Nozzles {
    $size = $script:sizeVals[$cbSize.SelectedIndex]
    $script:nozVals = @($Prints | Where-Object { $_.Size -eq $size } | Select-Object -ExpandProperty Nozzle -Unique | Sort-Object)
    $cbNozzle.Items.Clear()
    foreach ($n in $script:nozVals) { [void]$cbNozzle.Items.Add("$n mm") }
    if ($cbNozzle.Items.Count -gt 0) { $cbNozzle.SelectedIndex = 0 }
}
function Fill-Plates {
    $size = $script:sizeVals[$cbSize.SelectedIndex]; $noz = $script:nozVals[$cbNozzle.SelectedIndex]
    $script:plateVals = @($Prints | Where-Object { $_.Size -eq $size -and $_.Nozzle -eq $noz } | Select-Object -ExpandProperty Plate -Unique | Sort-Object)
    $cbPlate.Items.Clear()
    foreach ($pl in $script:plateVals) { [void]$cbPlate.Items.Add($PlateInfo[$pl].Text) }
    if ($cbPlate.Items.Count -gt 0) { $cbPlate.SelectedIndex = 0 }
}
function Fill-Cases {
    $size = $script:sizeVals[$cbSize.SelectedIndex]; $noz = $script:nozVals[$cbNozzle.SelectedIndex]
    $pl = $script:plateVals[$cbPlate.SelectedIndex]
    $lblNozzle.Text = "The printer needs $noz mm nozzles on BOTH sides."
    $cs = @($Prints | Where-Object { $_.Size -eq $size -and $_.Nozzle -eq $noz -and $_.Plate -eq $pl -and $_.Part -eq 'case' })
    $order = @{ 'PETG/PETG' = 0; 'PLA/PETG' = 1; 'PETG/PLA' = 2; 'PLA/PLA' = 3 }
    $script:caseVals = @($cs | Sort-Object { $order["$($_.Body)/$($_.Letters)"] })
    $cbCase.Items.Clear()
    foreach ($c in $script:caseVals) { [void]$cbCase.Items.Add((Get-CaseLabel $c.Body $c.Letters)) }
    if ($cbCase.Items.Count -gt 0) { $cbCase.SelectedIndex = 0 } else { Update-Info }
}
function Update-Info {
    $size = $script:sizeVals[$cbSize.SelectedIndex]; $noz = $script:nozVals[$cbNozzle.SelectedIndex]
    $pl = $script:plateVals[$cbPlate.SelectedIndex]
    $script:disc = $Prints | Where-Object { $_.Size -eq $size -and $_.Nozzle -eq $noz -and $_.Plate -eq $pl -and $_.Part -eq 'disc' } | Select-Object -First 1
    $script:case = $null
    if ($cbCase.SelectedIndex -ge 0) { $script:case = $script:caseVals[$cbCase.SelectedIndex] }
    $L = New-Object System.Collections.Generic.List[string]
    $L.Add("PRINTER: Bambu H2C, $noz mm nozzles on both sides, " + $PlateInfo[$pl].Bed + '.')
    $L.Add('PLATE: wash it with dish soap and warm water, rinse, dry; do not touch')
    $L.Add('  the surface after. The face of the dial prints on it.')
    if ($pl -eq 'ST') { $L.Add('  SuperTack: never clean it with acetone (it damages the coating).') }
    $L.Add('')
    $script:discRes = $null
    if ($script:disc) {
        $script:discRes = Test-Print $script:disc
        $L.Add('DISC  (white disc, black numbers)')
        $L.Add('  File:  ' + $script:disc.Name)
        $L.Add('  Time:  ' + $script:discRes.Time + ', ' + $script:discRes.Weight)
        $L.Add('  Load:  white PETG + black PETG')
        if ($script:discRes.Ok) { $L.Add('  Check: OK') } else { $L.Add('  Check: PROBLEM, will not open: ' + ($script:discRes.Problems -join '; ')) }
    } else { $L.Add('DISC: no file for this size and nozzle.') }
    $L.Add('')
    $script:caseRes = $null
    $mixed = $false
    if ($script:case) {
        $script:caseRes = Test-Print $script:case
        $mixed = $script:case.Body -ne $script:case.Letters
        $L.Add('CASE  (cap + base on one plate)')
        $L.Add('  File:  ' + $script:case.Name)
        $L.Add('  Time:  ' + $script:caseRes.Time + ', ' + $script:caseRes.Weight)
        $L.Add('  Load:  ' + $script:case.Body + ' in the case colour + white ' + $script:case.Letters + ' for the letters')
        if ($script:caseRes.Ok) { $L.Add('  Check: OK') } else { $L.Add('  Check: PROBLEM, will not open: ' + ($script:caseRes.Problems -join '; ')) }
    } else { $L.Add('CASE: no file for this size and nozzle.') }
    $L.Add('')
    $L.Add('IN BAMBU STUDIO (nothing to change):')
    $L.Add('  The file opens on the Preview tab, already sliced with the right')
    $L.Add('  settings. "Slice plate" is greyed out: that is normal.')
    $L.Add('  1. Click "Print plate".')
    $L.Add('  2. In "Send print job", under Filament, each box shows the filament')
    $L.Add('     type and colour of the file, and the AMS slot it will use.')
    $L.Add('     Check each one points to the right spool; click the small arrow')
    $L.Add('     next to the slot to pick another one.')
    $L.Add('  3. Click "Send".')
    $L.Add('  Do NOT click "Regroup and slice": that re-slices the plate with')
    $L.Add('  Studio''s default settings.')
    $L.Add('  Do NOT press "Sync info" (or sync filaments). Studio cannot change')
    $L.Add('  an already-sliced file, so Sync closes it and leaves an EMPTY plate,')
    $L.Add('  whether you then pick Save or Discard. If that happens, close that')
    $L.Add('  window and reopen the file from here. Sync is not needed: the Send')
    $L.Add('  window reads the printer''s nozzles and AMS by itself and blocks a')
    $L.Add('  nozzle mismatch.')
    if ($mixed) {
        $L.Add('')
        $L.Add('PLA + PETG: the file already prints with Bambu''s mixed settings')
        $L.Add('(bed 60 C, PLA at 230 C). Nothing to type.')
        $L.Add('(Bambu publishes this recipe for Textured PEI; on SuperTack the same')
        $L.Add('60 C is used.)')
        $L.Add('NOTE: PLA and PETG do not bond well to each other (Bambu says so);')
        $L.Add('the thin tips of the letters may lift over time. PETG + PETG is safer.')
    }
    $txt.Lines = $L.ToArray()
    $btnDisc.Text = 'Open DISC in Bambu Studio'
    $btnCase.Text = 'Open CASE in Bambu Studio'
    $btnDisc.Enabled = [bool]($script:disc -and $script:discRes.Ok)
    $btnCase.Enabled = [bool]($script:case -and $script:caseRes.Ok)
}
function Open-Print($p) {
    $r = Test-Print $p                                   # check again right before opening
    if (-not $r.Ok) {
        [void][Windows.Forms.MessageBox]::Show("Not opened:`n" + ($r.Problems -join "`n"), 'Dixit dial', 'OK', 'Error'); return
    }
    if (Test-Path -LiteralPath $Studio) { Start-Process -FilePath $Studio -ArgumentList ('"' + $p.Path + '"') }
    else { Start-Process -FilePath $p.Path }
}

$cbSize.add_SelectedIndexChanged({ try { Fill-Nozzles } catch { $txt.Text = $_.Exception.Message } })
$cbNozzle.add_SelectedIndexChanged({ try { Fill-Plates } catch { $txt.Text = $_.Exception.Message } })
$cbPlate.add_SelectedIndexChanged({ try { Fill-Cases } catch { $txt.Text = $_.Exception.Message } })
$cbCase.add_SelectedIndexChanged({ try { Update-Info } catch { $txt.Text = $_.Exception.Message } })
$btnDisc.add_Click({ if ($script:disc) { Open-Print $script:disc } })
$btnCase.add_Click({ if ($script:case) { Open-Print $script:case } })

if ($Prints.Count -eq 0) { $txt.Text = "No dial print files found in $Folder" } else { Fill-Sizes }
[void]$form.ShowDialog()
