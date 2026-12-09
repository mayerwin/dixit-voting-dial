@echo off
rem Dixit voting dial: pick the size, nozzle, plate and case materials; the file is checked, then opened in Bambu Studio.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0choose_print.ps1"
