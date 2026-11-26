import bpy
import os
import math
from mathutils import Vector

ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

bpy.ops.wm.open_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "02_terminal_rain.blend"
    )
)

scene = bpy.context.scene

# Parametri modificabili
TV_SCALE = 0.85
TV_ROTATION = 15
TV_POSITION = (5.8, -2.65, 1.8)
SCREEN_WIDTH = 1.80
SCREEN_HEIGHT = 1.36
SCREEN_RADIUS = 0.12
SCREEN_CURVATURE = 0.085
SCREEN_RESOLUTION = 48
SCREEN_POSITION = (-0.20, 0.08, 0.94)

# Collezione dedicata
collection = bpy.data.collections.new("CRT_Television")
scene.collection.children.link(collection)

# Oggetto padre per controllare tutto il televisore
rig = bpy.data.objects.new("CRT_Rig", None)
collection.objects.link(rig)

def register(obj):
    for col in list(obj.users_collection):
        col.objects.unlink(obj)

    collection.objects.link(obj)
    obj.parent = rig
    return obj

# Materiali
def material(name, color, metallic=0, roughness=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True

    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    return mat

plastic = material(
    "CRT_Anthracite", (0.055, 0.055, 0.055), 0, 0.38
)

black = material(
    "CRT_Black", (0.008, 0.008, 0.008), 0, 0.5
)

metal = material(
    "CRT_Chrome", (0.55, 0.55, 0.55), 0.85, 0.25
)

glass = material(
    "CRT_Glass",
    (0.035, 0.045, 0.040),
    0.0,
    0.19
)

bsdf = glass.node_tree.nodes.get("Principled BSDF")

bsdf.inputs["IOR"].default_value = 1.52
bsdf.inputs["Coat Weight"].default_value = 0.35
bsdf.inputs["Coat Roughness"].default_value = 0.12

# Parallelepipedi arrotondati
def rounded_box(name, location, dimensions, mat, bevel=0.05):
    bpy.ops.mesh.primitive_cube_add(
        size=1, location=location
    )

    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions

    bpy.ops.object.transform_apply(
        location=False, rotation=False, scale=True
    )

    modifier = obj.modifiers.new("Rounded edges", "BEVEL")
    modifier.width = bevel
    modifier.segments = 4

    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    obj.data.materials.append(mat)

    return register(obj)
    
def rounded_rectangle(width, height, radius, segments=12):

    points = []

    corners = [
        (width / 2 - radius, height / 2 - radius, 0),
        (-width / 2 + radius, height / 2 - radius, 90),
        (-width / 2 + radius, -height / 2 + radius, 180),
        (width / 2 - radius, -height / 2 + radius, 270)
    ]

    for cx, cy, start in corners:
        for i in range(segments + 1):

            angle = math.radians(
                start + 90 * i / segments
            )

            points.append((
                cx + radius * math.cos(angle),
                cy + radius * math.sin(angle)
            ))

    return points


def hollow_bezel(name, location, mat):

    # Larghezza, altezza, raggio, profondità
    profiles = [
        (1.94, 1.49, 0.13, -0.06),
        (1.94, 1.49, 0.13,  0.03),
        (1.90, 1.45, 0.12,  0.07),
        (1.78, 1.34, 0.10,  0.07),
        (1.72, 1.28, 0.09, -0.04)
    ]

    vertices = []
    faces = []

    for width, height, radius, z in profiles:

        points = rounded_rectangle(
            width, height, radius
        )

        vertices.extend([
            (x, y, z) for x, y in points
        ])

    n = len(points)

    for ring in range(len(profiles)):

        next_ring = (ring + 1) % len(profiles)

        for i in range(n):

            j = (i + 1) % n

            faces.append((
                ring * n + i,
                ring * n + j,
                next_ring * n + j,
                next_ring * n + i
            ))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)

    obj.parent = rig
    obj.location = location
    obj.data.materials.append(mat)

    bevel = obj.modifiers.new(
        "Soft edges", "BEVEL"
    )

    bevel.width = 0.008
    bevel.segments = 3

    obj.modifiers.new(
        "Weighted normals", "WEIGHTED_NORMAL"
    )

    return obj
    
