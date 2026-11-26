
import bpy
import os
import random

ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Parametri modificabili
SEED = 82
COLUMNS = 48
CHAR_SIZE = 0.23
MIN_LENGTH = 8
MAX_LENGTH = 24
MIN_SPEED = 0.7
MAX_SPEED = 2.0

CHARACTERS = "0123456789abcdefABCDEF#$%&@/<>[]{}|+-_"

random.seed(SEED)

# Caricamento della scena precedente
bpy.ops.wm.open_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "01_background.blend"
    )
)

scene = bpy.context.scene

# Font monospaziato
font = bpy.data.fonts.load(
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
)

# Materiale nero
material = bpy.data.materials.new("Terminal_Black")
material.use_nodes = True

nodes = material.node_tree.nodes
nodes.clear()

emission = nodes.new("ShaderNodeEmission")
emission.inputs["Color"].default_value = (0, 0, 0, 1)

output = nodes.new("ShaderNodeOutputMaterial")

material.node_tree.links.new(
    emission.outputs[0],
    output.inputs["Surface"]
)

# Collezione dedicata
collection = bpy.data.collections.new("Terminal_Rain")
scene.collection.children.link(collection)

# Dimensioni dell'inquadratura
width = scene.camera.data.ortho_scale
height = width * 1080 / 1920

for i in range(COLUMNS):

    length = random.randint(MIN_LENGTH, MAX_LENGTH)
    speed = random.uniform(MIN_SPEED, MAX_SPEED)

    body = "\n".join(
        random.choice(CHARACTERS)
        for _ in range(length)
    )

    curve = bpy.data.curves.new(
        f"Rain_Text_{i:02d}", type='FONT'
    )

    curve.body = body
    curve.font = font
    curve.size = CHAR_SIZE
    curve.space_line = 1.0
    curve.align_x = 'CENTER'
    curve.materials.append(material)

    obj = bpy.data.objects.new(
        f"Rain_Column_{i:02d}", curve
    )

    collection.objects.link(obj)

    x = -width / 2 + (i + 0.5) * width / COLUMNS

    # Percorso verticale
    top = height / 2 + length * CHAR_SIZE + 1
    bottom = -height / 2 - 1
    distance = top - bottom

    period = max(1, round(distance / speed * scene.render.fps))
    phase = random.randint(0, period - 1)

    start = 1 - phase
    end = start + period

    obj.location = (x, top, 0.05)
    obj.keyframe_insert(
        data_path="location", frame=start
    )

    obj.location.y = bottom
    obj.keyframe_insert(
        data_path="location", frame=end
    )

    # Movimento lineare e ripetizione ciclica
    for fc in obj.animation_data.action.fcurves:

        for key in fc.keyframe_points:
            key.interpolation = 'LINEAR'

        fc.modifiers.new(type='CYCLES')

# Incorporiamo il font nel progetto Blender
font.pack()

scene.frame_set(1)

scene.render.filepath = os.path.join(
    ROOT, "renders", "terminal_rain_test.png"
)

bpy.ops.wm.save_as_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "02_terminal_rain.blend"
    )
)

bpy.ops.render.render(write_still=True)

print("TERMINAL RAIN: OK")
