"""Continue the entry through recovery, VHS insertion and the CRT countdown."""

import argparse
import random
import sys
from math import pi, radians
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = Path(__file__).resolve().parents[1]
RENDERS = ROOT / "renders"
SOURCE = ROOT / "blender" / "08_drux_entry.blend"
OUTPUT = ROOT / "blender" / "09_drux_play.blend"


def key(owner, channel, frame, value):
    setattr(owner, channel, value)
    owner.keyframe_insert(data_path=channel, frame=frame)


def recover(scene, objects, impact):
    head = objects["Drux_Head"]
    jaw = objects["Drux_Beak_Lower"]
    scene.frame_set(impact - 1)
    jaw_rest = jaw.location.copy()
    for side in ("L", "R"):
        lid = objects[f"Drux_Upper_Lid_{side}"]
        rest = lid.location.copy()
        for frame, lift in ((impact - 1, 0), (impact + 2, 0.15),
                            (impact + 9, 0.15), (impact + 13, -0.11),
                            (impact + 19, 0.035), (impact + 24, 0.085)):
            key(lid, "location", frame, rest + Vector((0, lift, 0)))
    for offset, drop in ((-1, 0), (2, 0.065), (10, 0.065), (17, 0)):
        key(jaw, "location", impact + offset, jaw_rest - Vector((0, drop, 0)))
    for offset, yaw in ((6, 0), (11, -19), (16, 18), (21, -13), (25, 8), (29, 0)):
        key(head, "rotation_euler", impact + offset, (0, radians(yaw), radians(yaw * 0.25)))

    return impact + 29


