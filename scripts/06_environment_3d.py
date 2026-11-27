import bpy
import os
from mathutils import Vector

ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

bpy.ops.wm.open_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "05_crt_vhs.blend"
    )
)

scene = bpy.context.scene

# ==========================================
# CONFIGURAZIONE
# ==========================================

FLOOR_Y = -3.0
FLOOR_COLOR = "#DB7300"
FLOOR_ROUGHNESS = 0.48

WALL_LIGHT_POWER = 1800
WALL_LIGHT_COLOR = (1.0, 0.48, 0.16)

FILL_LIGHT_POWER = 90

CAMERA_HEIGHT = 2.4
CAMERA_DISTANCE = 14.0

# ==========================================
# RIMOZIONE DEL VECCHIO PAVIMENTO
# ==========================================

old_floor = bpy.data.objects.get("Orange_Floor")

if old_floor:
    bpy.data.objects.remove(
        old_floor, do_unlink=True
    )

# Rimuoviamo anche le vecchie luci del CRT

for obj in list(scene.objects):

    if obj.type == "LIGHT":

        bpy.data.objects.remove(
            obj, do_unlink=True
        )

# ==========================================
# COLLEZIONE AMBIENTE
# ==========================================

collection = bpy.data.collections.new(
    "Environment_3D"
)

scene.collection.children.link(collection)


def register(obj):

    for col in list(obj.users_collection):
        col.objects.unlink(obj)

    collection.objects.link(obj)

    return obj


def linear(c):

    if c <= 0.04045:
        return c / 12.92

    return ((c + 0.055) / 1.055) ** 2.4


def hex_color(value):

    return tuple(
        linear(int(value[i:i+2], 16) / 255)
        for i in (1, 3, 5)
    )

# ==========================================
# PAVIMENTO TRIDIMENSIONALE
# ==========================================

floor_mat = bpy.data.materials.new(
    "Floor_Orange_3D"
)

floor_mat.use_nodes = True

bsdf = floor_mat.node_tree.nodes.get(
    "Principled BSDF"
)

bsdf.inputs["Base Color"].default_value = (
    *hex_color(FLOOR_COLOR), 1
)

bsdf.inputs["Roughness"].default_value = (
    FLOOR_ROUGHNESS
)

bsdf.inputs["Metallic"].default_value = 0.0

# Il nostro sistema di coordinate:
# X = orizzontale
# Y = verticale
# Z = profondità verso la telecamera

vertices = [
    (-20, FLOOR_Y, 0),
    (-20, FLOOR_Y, 20),
    ( 20, FLOOR_Y, 20),
    ( 20, FLOOR_Y, 0)
]

mesh = bpy.data.meshes.new("Floor_Mesh")

mesh.from_pydata(
    vertices,
    [],
    [(0, 1, 2, 3)]
)

mesh.update()

floor = bpy.data.objects.new(
    "Floor_3D", mesh
)

collection.objects.link(floor)

floor.data.materials.append(floor_mat)

# ==========================================
# POSIZIONAMENTO DEL TELEVISORE
# ==========================================

rig = bpy.data.objects["CRT_Rig"]

bpy.context.view_layer.update()

depsgraph = bpy.context.evaluated_depsgraph_get()

lowest_points = []

for obj in rig.children_recursive:

    if obj.type == "MESH":

        evaluated = obj.evaluated_get(depsgraph)

        for corner in evaluated.bound_box:

            world_point = (
                evaluated.matrix_world @ Vector(corner)
            )

            lowest_points.append(world_point.y)

# Calcoliamo automaticamente il punto più
# basso del televisore e lo portiamo a terra.

if lowest_points:

    lowest_y = min(lowest_points)

    rig.location.y += FLOOR_Y - lowest_y

# ==========================================
# TELECAMERA
# ==========================================

camera = scene.camera

camera.location = (
    0,
    CAMERA_HEIGHT,
    CAMERA_DISTANCE
)

target = Vector((0, 0, 0))

direction = target - camera.location

import math

camera.rotation_euler = (
    -math.atan2(CAMERA_HEIGHT, CAMERA_DISTANCE),
    0,
    0
)

camera.data.type = "ORTHO"
camera.data.ortho_scale = 16

# ==========================================
# ILLUMINAZIONE
# ==========================================

def area_light(
    name,
    location,
    target,
    energy,
    color,
    width,
    height
):

    data = bpy.data.lights.new(
        name, type="AREA"
    )

    data.energy = energy
    data.color = color
    data.shape = "RECTANGLE"
    data.size = width
    data.size_y = height

    obj = bpy.data.objects.new(name, data)

    collection.objects.link(obj)

    obj.location = location

    direction = Vector(target) - obj.location

    obj.rotation_euler = (
        direction.to_track_quat("-Z", "Y").to_euler()
    )

    if hasattr(data, "use_shadow"):
        data.use_shadow = True

    if hasattr(data, "use_contact_shadow"):
        data.use_contact_shadow = True

    return obj


# Sorgente principale:
# una grande superficie luminosa
# in corrispondenza della parete.

area_light(
    name="Wall_Emission_Light",
    location=(0, 1.0, 0.12),
    target=(0, 1.0, 8),
    energy=WALL_LIGHT_POWER,
    color=WALL_LIGHT_COLOR,
    width=15,
    height=7
)

# Debolissima luce di riempimento.
# Evita che il frontale del CRT
# risulti completamente nero.

area_light(
    name="Ambient_Fill",
    location=(0, 5, 9),
    target=(3, -2, 1),
    energy=FILL_LIGHT_POWER,
    color=(1.0, 0.85, 0.65),
    width=8,
    height=5
)

# ==========================================
# LUCE AMBIENTALE
# ==========================================

if scene.world is None:

    scene.world = bpy.data.worlds.new(
        "Environment_World"
    )

scene.world.use_nodes = True

background = scene.world.node_tree.nodes.get(
    "Background"
)

if background:

    background.inputs["Color"].default_value = (
        0.15, 0.08, 0.03, 1
    )

    background.inputs["Strength"].default_value = 0.15

# ==========================================
# OMBRE E OCCLUSIONE AMBIENTALE
# ==========================================

scene.render.engine = "BLENDER_EEVEE"

scene.eevee.use_gtao = True
scene.eevee.gtao_distance = 1.5
scene.eevee.gtao_factor = 1.3

scene.eevee.use_soft_shadows = True
scene.eevee.taa_render_samples = 64

# ==========================================
# SALVATAGGIO
# ==========================================

scene.frame_set(1)

scene.render.filepath = os.path.join(
    ROOT, "renders", "environment_3d_test.png"
)

bpy.ops.wm.save_as_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "06_environment_3d.blend"
    )
)

bpy.ops.render.render(write_still=True)

print("ENVIRONMENT 3D: OK")
