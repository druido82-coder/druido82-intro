"""Stage Drux's descent, release and landing in the CRT environment."""

import sys
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
ENVIRONMENT = ROOT / "blender" / "06_environment_3d.blend"
CHARACTER = ROOT / "blender" / "07_drux.blend"
OUTPUT = ROOT / "blender" / "08_drux_entry.blend"
RENDERS = ROOT / "renders"
SIZE = 0.83
FLAT_DEPTH = 0.015
GRIP = Vector((0.97, 1.98, 0))


def append_drux(scene):
    with bpy.data.libraries.load(str(CHARACTER), link=False) as (_, target):
        target.collections = ["Drux"]
    character = target.collections[0]
    scene.collection.children.link(character)
    return character


def case_part(collection, parent, name, location, dimensions, material, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    part = bpy.context.object
    part.name = name
    part.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for source in list(part.users_collection):
        source.objects.unlink(part)
    collection.objects.link(part)
    part.parent = parent
    part.data.materials.append(material)
    modifier = part.modifiers.new("Rounded VHS edges", "BEVEL")
    modifier.width = bevel
    modifier.segments = 3
    part.modifiers.new("VHS normals", "WEIGHTED_NORMAL")
    return part


def vhs_prop(collection, root):
    # Local origin stays between the cassette and the tip of the holding wing.
    cassette = bpy.data.objects.new("Drux_VHS", None)
    collection.objects.link(cassette)
    cassette.parent = root
    cassette.location = (-0.69, 0.74, 0.25)
    cassette.rotation_euler.z = radians(-17)

    plastic = bpy.data.materials.new("Drux_VHS_Plastic")
    plastic.diffuse_color = (0.028, 0.032, 0.037, 1)
    paper = bpy.data.materials.new("Drux_VHS_Label")
    paper.diffuse_color = (0.81, 0.73, 0.56, 1)
    case_part(collection, cassette, "Drux_VHS_Case", (0, 0, 0),
              (0.52, 0.30, 0.095), plastic, 0.022)
    case_part(collection, cassette, "Drux_VHS_Label", (0, -0.047, 0.049),
              (0.42, 0.10, 0.009), paper, 0.004)
    windows = bpy.data.materials.new("Drux_VHS_Windows")
    windows.diffuse_color = (0.22, 0.26, 0.29, 1)
    for side, x in (("L", -0.137), ("R", 0.137)):
        case_part(collection, cassette, f"Drux_VHS_Window_{side}", (x, 0.062, 0.05),
                  (0.13, 0.052, 0.009), windows, 0.004)


def light_wall_graphic(character, release):
    """Keep the wall graphic legible, then restore its shaded appearance."""
    materials = {slot.material for obj in character.objects
                 for slot in obj.material_slots if slot.material}
    for material in materials:
        material.use_nodes = True
        tree = material.node_tree
        shader = next((node for node in tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
        if shader is None:
            output = next((node for node in tree.nodes
                           if node.type == "OUTPUT_MATERIAL" and node.is_active_output), None)
            if output is not None and output.inputs["Surface"].is_linked:
                continue
            if output is None:
                output = tree.nodes.new("ShaderNodeOutputMaterial")
            shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
            tree.links.new(shader.outputs[0], output.inputs["Surface"])
            shader.inputs["Base Color"].default_value = material.diffuse_color
        color = shader.inputs["Base Color"]
        if material.name.startswith("Drux_VHS"):
            color.default_value = material.diffuse_color
        shader.inputs["Emission Color"].default_value = color.default_value
        emission = shader.inputs["Emission Strength"]
        for frame, strength in ((1, 0.78), (release, 0.78), (release + 7, 0.13)):
            emission.default_value = strength
            emission.keyframe_insert(data_path="default_value", frame=frame)


def choose_rain_grip(scene, floor_y):
    """Find a descending glyph with enough uninterrupted travel."""
    columns = [column for column in bpy.data.collections["Terminal_Rain"].objects
               if -4.6 < column.location.x < -1.2]
    heights = {}
    for frame in range(1, 126):
        scene.frame_set(frame)
        for column in columns:
            heights.setdefault(column.name, []).append(column.location.y)

    choices = []
    for column in columns:
        glyph_count = len(column.data.body.splitlines())
        step = (column.bound_box[6][1] - column.bound_box[0][1]) / max(1, glyph_count - 1)
        track = heights[column.name]
        for glyph in range(glyph_count):
            offset = 0.06 - glyph * step
            for i in range(1, len(track)):
                anchor_y = track[i] + offset - GRIP.y * SIZE
                if track[i] >= track[i - 1]:
                    break
                if anchor_y <= floor_y + 1.05:
                    start_y = track[0] + offset - GRIP.y * SIZE
                    if 3.2 <= start_y <= 5.1 and i >= 55:
                        score = abs(column.location.x + 2.8) + abs(i - 84) * 0.015
                        choices.append((score, column.name, i + 1, offset))
                    break
    if not choices:
        raise RuntimeError("No continuous ASCII column crosses the entry path.")
    _, name, release, offset = min(choices)
    return bpy.data.objects[name], release, offset


def key_pose(root, frame, location, scale, angle=0):
    root.location = location
    root.scale = scale
    root.rotation_euler.x = radians(angle)
    for channel in ("location", "scale", "rotation_euler"):
        root.keyframe_insert(data_path=channel, frame=frame)


def animate(scene, character):
    floor = bpy.data.objects["Floor_3D"]
    floor_y = min((floor.matrix_world @ vertex.co).y for vertex in floor.data.vertices)
    root = character.objects["Drux_Root"]
    grip_wing = character.objects["Drux_Wing_L"]
    rest_location = grip_wing.location.copy()
    rest_angle = grip_wing.rotation_euler.z
    grip_wing.location = (0.78, 1.58, 0.034)
    grip_wing.rotation_euler.z = radians(-25)
    grip_wing.keyframe_insert(data_path="location", frame=1)
    grip_wing.keyframe_insert(data_path="rotation_euler", frame=1)

    column, release, offset = choose_rain_grip(scene, floor_y)
    for frame in range(1, release + 1):
        scene.frame_set(frame)
        # The wing tip overlaps the glyph, while the character stays almost on the wall.
        position = column.location + Vector((-GRIP.x * SIZE, offset - GRIP.y * SIZE, 0.07))
        key_pose(root, frame, position, (SIZE, SIZE, FLAT_DEPTH))

    for frame in (release, release + 5):
        grip_wing.keyframe_insert(data_path="location", frame=frame)
        grip_wing.keyframe_insert(data_path="rotation_euler", frame=frame)
    grip_wing.location = rest_location
    grip_wing.rotation_euler.z = rest_angle
    grip_wing.keyframe_insert(data_path="location", frame=release + 15)
    grip_wing.keyframe_insert(data_path="rotation_euler", frame=release + 15)

    start = position.copy()
    full = (SIZE, SIZE, SIZE)
    key_pose(root, release + 7, start + Vector((0.11, 0.11, 0.60)), full, -11)
    key_pose(root, release + 13, (start.x + 0.25, floor_y + 0.63, 1.20), full, -23)

    feet = [character.objects[f"Drux_Foot_{side}"] for side in ("L", "R")]
    for foot in feet:
        foot.keyframe_insert(data_path="location", frame=release + 8)
        foot.location += Vector((0, 0.18, 0.38))
        foot.keyframe_insert(data_path="location", frame=release + 18)

    land = release + 19
    key_pose(root, land, (start.x + 0.40, floor_y, 1.72),
             (SIZE * 1.06, SIZE * 0.86, SIZE), -31)
    scene.frame_set(land)
    # Place the lowest point of the actual posed body on the floor at impact.
    body = character.objects["Drux_Body"]
    low = min((body.matrix_world @ vertex.co).y for vertex in body.data.vertices)
    seated_y = root.location.y + (floor_y - low)
    key_pose(root, land, (start.x + 0.40, seated_y, 1.72),
             (SIZE * 1.06, SIZE * 0.86, SIZE), -31)
    # A short hop rotates Drux upright. At the end, his feet take the weight.
    for foot in feet:
        foot.location -= Vector((0, 0.18, 0.38))
        foot.keyframe_insert(data_path="location", frame=land + 9)
    # Compress on contact, then let the body settle over the planted feet.
    landing_scale = {9: 0.96, 11: 0.82, 13: 0.90, 16: 1.0}
    for step in (*range(1, 9), *landing_scale):
        progress = min(step / 9, 1)
        point = Vector((start.x + 0.40 + 0.18 * progress, floor_y,
                        1.72 + 0.27 * progress))
        squash = landing_scale.get(step, 1.0)
        scale = (SIZE, SIZE * squash, SIZE)
        frame = land + step
        angle = -31 * (1 - progress)
        key_pose(root, frame, point, scale, angle)
        scene.frame_set(frame)
        low = min((part.matrix_world @ vertex.co).y
                  for part in (body, *feet) for vertex in part.data.vertices)
        point.y += floor_y - low + 0.13 * 4 * progress * (1 - progress)
        key_pose(root, frame, point, scale, angle)
    scene.frame_end = land + 23
    return column.name, release, land


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ENVIRONMENT))
    scene = bpy.context.scene
    character = append_drux(scene)
    vhs_prop(character, character.objects["Drux_Root"])
    column, release, land = animate(scene, character)
    light_wall_graphic(character, release)

    scene.frame_start = 1
    scene.render.resolution_percentage = 50
    scene.eevee.taa_render_samples = 12
    scene.render.image_settings.file_format = "PNG"
    RENDERS.mkdir(exist_ok=True)
    scene.render.filepath = str(RENDERS / "drux_entry.png")
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    print(f"Drux grips {column}, releases at {release}, lands at {land}")
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--stills" in args:
        for name, frame in (("flat", release - 22), ("wall", release + 5),
                            ("fall", release + 12), ("landing", land),
                            ("upright", land + 12)):
            scene.frame_set(frame)
            scene.render.filepath = str(RENDERS / f"drux_entry_{name}.png")
            bpy.ops.render.render(write_still=True)
    elif "--video" in args:
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.filepath = str(RENDERS / "drux_entry.mp4")
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