def walk_and_load(scene, objects, stand, floor):
    root = objects["Drux_Root"]
    tape = objects["Drux_VHS"]
    wing = objects["Drux_Wing_R"]
    hinge = objects["VHS_Flap_Hinge"]
    tv = objects["CRT_Rig"]
    tv_rotation = tv.matrix_world.to_quaternion()
    forward = tv_rotation @ Vector((0, 0, 1))
    slot = objects["VHS_Flap"].matrix_world.translation + forward * 0.057
    scene.frame_set(stand)
    start = root.location.copy()
    destination = slot + forward * 0.83 + tv_rotation @ Vector((-0.64, 0, 0))
    destination.y = floor
    walk = stand + 10
    arrive = walk + 90
    yaw = radians(81)
    key(root, "rotation_euler", walk, (0, yaw, 0))
    key(root, "location", walk, start)
    for i in range(1, 16):
        frame = walk + i * 6
        point = start.lerp(destination, i / 15)
        point.y += 0.032 * (i % 2)
        key(root, "location", frame, point)
        key(root, "rotation_euler", frame, (0, yaw, radians((-1) ** i * 3 if i < 15 else 0)))
    for side, sign in (("L", 1), ("R", -1)):
        foot = objects[f"Drux_Foot_{side}"]
        rest = foot.location.copy()
        key(foot, "location", walk, rest)
        for i in range(1, 15):
            lift = 0.10 if (i + sign) % 2 == 0 else 0
            stride = sign * (0.29 if i % 2 else -0.29)
            key(foot, "location", walk + i * 6, rest + Vector((0, lift, stride)))
        key(foot, "location", arrive, rest)

    key(root, "rotation_euler", arrive + 9, (0, radians(112), 0))
    turn = arrive + 9
    approach = turn + 13
    load = approach + 13
    scene.frame_set(turn)
    key(tape, "location", turn, tape.location.copy())
    key(tape, "rotation_euler", turn, tape.rotation_euler.copy())
    key(wing, "location", turn, wing.location.copy())
    key(wing, "rotation_euler", turn, wing.rotation_euler.copy())
    transform = root.matrix_world.inverted()
    tape_rotation = (root.matrix_world.to_quaternion().inverted() @ tv_rotation
                     @ Quaternion((1, 0, 0), -pi / 2)).to_euler()
    shoulder = Vector((-0.55, 1.12, 0))
    for frame, depth in ((approach, 0.25), (load - 5, 0.07), (load, -0.35)):
        local = transform @ (slot + depth * forward)
        key(tape, "location", frame, local)
        key(tape, "rotation_euler", frame, tape_rotation)
        if frame < load:
            reach = local - shoulder
            key(wing, "location", frame, shoulder + reach * 0.49)
            key(wing, "rotation_euler", frame, Vector((0, -1, 0)).rotation_difference(reach).to_euler())
    key(wing, "location", load + 8, (-0.63, 0.95, 0))
    key(wing, "rotation_euler", load + 8, (0, 0, radians(-12.6)))

    for part in tape.children:
        key(part, "hide_render", load - 1, False)
        key(part, "hide_render", load, True)
    for frame, angle in ((approach - 2, 0), (approach + 4, 77),
                         (load - 2, 77), (load + 4, 0)):
        key(hinge, "rotation_euler", frame, (radians(angle), 0, 0))
    side_step = destination + tv_rotation @ Vector((-1.15, 0, 0.14))
    key(root, "location", load + 3, destination)
    key(root, "location", load + 22, side_step)
    key(root, "rotation_euler", load + 3, (0, radians(112), 0))
    key(root, "rotation_euler", load + 22, (0, radians(145), 0))
    for side, offset in (("L", 8), ("R", 15)):
        foot = objects[f"Drux_Foot_{side}"]
        scene.frame_set(arrive)
        rest = foot.location.copy()
        key(foot, "location", load + 3, rest)
        key(foot, "location", load + offset, rest + Vector((0, 0.10, 0)))
        key(foot, "location", load + offset + 5, rest)
    seated = load + 35
    sit_start = load + 22
    yaw = radians(145)
    scene.frame_set(sit_start)
    key(root, "scale", sit_start, root.scale.copy())
    key(root, "scale", seated, (root.scale.x * 1.04, root.scale.y * 0.89, root.scale.z))
    key(root, "rotation_euler", seated, (radians(-27), yaw, 0))
    feet = [objects[f"Drux_Foot_{side}"] for side in ("L", "R")]
    for foot in feet:
        rest = foot.location.copy()
        key(foot, "location", sit_start, rest)
        key(foot, "location", seated, rest + Vector((0, 0.06, 0.34)))

    # Keep the lowest posed point on the floor throughout the seated transition.
    body = objects["Drux_Body"]
    for frame in range(sit_start + 1, seated + 1):
        scene.frame_set(frame)
        height = min((part.matrix_world @ vertex.co).y
                     for part in (body, *feet) for vertex in part.data.vertices)
        point = side_step.copy()
        point.y = root.location.y + (floor - height)
        key(root, "location", frame, point)
    return approach, load, seated, forward


def countdown_image(digit):
    import numpy as np

    width, height = 480, 360
    x, y = np.meshgrid(np.linspace(-4 / 3, 4 / 3, width), np.linspace(-1, 1, height))
    radius = np.hypot(x, y)
    image = np.full(x.shape, 0.28, dtype=np.float32)
    image[(np.abs(x) < 0.008) | (np.abs(y) < 0.008)] = 0.48
    for size in (0.53, 0.66):
        image[np.abs(radius - size) < 0.012] = 0.55
    segments = {
        "a": (0, 0.30, 0.136, 0.028), "b": (0.15, 0.155, 0.027, 0.124),
        "c": (0.15, -0.155, 0.027, 0.124), "d": (0, -0.30, 0.136, 0.028),
        "e": (-0.15, -0.155, 0.027, 0.124), "g": (0, 0, 0.136, 0.028),
    }
    for segment in {3: "abcdg", 2: "abdeg", 1: ""}[digit]:
        cx, cy, rx, ry = segments[segment]
        image[(abs(x - cx) < rx) & (abs(y - cy) < ry)] = 0.86
    if digit == 1:
        image[(abs(x) < 0.035) & (abs(y) < 0.30)] = 0.86
        image[(abs(x) < 0.12) & (abs(y + 0.28) < 0.03)] = 0.86
        image[(x < 0.02) & (x > -0.16) & (abs(y - x - 0.28) < 0.037)] = 0.86
    image[::3] *= 0.76
    rgba = np.stack((image * 0.81, image, image * 0.84, np.ones_like(image)), axis=-1)
    texture = bpy.data.images.new(f"CRT_Countdown_{digit}", width, height, alpha=False)
    texture.pixels.foreach_set(rgba.ravel())
    texture.pack()
    return texture


