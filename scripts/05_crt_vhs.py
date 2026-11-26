import bpy
import os
import math
import random

ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

bpy.ops.wm.open_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "04_environment.blend"
    )
)

scene = bpy.context.scene

# ==========================================
# CONFIGURAZIONE
# ==========================================

VHS_HEIGHT = 0.48

COUNTER_BROKEN = True
COUNTER_INTERVAL = 6
COUNTER_SEED = 82

VHS_STATE = "EMPTY"

# Segmenti permanentemente guasti
DEAD_SEGMENTS = {
    0: "af",
    1: "c",
    2: "bd",
    3: "eg"
}

# Segmento debole e segmento intermittente
DIM_SEGMENT = (1, "b")
FLICKER_SEGMENT = (3, "c")

rig = bpy.data.objects["CRT_Rig"]
collection = bpy.data.collections["CRT_Television"]

plastic = bpy.data.materials["CRT_Anthracite"]
black = bpy.data.materials["CRT_Black"]
metal = bpy.data.materials["CRT_Chrome"]

# ==========================================
# FUNZIONI DI SUPPORTO
# ==========================================

def register(obj):

    for col in list(obj.users_collection):
        col.objects.unlink(obj)

    collection.objects.link(obj)
    obj.parent = rig

    return obj


def rounded_box(name, location, dimensions,
                mat, bevel=0.02):

    bpy.ops.mesh.primitive_cube_add(
        size=1, location=location
    )

    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    if bevel > 0:

        modifier = obj.modifiers.new(
            "Rounded edges", "BEVEL"
        )

        modifier.width = bevel
        modifier.segments = 4

        obj.modifiers.new(
            "Weighted normals", "WEIGHTED_NORMAL"
        )

    obj.data.materials.append(mat)

    return register(obj)


def emission_material(name, color, strength):

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    nodes.clear()

    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (
        *color, 1
    )

    emission.inputs["Strength"].default_value = (
        strength
    )

    output = nodes.new("ShaderNodeOutputMaterial")

    mat.node_tree.links.new(
        emission.outputs[0],
        output.inputs["Surface"]
    )

    return mat, emission


def label(name, body, location, size, mat):

    curve = bpy.data.curves.new(
        name, type="FONT"
    )

    curve.body = body
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = size

    curve.materials.append(mat)

    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)

    obj.parent = rig
    obj.location = location

    return obj

# ==========================================
# ESTENSIONE DELLA SCOCCA
# ==========================================

# Estendiamo soltanto la parte inferiore,
# senza spostare schermo, marchio e manopole.

for name in ["CRT_Cabinet", "CRT_Front"]:

    obj = bpy.data.objects[name]

    ys = [v.co.y for v in obj.data.vertices]

    ymin = min(ys)
    ymax = max(ys)

    for vertex in obj.data.vertices:

        factor = (
            (ymax - vertex.co.y) /
            (ymax - ymin)
        )

        vertex.co.y -= VHS_HEIGHT * factor

    obj.data.update()

# Centro della nuova sezione
vhs_y = -1.20

# ==========================================
# VANO VIDEOCASSETTA
# ==========================================

# Creiamo un'apertura nella scocca
# e nel pannello frontale.

cutter = rounded_box(
    "VHS_Cutter",
    (-0.34, vhs_y + 0.07, 0.78),
    (1.58, 0.23, 0.70),
    black,
    0
)

for name in ["CRT_Cabinet", "CRT_Front"]:

    obj = bpy.data.objects[name]

    modifier = obj.modifiers.new(
        "VHS opening", "BOOLEAN"
    )

    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter

    bpy.context.view_layer.objects.active = obj

    bpy.ops.object.modifier_apply(
        modifier=modifier.name
    )

bpy.data.objects.remove(cutter, do_unlink=True)

# Fondo interno del vano
rounded_box(
    "VHS_Slot_Interior",
    (-0.34, vhs_y + 0.07, 0.45),
    (1.57, 0.22, 0.03),
    black,
    0.01
)

# Cornice dello sportellino
rounded_box(
    "VHS_Slot_Upper",
    (-0.34, vhs_y + 0.195, 0.91),
    (1.64, 0.035, 0.05),
    plastic,
    0.01
)

rounded_box(
    "VHS_Slot_Lower",
    (-0.34, vhs_y - 0.055, 0.91),
    (1.64, 0.035, 0.05),
    plastic,
    0.01
)

# Sportellino con perno sul bordo superiore
flap = rounded_box(
    "VHS_Flap",
    (-0.34, vhs_y + 0.07, 0.875),
    (1.54, 0.205, 0.035),
    black,
    0.012
)

hinge = bpy.data.objects.new(
    "VHS_Flap_Hinge", None
)

collection.objects.link(hinge)

hinge.parent = rig
hinge.location = (
    -0.34,
    vhs_y + 0.1725,
    0.875
)

flap.parent = hinge
flap.location = (0, -0.1025, 0)

# ==========================================
# DISPLAY DEL CONTATORE
# ==========================================

display_x = 0.85
display_y = vhs_y + 0.07

display_mat = bpy.data.materials.new(
    "VHS_Display_Glass"
)

display_mat.use_nodes = True

bsdf = display_mat.node_tree.nodes.get(
    "Principled BSDF"
)

