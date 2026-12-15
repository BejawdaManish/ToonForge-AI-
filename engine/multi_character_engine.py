import bpy
import math
import shutil
import subprocess
import sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets/characters'
OUTPUT = ROOT / 'outputs'
FRAMES = OUTPUT / 'multi_character_frames'
FPS = 24
TOTAL = 144
PREVIEW = '--preview' in sys.argv
FRAMES.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ASSETS / 'character_talking.blend'))
scene = bpy.context.scene
rig = bpy.data.objects['ToonForge_Rig']
scene.frame_set(1)
originals = [rig] + list(rig.children_recursive)
for obj in originals:
    obj.animation_data_clear()
rig.data.pose_position = 'POSE'
for bone in rig.pose.bones:
    bone.matrix_basis = Matrix.Identity(4)
    bone.rotation_mode = 'XYZ'
bpy.context.view_layer.update()
# Duplicate the complete hierarchy and remap internal constraint targets.
copies = {}
for obj in originals:
    new = obj.copy()
    if obj.data is not None:
        new.data = obj.data.copy()
    new.animation_data_clear()
    scene.collection.objects.link(new)
    copies[obj] = new
for obj, new in copies.items():
    if obj.parent in copies:
        new.parent = copies[obj.parent]
        new.matrix_parent_inverse = obj.matrix_parent_inverse.copy()
        new.matrix_basis = obj.matrix_basis.copy()
    for constraint in new.constraints:
        if hasattr(constraint, 'target') and constraint.target in copies:
            constraint.target = copies[constraint.target]
    for modifier in new.modifiers:
        if modifier.type == 'ARMATURE' and modifier.object in copies:
            modifier.object = copies[modifier.object]
rig_b = copies[rig]
for bone in rig_b.pose.bones:
    for constraint in bone.constraints:
        for attr in ('target', 'pole_target'):
            if hasattr(constraint, attr) and getattr(constraint, attr) in copies:
                setattr(constraint, attr, copies[getattr(constraint, attr)])
A = {obj.name: obj for obj in originals}
B = {obj.name: copies[obj] for obj in originals}
for prefix, group in [('A', A), ('B', B)]:
    for name, obj in group.items():
        obj.name = prefix + '_' + name
        if obj.type == 'MESH':
            obj.hide_render = False
            obj.hide_viewport = False
            obj.hide_set(False)
    group['Tongue'].hide_render = True
body = B['Body']
for i, mat in enumerate(body.data.materials):
    if mat:
        red = mat.copy()
        red.name = 'Character_B_Red_Shirt'
        red.diffuse_color = (.8,.045,.035,1)
        if red.use_nodes:
            shader = red.node_tree.nodes.get('Principled BSDF')
            if shader: shader.inputs['Base Color'].default_value = red.diffuse_color
        body.data.materials[i] = red
rig.location.x -= 1.15
rig_b.location.x += 1.15
rig.rotation_euler.z = math.radians(10)
rig_b.rotation_euler.z = math.radians(-10)
bpy.context.view_layer.update()
# Local transforms preserve bone parenting. Mouth scales are relative to
# the first frame of the talking asset, whose mouth is nearly closed.
for group, actor, phase in [(A,rig,0),(B,rig_b,1)]:
    mouth = group['Mouth']
    mouth_base = mouth.scale.copy()
    eyes = [group[s+'_'+p] for s in ('Left','Right') for p in ('Eye','Eye_White','Pupil')]
    eye_base = {o.name:o.scale.copy() for o in eyes}
    head = actor.pose.bones['Head']
    for frame in range(1,TOTAL+1):
        t = (frame-1)/FPS
        speaking = (t < 3) if phase == 0 else (t >= 3)
        opening = .8 + 8*abs(math.sin(t*13)) if speaking else 1
        mouth.scale = mouth_base.copy()
        mouth.scale.z *= opening
        mouth.keyframe_insert(data_path='scale',frame=frame)
        blink = 1.0
        for center in (1.1+phase*.5,4.1+phase*.5):
            blink = min(blink, .07+.93*min(1,abs(t-center)/.12))
        for eye in eyes:
            eye.scale = eye_base[eye.name].copy()
            eye.scale.z *= blink
            eye.keyframe_insert(data_path='scale',frame=frame)
        head.rotation_euler = (.035*math.sin(t*3+phase),0,.04*math.sin(t*2+phase))
        head.keyframe_insert(data_path='rotation_euler',frame=frame)
        arm = actor.pose.bones['Right_Upper_Arm' if phase==0 else 'Left_Upper_Arm']
        arm.rotation_euler = (.22*math.sin(t*4) if speaking else 0,0,0)
        arm.keyframe_insert(data_path='rotation_euler',frame=frame)
scene.frame_start=1
scene.frame_end=TOTAL
scene.render.fps=FPS
scene.render.fps_base=1
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=640
scene.render.resolution_y=360
scene.render.resolution_percentage=100
camera=scene.camera
camera.animation_data_clear()
camera.location=(0,-12,3.1)
camera.rotation_euler=(Vector((0,0,2))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO'
camera.data.ortho_scale=6.5
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(FRAMES/'frame_')
scene.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/'character_multi.blend'))
if PREVIEW:
    scene.frame_set(35)
    scene.render.filepath=str(OUTPUT/'multi_character_preview.png')
    bpy.ops.render.render(write_still=True)
else:
    if not shutil.which('ffmpeg'):
        raise RuntimeError('FFmpeg is not available on PATH')
    bpy.ops.render.render(animation=True)
    subprocess.run(['ffmpeg','-y','-framerate',str(FPS),'-start_number','1','-i',str(FRAMES/'frame_%04d.png'),'-frames:v',str(TOTAL),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(OUTPUT/'multi_character_test.mp4')],check=True)
print('TOONFORGE MULTI CHARACTER SUCCESS')
