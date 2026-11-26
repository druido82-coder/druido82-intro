import bpy
import os

ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

bpy.ops.wm.open_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "03_crt.blend"
    )
)

scene = bpy.context.scene

# Parametri
FLOOR_COLOR = "#DB7300"
FLOOR_HEIGHT = 0.21

width = scene.camera.data.ortho_scale
height = width * 1080 / 1920

floor_depth = height * FLOOR_HEIGHT
floor_top = -height / 2 + floor_depth

def linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4

rgb = tuple(
    linear(int(FLOOR_COLOR[i:i+2], 16) / 255)
    for i in (1, 3, 5)
)

# Materiale del pavimento
mat = bpy.data.materials.new("Orange_Floor")
mat.use_nodes = True

nodes = mat.node_tree.nodes
nodes.clear()

emission = nodes.new("ShaderNodeEmission")
emission.inputs["Color"].default_value = (*rgb, 1)

output = nodes.new("ShaderNodeOutputMaterial")

mat.node_tree.links.new(
    emission.outputs[0],
    output.inputs["Surface"]
)

# Superficie davanti alla cascata di caratteri
bpy.ops.mesh.primitive_plane_add(
    size=2,
    location=(
        0,
        -height / 2 + floor_depth / 2,
        0.15
    )
)

floor = bpy.context.object
floor.name = "Orange_Floor"

floor.scale = (
    width / 2 + 0.1,
    floor_depth / 2,
    1
)

floor.data.materials.append(mat)

# Salvataggio e anteprima
scene.frame_set(1)

scene.render.filepath = os.path.join(
    ROOT, "renders", "environment_test.png"
)

bpy.ops.wm.save_as_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "04_environment.blend"
    )
)

bpy.ops.render.render(write_still=True)

print("ENVIRONMENT: OK")