def mix(nodes, links, first, second):
    node = nodes.new("ShaderNodeMixRGB")
    for channel, source in zip((1, 2), (first, second)):
        if isinstance(source, bpy.types.NodeSocket):
            links.new(source, node.inputs[channel])
        else:
            node.inputs[channel].default_value = source
    return node


def animate_socket(socket, points):
    for frame, value in points:
        key(socket, "default_value", frame, value)


def start_crt(scene, screen, front, approach, load, video):
    fps = scene.render.fps
    first = load + 14
    fade = first + 3 * fps
    finish = fade + fps
    material = screen.data.materials[0].copy()
    screen.data.materials[0] = material
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    glass = nodes.get("Principled BSDF")
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "Screen_UV"
    coordinates = nodes.new("ShaderNodeTexCoord")
    test_cards = []
    for digit in (3, 2, 1):
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = countdown_image(digit)
        links.new(uv.outputs["UV"], tex.inputs["Vector"])
        test_cards.append(tex.outputs["Color"])
    switch_2 = mix(nodes, links, test_cards[0], test_cards[1])
    animate_socket(switch_2.inputs[0], ((first + fps - 1, 0), (first + fps, 1)))
    switch_1 = mix(nodes, links, switch_2.outputs[0], test_cards[2])
    animate_socket(switch_1.inputs[0], ((first + 2 * fps - 1, 0), (first + 2 * fps, 1)))
    startup = mix(nodes, links, switch_1.outputs[0], (1, 0.94, 0.82, 1))
    animate_socket(startup.inputs[0], ((load + 4, 1), (load + 10, 1), (first, 0)))

    destination = (0, 0, 0, 1)
    if video:
        clip = nodes.new("ShaderNodeTexImage")
        clip.image = bpy.data.images.load(str(video), check_existing=True)
        if clip.image.source != "MOVIE":
            raise ValueError("--video-source must be a video file.")
        clip.image_user.frame_start = fade
        clip.image_user.frame_duration = max(1, clip.image.frame_duration)
        clip.image_user.use_auto_refresh = True
        links.new(coordinates.outputs["Window"], clip.inputs["Vector"])
        destination = clip.outputs["Color"]
    transition = mix(nodes, links, startup.outputs[0], destination)
    animate_socket(transition.inputs[0], ((fade, 0), (finish, 1)))

    glow = nodes.new("ShaderNodeEmission")
    links.new(transition.outputs[0], glow.inputs["Color"])
    output = nodes.get("Material Output")
    blend = nodes.new("ShaderNodeMixShader")
    links.new(glass.outputs[0], blend.inputs[1])
    links.new(glow.outputs[0], blend.inputs[2])
    links.new(blend.outputs[0], output.inputs["Surface"])
    animate_socket(blend.inputs[0], ((load + 5, 0), (load + 7, 1)))
    animate_socket(glow.inputs["Strength"], ((load + 7, 2.4), (first, 0.85), (fade, 0.85), (finish, 1)))

    center = screen.matrix_world @ Vector((0, 0, 0.085))
    axes = screen.matrix_world.to_quaternion()
    data = bpy.data.lights.new("CRT_Spill", "AREA")
    data.shape = "DISK"
    data.size = 1.0
    data.color = (0.72, 1, 0.78)
    spill = bpy.data.objects.new("CRT_Spill", data)
    scene.collection.objects.link(spill)
    spill.location = center + front * 0.1
    spill.rotation_euler = front.to_track_quat("-Z", "Y").to_euler()
    light_cues = ((load + 5, 0), (load + 7, 130), (first, 42), (finish, 18))
    for frame, power in light_cues:
        key(data, "energy", frame, power)

    camera = scene.camera
    for channel in ("location", "rotation_euler"):
        camera.keyframe_insert(data_path=channel, frame=approach - 25)
    camera.data.keyframe_insert(data_path="ortho_scale", frame=approach - 25)
    close = center + Vector((-0.43, 0.65, 7.2))
    focus = center + Vector((-0.40, -0.49, 0))
    direction = (close - focus).normalized()
    right = Vector((0, 1, 0)).cross(direction).normalized()
    up = direction.cross(right)
    key(camera, "location", approach - 2, close)
    key(camera, "rotation_euler", approach - 2, Matrix((right, up, direction)).transposed().to_euler())
    key(camera.data, "ortho_scale", approach - 2, 4.65)
    key(camera, "location", load + 5, close)
    key(camera, "rotation_euler", load + 5, camera.rotation_euler.copy())
    key(camera.data, "ortho_scale", load + 5, 4.65)
    watch = close + Vector((-0.75, 0, 0))
    watch_angle = camera.rotation_euler.copy()
    for frame in (first + 6, first + fps - 2):
        key(camera, "location", frame, watch)
        key(camera, "rotation_euler", frame, watch_angle)
        key(camera.data, "ortho_scale", frame, 5.45)
    key(camera, "location", fade - 8, center + front * 0.23)
    key(camera, "rotation_euler", fade - 8, axes.to_euler())
    key(camera.data, "ortho_scale", fade - 8, 1.29)
    scene.frame_end = finish
    return first, fade, finish


