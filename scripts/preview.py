
import bpy
import os

ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

scene = bpy.context.scene

# Rendering
scene.render.resolution_percentage = 100
scene.eevee.taa_render_samples = 64
scene.render.ffmpeg.constant_rate_factor = 'HIGH'

# Durata anteprima: 5 secondi
scene.frame_start = 1
scene.frame_end = 150

# Esportazione video
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'

scene.render.filepath = os.path.join(
    ROOT, "renders", "preview.mp4"
)

bpy.ops.render.render(animation=True)
