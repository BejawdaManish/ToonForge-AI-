import bpy
import math
import subprocess
import shutil
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets/characters'
OUTPUT = ROOT / 'outputs'
FRAMES = OUTPUT / 'facial_frames'
FPS = 24
TOTAL = 240
FRAMES.mkdir(parents=True, exist_ok=True)
if not shutil.which('ffmpeg'):
    raise RuntimeError('FFmpeg is not available on PATH')
bpy.ops.wm.open_mainfile(filepath=str(ASSETS / 'character_ik.blend'))
scene = bpy.context.scene
rig = bpy.data.objects['ToonForge_Rig']
rig.animation_data_clear()
rig.data.pose_position = 'POSE'
for b in rig.pose.bones:
    b.matrix_basis = Matrix.Identity(4)
    b.rotation_mode = 'XYZ'
bpy.context.view_layer.update()
# Build eyebrows in the neutral head's world coordinate system.
for side, x in [('Left', -.27), ('Right', .27)]:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=(x,-.55,3.63))
    obj = bpy.context.object
    obj.name = side + '_Eyebrow'
    obj.scale = (.15,.035,.035)
    obj.data.materials.append(bpy.data.materials['Outline'])
    for p in obj.data.polygons: p.use_smooth = True
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = 'BONE'
    obj.parent_bone = 'Head'
    bpy.context.view_layer.update()
    obj.matrix_world = world
bpy.context.view_layer.update()
names = ['Mouth','Tongue'] + [s+'_'+p for s in ('Left','Right') for p in ('Eye','Eye_White','Pupil','Eyebrow')]
objects = {n:bpy.data.objects[n] for n in names}
base = {n:o.matrix_world.copy() for n,o in objects.items()}
head = rig.pose.bones['Head']
head_base = (rig.matrix_world @ head.matrix).copy()
# eye openness, mouth width, mouth height, brow lift, brow tilt, tongue visibility scale
expressions = {
 'neutral': (1, .85,.45,0,0,.35),
 'happy': (.72,1.18,1.1,.045,.12,1),
 'sad': (.8,.7,.35,-.025,-.28,.08),
 'angry': (.58,.95,.28,-.055,.38,.08),
 'surprised': (1.13,.65,1.65,.09,0,.7),
 'sleepy': (.24,.75,.35,-.04,0,.12),
}
# Start times; blend over the first 0.3 seconds of each segment.
timeline = [(0,'neutral'),(1,'happy'),(2.5,'sad'),(4,'angry'),(5.5,'surprised'),(7,'sleepy'),(8.5,'neutral')]
def smooth(x):
    x=max(0,min(1,x)); return x*x*(3-2*x)
def expression(t):
    i=max(i for i,(start,_) in enumerate(timeline) if start<=t)
    a=expressions[timeline[max(0,i-1)][1]]; b=expressions[timeline[i][1]]
    w=smooth((t-timeline[i][0])/.3)
    return [x+(y-x)*w for x,y in zip(a,b)]
def apply(n, scale=(1,1,1), offset=(0,0,0), tilt=0):
    m=base[n].copy()
    loc,rot,sc=m.decompose()
    loc += Vector(offset)
    rot=(Matrix.Rotation(tilt,3,'Y') @ rot.to_matrix()).to_quaternion()
    target=Matrix.LocRotScale(loc,rot,Vector([sc[i]*scale[i] for i in range(3)]))
    # Follow the current head pose, while editing in neutral face coordinates.
    objects[n].matrix_world = (rig.matrix_world @ head.matrix) @ head_base.inverted() @ target
    o=objects[n]
    o.rotation_mode='QUATERNION'
    for path in ('location','rotation_quaternion','scale'):
        o.keyframe_insert(data_path=path,frame=frame)
for frame in range(1,TOTAL+1):
    t=(frame-1)/FPS
    eye,mw,mh,lift,tilt,tongue=expression(t)
    blink=1
    for center in (0.7,2.1,3.7,5.2,6.8,8.2,9.5):
        blink=min(blink, .055+.945*smooth(abs(t-center)/.13))
    eye*=blink
    head.rotation_euler=(.025*math.sin(t*2),0,.04*math.sin(t*2.3))
    head.keyframe_insert(data_path='rotation_euler',frame=frame)
    bpy.context.view_layer.update()
    for side,sign in [('Left',-1),('Right',1)]:
        for part in ('Eye','Eye_White','Pupil'):
            dx=.035*math.sin(t*2.1) if part=='Pupil' else 0
            dz=.01*math.sin(t*1.7)*eye if part=='Pupil' else 0
            apply(side+'_'+part,(1,1,eye),(dx,0,dz))
        apply(side+'_Eyebrow',offset=(0,0,lift),tilt=sign*tilt)
    # Procedural talking demonstration, not audio-driven lip sync.
    talk = 0.35*(.5+.5*math.sin(t*22)) if 8.8<t<9.7 else 0
    apply('Mouth',(mw,1,mh+talk))
    apply('Tongue',(min(1,mw),1,max(.01,tongue*min(1,mh+talk))), (0,0,.05*(1-min(1,mh+talk))))
scene.frame_start=1
scene.frame_end=TOTAL
scene.render.fps=FPS
scene.render.fps_base=1
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=360
scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(FRAMES/'frame_')
scene.render.use_overwrite=True
camera=scene.camera
camera.animation_data_clear()
camera.location=(0,-9,3.25)
camera.rotation_euler=(Vector((0,0,3.25))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO'
camera.data.ortho_scale=3.3
for n in ('Body','Body_Outline'):
    o=bpy.data.objects.get(n)
    if o: o.hide_render=False; o.hide_viewport=False; o.hide_set(False)
scene.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/'character_facial.blend'))
bpy.ops.render.render(animation=True)
video=OUTPUT/'facial_test.mp4'
subprocess.run(['ffmpeg','-y','-framerate',str(FPS),'-start_number','1','-i',str(FRAMES/'frame_%04d.png'),'-frames:v',str(TOTAL),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],check=True)
print('TOONFORGE FACIAL ANIMATION SUCCESS:',video)
