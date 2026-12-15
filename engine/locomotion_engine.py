import bpy
import math
import subprocess
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'assets/characters/character_ik.blend'
OUTPUT = ROOT / 'outputs'
FRAMES = OUTPUT / 'locomotion_frames'
FPS = 24
DURATION = 10
TOTAL = FPS * DURATION
PREVIEW_ONLY = False
FRAMES.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene = bpy.context.scene
rig = bpy.data.objects['ToonForge_Rig']
rig.animation_data_clear()
rig.data.pose_position = 'POSE'
for b in rig.pose.bones:
    b.rotation_mode = 'XYZ'
    b.matrix_basis.identity()
for name in ('Body', 'Body_Outline'):
    obj = bpy.data.objects.get(name)
    if obj:
        obj.hide_render = False
        obj.hide_viewport = False
        obj.hide_set(False)
bpy.context.view_layer.update()

def smooth(u):
    u = max(0.0, min(1.0, u))
    return u*u*(3-2*u)

def offset(name, xyz):
    b = rig.pose.bones[name]
    b.location = b.bone.matrix_local.to_3x3().inverted() @ Vector(xyz)

# Each segment starts and ends with both feet under the body.
# Stance targets remain fixed in armature/world space (rig object is stationary).
# Negative Y is forward in the existing character asset.
segments = [(1.0, 4.0, -1.8, 4, 0.18),
            (4.5, 7.0, -2.5, 5, 0.27),
            (7.5, 9.5, 1.0, 3, 0.15)]

def trajectory(t):
    y = 0.0
    for start, end, distance, steps, lift in segments:
        if t >= end:
            y += distance
        elif t > start:
            return y + distance*smooth((t-start)/(end-start))
        else:
            break
    return y

def feet(t):
    for start, end, distance, steps, lift in segments:
        if start <= t < end:
            dt = (end-start)/steps
            k = min(steps-1, int((t-start)/dt))
            a = start+k*dt
            u = (t-a)/dt
            moving = k % 2
            # The last two steps bring both feet to the final position.
            pos = []
            for side in range(2):
                previous = k-2 if side == moving else k-1
                old = trajectory(start) if previous < 0 else trajectory(min(end, start+(previous+2)*dt))
                if side == moving:
                    new = trajectory(min(end, a+2*dt))
                    pos.append((old+(new-old)*smooth(u), lift*math.sin(math.pi*u)**2))
                else:
                    pos.append((old, 0.0))
            return pos, math.sin(math.pi*u)*(1 if moving==0 else -1), lift
    y = trajectory(t)
    return [(y,0),(y,0)], 0.0, 0.0

camera = scene.camera
camera.animation_data_clear()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 5.8
for frame in range(1,TOTAL+1):
    t = (frame-1)/FPS
    y = trajectory(t)
    targets, swing, lift = feet(t)
    # Root translates the body; IK controllers are independent, unparented bones.
    offset('Root', (0,y,0))
    offset('Pelvis', (0,0,-0.16 + 0.025*abs(swing)))
    for i, side in enumerate(('Left','Right')):
        fy, z = targets[i]
        offset(side+'_Foot_IK', (0,fy,z))
        offset(side+'_Knee_Pole', (0,y,0))
        rig.pose.bones[side+'_Upper_Arm'].rotation_euler.x = (1 if i==0 else -1)*0.40*swing
    rig.pose.bones['Head'].rotation_euler.z = 0.025*swing
    for b in rig.pose.bones:
        b.keyframe_insert(data_path='location', frame=frame)
        b.keyframe_insert(data_path='rotation_euler', frame=frame)
    camera.location = (5,y-10,3.2)
    camera.rotation_euler = (Vector((0,y,2))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.keyframe_insert(data_path='location',frame=frame)
    camera.keyframe_insert(data_path='rotation_euler',frame=frame)

scene.frame_start = 1
scene.frame_end = TOTAL
scene.render.fps = FPS
scene.render.fps_base = 1
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(FRAMES/'frame_')
scene.render.use_overwrite = True
scene.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/characters/character_locomotion.blend'))
if PREVIEW_ONLY:
    for f in (40,65,120,150,200):
        scene.frame_set(f)
        scene.render.filepath = str(OUTPUT/f'locomotion_pose_{f}.png')
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
    video = OUTPUT/'locomotion_test.mp4'
    subprocess.run(['ffmpeg','-y','-framerate',str(FPS),'-start_number','1','-i',str(FRAMES/'frame_%04d.png'),'-frames:v',str(TOTAL),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],check=True)
    print('LOCOMOTION VIDEO:',video)