def curved_screen(name, location, mat):

    w = SCREEN_WIDTH / 2
    h = SCREEN_HEIGHT / 2
    r = SCREEN_RADIUS
    n = SCREEN_RESOLUTION

    vertices = []
    faces = []
    uv_coords = []

    for j in range(n + 1):

        v = j / n
        ny = 2 * v - 1

        for i in range(n + 1):

            u = i / n
            nx = 2 * u - 1

            x = nx * w
            y = ny * h

            # Arrotondamento degli angoli
            dx = max(abs(x) - (w - r), 0)
            dy = max(abs(y) - (h - r), 0)

            distance = math.sqrt(dx * dx + dy * dy)

            if distance > r:

                factor = r / distance

                x = math.copysign(
                    w - r + dx * factor, x
                )

                y = math.copysign(
                    h - r + dy * factor, y
                )

            # Curvatura del cinescopio
            z = SCREEN_CURVATURE * (
                1 - 0.5 * (
                    (x / w) ** 2 +
                    (y / h) ** 2
                )
            )

            vertices.append((x, y, z))

            uv_coords.append((
                (x / w + 1) / 2,
                (y / h + 1) / 2
            ))

    # Costruzione delle facce
    for j in range(n):

        for i in range(n):

            a = j * (n + 1) + i
            b = a + 1
            c = b + n + 1
            d = a + n + 1

            faces.append((a, b, c, d))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    # Coordinate UV per immagini e video
    uv_layer = mesh.uv_layers.new(name="Screen_UV")

    for polygon in mesh.polygons:

        polygon.use_smooth = True

        for loop_index in polygon.loop_indices:

            vertex_index = mesh.loops[
                loop_index
            ].vertex_index

            uv_layer.data[loop_index].uv = (
                uv_coords[vertex_index]
            )

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)

    obj.parent = rig
    obj.location = location
    obj.data.materials.append(mat)

    # Spessore del vetro
    solidify = obj.modifiers.new(
        "Glass thickness", "SOLIDIFY"
    )

    solidify.thickness = 0.025
    solidify.offset = -1

    return obj

# Scocca
rounded_box(
    "CRT_Cabinet",
    (0, 0, 0),
    (2.65, 2.05, 1.55),
    plastic,
    0.14
)

# Cornice frontale
rounded_box(
    "CRT_Front",
    (0, 0, 0.79),
    (2.57, 1.97, 0.20),
    plastic,
    0.09
)

# Cornice nera del cinescopio
hollow_bezel(
    "CRT_Bezel",
    (-0.20, 0.08, 0.91),
    black
)

# Superficie provvisoria dello schermo
curved_screen(
    "CRT_Screen",
    SCREEN_POSITION,
    glass
)

# Manopole
KNOB_X = 1.07

for i, y in enumerate([0.65, 0.20]):

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48,
        radius=0.15,
        depth=0.13,
        location=(KNOB_X, y, 0.97)
    )

    obj = bpy.context.object
    obj.name = f"CRT_Knob_{i}"
    obj.data.materials.append(metal)

    register(obj)

    rounded_box(
        f"CRT_Knob_Indicator_{i}",
        (KNOB_X, y + 0.07, 1.04),
        (0.025, 0.09, 0.015),
        black,
        0.005
    )
# Griglia altoparlante
for i in range(9):

    rounded_box(
        f"CRT_Speaker_{i}",
        (1.00, -0.15 - i * 0.065, 0.90),
        (0.34, 0.027, 0.025),
        black,
        0.01
    )

# Targhetta ovale
bpy.ops.mesh.primitive_uv_sphere_add(
    segments=48,
    ring_count=16,
    location=(-0.20, -0.82, 0.91)
)

badge = bpy.context.object
badge.name = "CRT_Brand_Badge"
badge.scale = (0.43, 0.105, 0.035)
badge.data.materials.append(metal)
register(badge)

# Marchio
curve = bpy.data.curves.new(
    "CRT_Brand_Text", type="FONT"
)

curve.body = "druido82"
curve.align_x = "CENTER"
curve.align_y = "CENTER"
curve.size = 0.14
curve.extrude = 0.006
curve.bevel_depth = 0.002
curve.materials.append(black)

logo = bpy.data.objects.new("CRT_Brand", curve)
collection.objects.link(logo)

logo.parent = rig
logo.location = (-0.20, -0.82, 0.95)

# Posizionamento complessivo
rig.location = TV_POSITION
rig.scale = (TV_SCALE,) * 3

rig.rotation_euler = (
    math.radians(0),
    math.radians(-18),
    math.radians(0)
)

# Illuminazione
def area_light(name, location, energy, size, target):

    bpy.ops.object.light_add(
        type="AREA", location=location
    )

    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size

    direction = Vector(target) - light.location

    light.rotation_euler = direction.to_track_quat(
        "-Z", "Y"
    ).to_euler()

area_light(
    "CRT_Key_Light",
    (2, 3, 7),
    350,
    5,
    TV_POSITION
)

area_light(
    "CRT_Fill_Light",
    (8, -1, 6),
    180,
    3,
    TV_POSITION
)

# Salvataggio e rendering
scene.frame_set(1)

scene.render.filepath = os.path.join(
    ROOT, "renders", "crt_test.png"
)

bpy.ops.wm.save_as_mainfile(
    filepath=os.path.join(
        ROOT, "blender", "03_crt.blend"
    )
)

bpy.ops.render.render(write_still=True)

print("CRT: OK")
