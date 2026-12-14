import bpy
import math
import subprocess
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'assets/characters/character_01.blend'
out = ROOT / 'outputs'
assets = ROOT / 'assets/animations'
frames = out / 'wave_frames'
for folder in (out, assets, frames):
    folder.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene

def pivot(name, location, parent=None):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    obj.location = location
    if parent:
        attach(obj, parent)
    return obj

def attach(obj, parent):
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world

objects = list(scene.objects)
print('Scene objects:', [o.name for o in objects])
meshes = [o for o in objects if o.type == 'MESH' and not any(s in o.name.lower() for s in ('ground', 'floor', 'plane', 'background'))]
root = pivot('Motion_Root', (0,0,0))
for obj in meshes:
    attach(obj, root)
head = pivot('Head_Control', (0,0,2.5), root)
for obj in meshes:
    if any(s in obj.name.lower() for s in ('head','eye','pupil','mouth','tongue','brow')):
        attach(obj, head)
arm = pivot('Wave_Shoulder', (0.4,0,2.3), root)
arm_parts = [o for o in meshes if 'right' in o.name.lower() and any(s in o.name.lower() for s in ('arm','hand','elbow'))]
if not arm_parts:
    raise RuntimeError('Right arm objects not found. See Scene objects above.')
for obj in arm_parts:
    attach(obj, arm)
mouth_parts = [o for o in meshes if 'mouth' in o.name.lower() or 'tongue' in o.name.lower()]
base_scales = {o.name: o.scale.copy() for o in mouth_parts}
scene.frame_start = 1
scene.frame_end = 120
scene.render.fps = 24
scene.render.fps_base = 1
for frame in range(1,121):
    t = (frame-1)/24
    envelope = min(1,t*2,(120-frame)/12)
    root.location.z = 0.055*(1-math.cos(2*math.pi*t*1.5))
    head.rotation_euler.y = 0.09*math.sin(2*math.pi*t*0.7)
    arm.rotation_euler.y = envelope*(-1.65+0.28*math.sin(2*math.pi*t*2))
    root.keyframe_insert(data_path='location',frame=frame)
    head.keyframe_insert(data_path='rotation_euler',frame=frame)
    arm.keyframe_insert(data_path='rotation_euler',frame=frame)
    for obj in mouth_parts:
        obj.scale = base_scales[obj.name].copy()
        obj.scale.z *= 0.65+0.35*math.sin(2*math.pi*t*3)
        obj.keyframe_insert(data_path='scale',frame=frame)
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples'):
    scene.eevee.taa_render_samples = 16
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(frames / 'frame_')
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(assets / 'character_wave.blend'))
bpy.ops.render.render(animation=True)
video = out / 'first_animation.mp4'
subprocess.run(['ffmpeg','-y','-framerate','24','-start_number','1','-i',str(frames/'frame_%04d.png'),'-frames:v','120','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],check=True)
print('TOONFORGE ANIMATION SUCCESS:', video)
