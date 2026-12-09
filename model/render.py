"""Blender Workbench previews: OUT=<dir> blender -b -P render.py -- 1,8,10
Writes render_disc_top.png, render_assembly_<n>.png (window at the top) and render_window_<n>.png (close-up)."""
import bpy, sys, math, os
from mathutils import Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SHOWS = [int(x) for x in (argv[0] if argv else "10").split(",")]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, os.environ.get("OUT", "out"))
R_NUM = float(os.environ.get("R_NUM", 24.8))
SC = float(os.environ.get("S", 1.0))
N = dict(disc=os.environ.get("N_DISC", "disc10_body"), nums=os.environ.get("N_NUMS", "disc10_numbers"), cap=os.environ.get("N_CAP", "cap10"), base=os.environ.get("N_BASE", "base"), logo=os.environ.get("N_LOGO", ""))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.view_settings.view_transform = "Standard"   # true colours (AgX greys the white)
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "MATERIAL"
sc.display.shading.show_cavity = True
sc.display.shading.cavity_type = "BOTH"
sc.world = bpy.data.worlds.new("w")
sc.world.color = (0.93, 0.93, 0.93)


def load(name, color):
    bpy.ops.wm.stl_import(filepath=os.path.join(OUT, name + ".stl"))
    o = bpy.context.selected_objects[0]
    m = bpy.data.materials.new(name)
    m.diffuse_color = color
    o.data.materials.append(m)
    return o


def cam(loc, rot, ortho=None, res=1000):
    if sc.camera:
        bpy.data.objects.remove(sc.camera)
    c = bpy.data.cameras.new("c")
    if ortho:
        c.type = "ORTHO"; c.ortho_scale = ortho
    else:
        c.lens = 60
    o = bpy.data.objects.new("c", c)
    sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    sc.camera = o
    sc.render.resolution_x = sc.render.resolution_y = res


def shot(fn):
    sc.render.filepath = os.path.join(OUT, fn)
    bpy.ops.render.render(write_still=True)


WHITE, BLACK, YEL, GREY = (0.95, 0.94, 0.9, 1), (0.04, 0.04, 0.04, 1), (0.98, 0.78, 0.08, 1), (0.6, 0.6, 0.62, 1)
body = load(N["disc"], WHITE)
nums = load(N["nums"], BLACK)
cam((0, 0, 100), (0, 0, 0), ortho=72 * SC)
shot("render_disc_top.png")
M0 = [body.matrix_world.copy(), nums.matrix_world.copy()]
cap = load(N["cap"], (0.05, 0.05, 0.05, 1) if N["logo"] else YEL)
Z_OUT = (2.9 + 0.39 + 1.68) * SC
caps = [cap] + ([load(N["logo"], WHITE)] if N["logo"] else [])
for cap in caps:
  cap.matrix_world = Matrix.Translation((0, 0, Z_OUT)) @ Matrix.Rotation(math.pi, 4, "X")
base = load(N["base"], GREY)
base.matrix_world = Matrix.Translation((0, 0, -1.7 * SC)) @ base.matrix_world
TOPVIEW = (0, 0, math.radians(90))     # window (-x) at the top of the image
for n in SHOWS:
    polar = 90 - 36 * (n - 1)
    rot = math.radians(180 - polar)
    for o, m0 in zip((body, nums), M0):
        o.matrix_world = Matrix.Rotation(rot, 4, "Z") @ m0
    cam((0, 0, 100), TOPVIEW, ortho=80 * SC, res=900)
    shot(f"render_assembly_{n}.png")
    cam((-R_NUM * SC, 0, 100), TOPVIEW, ortho=24 * SC, res=500)
    shot(f"render_window_{n}.png")
