
import bpy
import os

# Parametri della scena
WIDTH = 1920
HEIGHT = 1080
FPS = 30
DURATION = 15

ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

# Conversione da sRGB a lineare
def linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4

ORANGE = (
    linear(1.0),
    linear(136 / 255),
    0.0,
    1.0
)

# Scena pulita
bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

# Rendering
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = WIDTH
scene.render.resolution_y = HEIGHT
scene.render.resolution_percentage = 100
scene.render.fps = FPS

scene.frame_start = 1
scene.frame_end = FPS * DURATION

# Gestione colore
scene.view_settings.view_transform = 'Standard'

# Materiale emissivo arancione
material = bpy.data.materials.new("Background_Orange")
material.use_nodes = True

nodes = material.node_tree.nodes
nodes.clear()

emission = nodes.new("ShaderNodeEmission")
emission.inputs["Color"].default_value = ORANGE
emission.inputs["Strength"].default_value = 1.0

output = nodes.new("ShaderNodeOutputMaterial")

material.node_tree.links.new(
    emission.outputs[0],
    output.inputs["Surface"]
)

# Piano di sfondo
bpy.ops.mesh.primitive_plane_add(
    size=2,
    location=(0, 0, 0)
)

background = bpy.context.object
background.name = "Orange_Background"
background.scale = (10, 6, 1)
background.data.materials.append(material)

# Telecamera
bpy.ops.object.camera_add(
    location=(0, 0, 10)
)

camera = bpy.context.object
camera.name = "Main_Camera"
camera.rotation_euler = (0, 0, 0)
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 16

scene.camera = camera

# Salvataggio
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(
    ROOT, "renders", "background_test.png"
)

bpy.ops.wm.save_as_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "01_background.blend"
    )
)

# Rendering di prova
bpy.ops.render.render(write_still=True)

print("BACKGROUND: OK")