bsdf.inputs["Base Color"].default_value = (
    0.006, 0.018, 0.012, 1
)

bsdf.inputs["Roughness"].default_value = 0.24

rounded_box(
    "VHS_Counter_Frame",
    (display_x, display_y, 0.90),
    (0.66, 0.25, 0.055),
    black,
    0.025
)

rounded_box(
    "VHS_Counter_Glass",
    (display_x, display_y, 0.935),
    (0.60, 0.19, 0.025),
    display_mat,
    0.012
)

# ==========================================
# DISPLAY A SETTE SEGMENTI
# ==========================================

DIGITS = {
    0: "abcdef",
    1: "bc",
    2: "abdeg",
    3: "abcdg",
    4: "bcfg",
    5: "acdfg",
    6: "acdefg",
    7: "abc",
    8: "abcdefg",
    9: "abcdfg"
}

# Coordinate locali dei segmenti
SEGMENTS = {
    "a": (0.000,  0.062, True),
    "b": (0.039,  0.032, False),
    "c": (0.039, -0.032, False),
    "d": (0.000, -0.062, True),
    "e": (-0.039, -0.032, False),
    "f": (-0.039,  0.032, False),
    "g": (0.000,  0.000, True)
}

segments = {}

for digit in range(4):

    digit_x = display_x + (digit - 1.5) * 0.14

    for segment, (x, y, horizontal) in SEGMENTS.items():

        name = f"Counter_{digit}_{segment}"

        mat, emission = emission_material(
            name + "_Material",
            (0.07, 0.85, 0.32),
            0.015
        )

        dimensions = (
            (0.068, 0.012, 0.008)
            if horizontal else
            (0.012, 0.050, 0.008)
        )

        rounded_box(
            name,
            (
                digit_x + x,
                display_y + y,
                0.954
            ),
            dimensions,
            mat,
            0.004
        )

        segments[(digit, segment)] = emission

# ==========================================
# ANIMAZIONE DEL CONTATORE
# ==========================================

rng = random.Random(COUNTER_SEED)

for frame in range(
    scene.frame_start,
    scene.frame_end + 1,
    COUNTER_INTERVAL
):

    elapsed = (
    (frame - scene.frame_start) //
    COUNTER_INTERVAL
)

if VHS_STATE == "PLAY":
    counter = elapsed % 10000

elif VHS_STATE == "FF":
    counter = (elapsed * 8) % 10000

else:
    counter = 0

    value = str(counter).zfill(4)

    for (digit, segment), emission in segments.items():

        active = segment in DIGITS[int(value[digit])]

        strength = 1.8 if active else 0.015

        if COUNTER_BROKEN and active:

            if segment in DEAD_SEGMENTS.get(digit, ""):

                strength = 0.015

            elif (digit, segment) == DIM_SEGMENT:

                strength = 0.25

            elif (
    (digit, segment) == FLICKER_SEGMENT
    and VHS_STATE in ("PLAY", "REW", "FF")
):

                strength = (
                    1.8 if rng.random() > 0.35
                    else 0.015
                )

        socket = emission.inputs["Strength"]

        socket.default_value = strength

        socket.keyframe_insert(
            data_path="default_value",
            frame=frame
        )

# Cambi istantanei, senza dissolvenze
for emission in segments.values():

    tree = emission.id_data

    if tree.animation_data:

        action = tree.animation_data.action

        if action:

            for fc in action.fcurves:

                for key in fc.keyframe_points:

                    key.interpolation = "CONSTANT"

# ==========================================
# PULSANTI DEL VIDEOREGISTRATORE
# ==========================================

buttons = [
    ("REW",   "<<"),
    ("PLAY",  ">"),
    ("STOP",  "[]"),
    ("FF",    ">>"),
    ("EJECT", "^")
]

for i, (name, symbol) in enumerate(buttons):

    x = -0.47 + i * 0.27
    y = -1.37

    rounded_box(
        "VHS_Button_" + name,
        (x, y, 0.93),
        (0.22, 0.09, 0.065),
        plastic,
        0.018
    )

    label(
        "VHS_Label_" + name,
        symbol,
        (x, y, 0.966),
        0.065,
        metal
    )

# ==========================================
# LED DI STATO
# ==========================================

red_led, red_emission = emission_material(
    "VHS_Standby_Red",
    (1.0, 0.015, 0.008),
    2.0
)

green_led, green_emission = emission_material(
    "VHS_Play_Green",
    (0.02, 1.0, 0.12),
    0.015
)

for name, x, mat in [
    ("Standby", -1.02, red_led),
    ("Play", -0.88, green_led)
]:

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=24,
        ring_count=12,
        radius=0.035,
        location=(x, -1.37, 0.925)
    )

    obj = bpy.context.object
    obj.name = "VHS_LED_" + name
    obj.scale.z = 0.5
    obj.data.materials.append(mat)

    register(obj)

# ==========================================
# SALVATAGGIO
# ==========================================

scene.frame_set(1)

scene.render.filepath = os.path.join(
    ROOT, "renders", "crt_vhs_test.png"
)

bpy.ops.wm.save_as_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "05_crt_vhs.blend"
    )
)

bpy.ops.render.render(write_still=True)

print("CRT VHS COMBO: OK")
