"""Generate an independent Drux scene and an Eevee still."""

from math import cos, pi, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parents[1]
BLEND_PATH = ROOT / "blender" / "07_drux.blend"
RENDER_PATH = ROOT / "renders" / "drux_sleepy_test.png"
BODY_CENTER = (0, 0.93, 0)
BODY_RADII = (0.74, 0.82, 0.55)


def material(name, rgb, roughness=0.55):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = roughness
    return mat


def ellipsoid(name, location, radii, mat, tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=40, ring_count=24, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = radii
    obj.rotation_euler.z = tilt
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def shirt_mesh(mat, parent):
    """Wrap an open-collar garment around the upper part of the body."""
    columns, rows = 64, 18
    vertices = []
    for row in range(rows + 1):
        latitude = -0.40 + (1.38 * row / rows)
        for column in range(columns):
            angle = 2 * pi * column / columns
            # A slight dip at the front of the collar.
            shaped_latitude = latitude - 0.19 * (row / rows) ** 6 * max(sin(angle), 0) ** 4
            ring_radius = cos(shaped_latitude)
            vertices.append((
                (BODY_RADII[0] + 0.026) * ring_radius * cos(angle),
                BODY_CENTER[1] + (BODY_RADII[1] + 0.026) * sin(shaped_latitude),
                (BODY_RADII[2] + 0.026) * ring_radius * sin(angle),
            ))

    faces = []
    for row in range(rows):
        for column in range(columns):
            first = row * columns + column
            following = row * columns + (column + 1) % columns
            faces.append((first, first + columns, following + columns, following))

    mesh = bpy.data.meshes.new("Drux_Shirt_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    shirt = bpy.data.objects.new("Drux_Shirt", mesh)
    bpy.context.collection.objects.link(shirt)
    shirt.parent = parent
    mesh.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True
    thickness = shirt.modifiers.new("Fabric thickness", "SOLIDIFY")
    thickness.thickness = 0.018


def belly_patch(mat, parent):
    """Lay the cream belly along the torso below the shirt hem."""
    columns, rings = 64, 10

    def surface(x, y):
        distance = (x / BODY_RADII[0]) ** 2 + ((y - BODY_CENTER[1]) / BODY_RADII[1]) ** 2
        return x, y, BODY_RADII[2] * sqrt(1 - distance) + 0.008

    vertices = [surface(0, 0.43)]
    faces = []
    for ring in range(1, rings + 1):
        radius = ring / rings
        for col in range(columns):
            angle = 2 * pi * col / columns
            vertices.append(surface(0.47 * radius * cos(angle), 0.43 + 0.18 * radius * sin(angle)))
            current = 1 + (ring - 1) * columns + col
            adjacent = 1 + (ring - 1) * columns + (col + 1) % columns
            if ring == 1:
                faces.append((0, current, adjacent))
            else:
                faces.append((current - columns, current, adjacent, adjacent - columns))

    mesh = bpy.data.meshes.new("Drux_Belly_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    patch = bpy.data.objects.new("Drux_Belly", mesh)
    bpy.context.collection.objects.link(patch)
    patch.parent = parent
    mesh.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True


def target(obj, point):
    back = (obj.location - Vector(point)).normalized()
    right = Vector((0, 1, 0)).cross(back).normalized()
    up = back.cross(right)
    obj.rotation_euler = Matrix((right, up, back)).transposed().to_euler()


def area_light(collection, name, position, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = size
    data.color = color
    light = bpy.data.objects.new(name, data)
    collection.objects.link(light)
    light.location = position
    target(light, (0, 1.15, 0))


def upper_eyelid(eye, side, mat, tilt, opening):
    """Cover the upper part of the eye with a curved lid."""
    columns, rings = 48, 12
    radius_x, radius_y, radius_z = 0.152, 0.192, 0.138
    vertices = []
    for ring in range(rings):
        latitude = opening + (pi / 2 - opening) * ring / rings
        for column in range(columns):
            angle = 2 * pi * column / columns
            vertices.append((
                radius_x * cos(latitude) * cos(angle),
                radius_y * sin(latitude),
                radius_z * cos(latitude) * sin(angle),
            ))

    pole = len(vertices)
    vertices.append((0, radius_y, 0))
    faces = []
    for ring in range(rings - 1):
        for column in range(columns):
            first = ring * columns + column
            following = ring * columns + (column + 1) % columns
            faces.append((first, first + columns, following + columns, following))
    for column in range(columns):
        start = (rings - 1) * columns
        faces.append((start + column, pole, start + (column + 1) % columns))

    mesh = bpy.data.meshes.new(f"Drux_Upper_Lid_Mesh_{side}")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    lid = bpy.data.objects.new(f"Drux_Upper_Lid_{side}", mesh)
    bpy.context.collection.objects.link(lid)
    lid.location = eye.location
    lid.rotation_euler.z = tilt
    lid.parent = eye
    mesh.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True


def build_character(root):
    charcoal = material("Drux_Charcoal", (0.025, 0.032, 0.043))
    cream = material("Drux_Cream", (0.92, 0.82, 0.66))
    amber = material("Drux_Amber", (0.83, 0.32, 0.032))
    beak_shadow = material("Drux_Beak_Shadow", (0.53, 0.14, 0.018))
    white = material("Drux_Eye_White", (0.92, 0.94, 0.96), 0.38)
    lid_mat = material("Drux_Eyelid", (0.57, 0.48, 0.38))
    iris = material("Drux_Iris", (0.10, 0.19, 0.15), 0.32)
    pupil = material("Drux_Pupil", (0.009, 0.012, 0.015), 0.25)
    shirt = material("Drux_Shirt_Teal", (0.025, 0.24, 0.24), 0.8)

    body = ellipsoid("Drux_Body", BODY_CENTER, BODY_RADII, charcoal)
    body.parent = root
    belly_patch(cream, body)
    head = ellipsoid("Drux_Head", (0, 1.67, 0.075), (0.56, 0.49, 0.45), charcoal)
    head.parent = body
    ellipsoid("Drux_Face", (0, 1.59, 0.37), (0.42, 0.34, 0.19), cream).parent = head

    for side, sign in (("L", 1), ("R", -1)):
        x = sign * 0.19
        tilt = sign * 0.06
        eye = ellipsoid(f"Drux_Eye_{side}", (x, 1.74, 0.49),
                        (0.15, 0.19, 0.09), white, tilt)
        eye.parent = head
        upper_eyelid(eye, side, lid_mat, tilt, 0.05 + sign * 0.035)
        ellipsoid(f"Drux_Iris_{side}", (x + 0.021, 1.708, 0.567),
                  (0.081, 0.105, 0.033), iris).parent = eye
        ellipsoid(f"Drux_Pupil_{side}", (x + 0.023, 1.713, 0.593),
                  (0.046, 0.065, 0.018), pupil).parent = eye
        ellipsoid(f"Drux_Eye_Glint_{side}", (x + 0.008, 1.734, 0.607),
                  (0.021, 0.024, 0.009), white).parent = eye
        ellipsoid(f"Drux_Wing_{side}", (sign * 0.63, 0.95, 0),
                  (0.18, 0.45, 0.20), charcoal, sign * 0.22).parent = body
        ellipsoid(f"Drux_Sleeve_{side}", (sign * 0.58, 1.20, 0.012),
                  (0.165, 0.205, 0.215), shirt, sign * 0.22).parent = body
        ellipsoid(f"Drux_Foot_{side}", (sign * 0.31, 0.12, 0.22),
                  (0.24, 0.12, 0.34), amber).parent = root

    ellipsoid("Drux_Beak_Lower", (0, 1.45, 0.55),
              (0.171, 0.057, 0.155), beak_shadow).parent = head
    ellipsoid("Drux_Beak_Upper", (0, 1.51, 0.55),
              (0.20, 0.082, 0.19), amber).parent = head
    shirt_mesh(shirt, body)
    bpy.ops.object.text_add(location=(0, 0.97, 0.58))
    label = bpy.context.object
    label.name = "Drux_Shirt_Label"
    label.data.body = "drux"
    label.data.align_x = "CENTER"
    label.data.size = 0.21
    label.data.materials.append(cream)
    label.parent = body

    # Keep all coordinates in scene space while building, then install parenting
    # inverses so each part follows its parent without jumping in place.
    bpy.context.view_layer.update()
    for obj in bpy.context.collection.objects:
        if obj.parent:
            obj.matrix_parent_inverse = obj.parent.matrix_basis.inverted()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Drux_Model"
    character = bpy.data.collections.new("Drux")
    scene.collection.children.link(character)
    bpy.context.view_layer.active_layer_collection = (
        bpy.context.view_layer.layer_collection.children[character.name]
    )
    root = bpy.data.objects.new("Drux_Root", None)
    character.objects.link(root)
    build_character(root)

    stage = bpy.data.collections.new("Drux_Preview_Studio")
    scene.collection.children.link(stage)
    bpy.context.view_layer.active_layer_collection = (
        bpy.context.view_layer.layer_collection.children[stage.name]
    )
    bpy.ops.mesh.primitive_plane_add(size=200, rotation=(-pi / 2, 0, 0))
    floor = bpy.context.object
    floor.name = "Drux_Preview_Floor"
    floor.data.materials.append(material("Drux_Preview_Backdrop", (0.18, 0.20, 0.23)))

    bpy.ops.object.camera_add(location=(2.25, 1.78, 7))
    camera = bpy.context.object
    camera.name = "Drux_Preview_Camera"
    target(camera, (0, 1.08, 0))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 4.8
    scene.camera = camera

    area_light(stage, "Drux_Key", (0, 4, 4), 380, 4, (1, 0.88, 0.73))
    area_light(stage, "Drux_Fill", (-3, 2, 2), 170, 3, (0.72, 0.84, 1))
    area_light(stage, "Drux_Rim", (1, 3.5, -3), 450, 2.5, (1, 0.77, 0.54))

    bpy.context.preferences.filepaths.save_version = 0
    scene.render.engine = "BLENDER_EEVEE_NEXT" if bpy.app.version >= (4, 2) else "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 50
    scene.render.fps = 30
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(RENDER_PATH)
    RENDER_PATH.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