def animate_vhs(scene, objects, load):
    """Keep the stopped counter steady except for its faulty segment."""
    def strength(obj):
        tree = obj.active_material.node_tree
        tree.animation_data_clear()
        return next(node for node in tree.nodes if node.type == "EMISSION").inputs["Strength"]

    def switch(socket, frame, value):
        socket.default_value = value
        socket.keyframe_insert(data_path="default_value", frame=frame)

    for name, before, after in (("Standby", 2.0, 0.015), ("Play", 0.015, 2.0)):
        socket = strength(objects[f"VHS_LED_{name}"])
        switch(socket, scene.frame_start, before)
        switch(socket, load - 1, before)
        switch(socket, load, after)

    segments = ("abcdef", "bc", "abdeg", "abcdg", "bcfg",
                "acdfg", "acdefg", "abc", "abcdefg", "abcdfg")
    dead = ("af", "c", "bd", "eg")
    rng = random.Random(82)
    flicker = {
        frame: 1.8 if rng.random() > 0.35 else 0.015
        for frame in range(scene.frame_start, load, 6)
    }
    for digit in range(4):
        for segment in "abcdefg":
            socket = strength(objects[f"Counter_{digit}_{segment}"])
            previous = None
            for frame in range(scene.frame_start, scene.frame_end + 1):
                count = max(0, (frame - load) // 6)
                numeral = int(f"{count % 10000:04d}"[digit])
                value = 0.015
                if segment in segments[numeral] and segment not in dead[digit]:
                    value = 0.25 if (digit, segment) == (1, "b") else 1.8
                if (digit, segment) == (3, "c") and frame < load:
                    flicker_frame = frame - (frame - scene.frame_start) % 6
                    value = flicker[flicker_frame]
                if value != previous:
                    if previous is not None:
                        switch(socket, frame - 1, previous)
                    switch(socket, frame, value)
                    previous = value


def add_soundtrack(scene, impact, approach, load):
    """Synthesize a mono soundtrack and align its cues with the animation."""
    import wave

    import numpy as np

    rate = 44100
    fps = scene.render.fps / scene.render.fps_base
    rng = np.random.default_rng(82)
    samples = round((scene.frame_end - scene.frame_start + 1) * rate / fps)

    rain = rng.normal(0, 1, samples + 8)
    rain = np.convolve(rain, np.ones(9) / 9, mode="valid")
    mix = 0.035 * rain

    def cue(frame, duration, envelope, signal):
        start = round((frame - scene.frame_start) * rate / fps)
        length = min(round(duration * rate), samples - start)
        if length <= 0:
            return
        t = np.arange(length) / rate
        # Give each transient a short attack to avoid a digital click.
        attack = np.minimum(t / 0.0015, 1)
        mix[start:start + length] += attack * envelope(t) * signal(t)

    def noise(t):
        return rng.uniform(-1, 1, t.size)

    cue(impact, 0.28, lambda t: 0.42 * np.exp(-20 * t),
        lambda t: 0.78 * np.sin(2 * np.pi * (82 * t - 70 * t * t)) + 0.22 * noise(t))
    cue(approach, 0.12, lambda t: 0.11 * np.exp(-28 * t),
        lambda t: noise(t) + 0.25 * np.sin(2 * np.pi * 390 * t))
    cue(load - 5, 0.20, lambda t: 0.09 * np.sin(np.pi * t / 0.20),
        lambda t: noise(t) * (0.75 + 0.25 * np.sin(2 * np.pi * 46 * t)))
    cue(load, 0.10, lambda t: 0.28 * np.exp(-48 * t),
        lambda t: 0.60 * noise(t) + 0.40 * np.sin(2 * np.pi * 310 * t))
    for frame in (impact - 20, impact - 12, load + 6, load + 9):
        cue(frame, 0.065, lambda t: 0.055 * np.exp(-62 * t), noise)

    fade = min(round(0.15 * rate), samples // 2)
    mix[:fade] *= np.linspace(0, 1, fade)
    mix[-fade:] *= np.linspace(1, 0, fade)
    path = RENDERS / "drux_soundtrack.wav"
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes((mix.clip(-1, 1) * 32767).astype("<i2").tobytes())

    editor = scene.sequence_editor_create()
    strips = editor.strips if hasattr(editor, "strips") else editor.sequences
    strip = strips.new_sound("Drux · Suoni della scena", str(path), 1, scene.frame_start)
    strip.sound.pack()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stills", action="store_true")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--video-source", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    video = args.video_source.expanduser().resolve(strict=True) if args.video_source else None
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    objects = bpy.data.objects
    impact = scene.frame_end - 23
    floor = min((objects["Floor_3D"].matrix_world @ v.co).y for v in objects["Floor_3D"].data.vertices)
    stand = recover(scene, objects, impact)
    approach, load, seated, front = walk_and_load(scene, objects, stand, floor)
    first, fade, finish = start_crt(scene, objects["CRT_Screen"], front, approach, load, video)
    animate_vhs(scene, objects, load)
    scene.timeline_markers.new("Cassetta inserita", frame=load)
    for name, frame in (("Urto", impact), ("In piedi", stand), ("Verso il CRT", stand + 10), ("VHS", approach),
                        ("Avvio CRT", load + 7), ("Seduto", seated), ("3", first), ("2", first + scene.render.fps),
                        ("1", first + 2 * scene.render.fps), ("Dissolvenza", fade)):
        scene.timeline_markers.new(name, frame=frame)
    RENDERS.mkdir(exist_ok=True)
    add_soundtrack(scene, impact, approach, load)
    scene.frame_set(1)
    scene.render.filepath = str(RENDERS / "drux_play.png")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    if args.stills:
        stills = (("reaction", impact + 3), ("stand", stand), ("vhs", approach),
                  ("seated", seated), ("countdown", fade - 6), ("fade", finish))
        for name, frame in stills:
            scene.frame_set(frame)
            scene.render.filepath = str(RENDERS / f"drux_play_{name}.png")
            bpy.ops.render.render(write_still=True)
    if args.preview:
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.audio_codec = "AAC"
        scene.render.filepath = str(RENDERS / "drux_play_")
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
