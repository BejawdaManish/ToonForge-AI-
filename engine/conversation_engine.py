import bpy
import math
import json
import wave
import shutil
import subprocess
import sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'
WORK = OUT / 'conversation_audio'
FRAMES = OUT / 'conversation_frames'
ASSETS = ROOT / 'assets/characters'
FPS = 30
PREVIEW = '--preview' in sys.argv
STORY_FILE = OUT / 'stories/story.json'

if not STORY_FILE.exists():
    raise FileNotFoundError(
        'Generate a story using story_director.py first'
    )

story = json.loads(
    STORY_FILE.read_text(encoding='utf-8-sig')
)

SCRIPT = [
    (line['speaker'], line['text'].strip())
    for line in story['dialogue']
]

if not SCRIPT or any(
    speaker not in ('A', 'B') or not text
    for speaker, text in SCRIPT
):
    raise ValueError('Invalid story dialogue')

print('Story:', story['title'])
print('Environment:', story['environment'])
print('Dialogue lines:', len(SCRIPT))
MODELS = {'A':'en_US-lessac-medium', 'B':'en_US-ryan-medium'}
SHAPES = {'X':(.8,.10),'A':(.85,.045),'B':(1,.24),'C':(1.05,.85),
          'D':(.95,1.65),'E':(.68,1.05),'F':(.4,.65),'G':(.85,.20),'H':(.8,.75)}
for folder in (WORK, FRAMES): folder.mkdir(parents=True, exist_ok=True)
python = ROOT / 'venv/Scripts/python.exe'
rhubarb = ROOT / 'tools/rhubarb/rhubarb.exe'
if not rhubarb.exists(): rhubarb = ROOT / 'engine/tools/rhubarb/rhubarb/rhubarb.exe'
ffmpeg = shutil.which('ffmpeg')
for p in (python,rhubarb,ASSETS/'character_multi.blend'):
    if not p.exists(): raise FileNotFoundError(p)
if not ffmpeg: raise RuntimeError('FFmpeg not on PATH')
# Normalize every voice to the same PCM format before concatenation.
segments = []
rate = 24000
cursor = 0
pcm = bytearray()
for i,(speaker,text) in enumerate(SCRIPT):
    model = ROOT/'assets/voices'/(MODELS[speaker]+'.onnx')
    if not model.exists(): raise FileNotFoundError(model)
    raw = WORK/f'line_{i}_raw.wav'
    audio = WORK/f'line_{i}.wav'
    cuefile = WORK/f'line_{i}.json'
    subprocess.run([str(python),'-m','piper','-m',str(model),'-f',str(raw)],input=text+'\n',text=True,encoding='utf-8',check=True)
    subprocess.run([ffmpeg,'-y','-i',str(raw),'-ac','1','-ar',str(rate),'-c:a','pcm_s16le',str(audio)],check=True)
    subprocess.run([str(rhubarb),'-f','json','-o',str(cuefile),str(audio)],check=True)
    with wave.open(str(audio),'rb') as w:
        count=w.getnframes(); data=w.readframes(count)
    segments.append((speaker,cursor/rate,(cursor+count)/rate,json.loads(cuefile.read_text(encoding='utf-8-sig'))['mouthCues']))
    pcm.extend(data); cursor+=count
    gap=int(rate*.35); pcm.extend(bytes(gap*2)); cursor+=gap
TOTAL=math.ceil(cursor/rate*FPS)
# Phase 9: Export dialogue timeline.
timeline = [
    {
        "speaker": speaker,
        "start": start,
        "end": end
    }
    for speaker, start, end, cues in segments
]

(WORK / "timeline.json").write_text(
    json.dumps(timeline, indent=4),
    encoding="utf-8"
)

print("TOONFORGE TIMELINE SUCCESS")
# Pad to the exact video duration, avoiding truncated final speech.
pad=math.ceil(TOTAL/FPS*rate)-cursor
pcm.extend(bytes(max(0,pad)*2))
combined=WORK/'conversation.wav'
with wave.open(str(combined),'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)

bpy.ops.wm.open_mainfile(filepath=str(ASSETS/'character_multi.blend'))
scene=bpy.context.scene
scene.frame_set(1)
actors={}
for prefix in ('A','B'):
    rig=bpy.data.objects[prefix+'_ToonForge_Rig']
    group={o.name[len(prefix)+1:]:o for o in rig.children_recursive if o.name.startswith(prefix+'_')}
    for o in [rig]+list(rig.children_recursive): o.animation_data_clear()
    rig.data.pose_position='POSE'
    for b in rig.pose.bones:
        b.matrix_basis=Matrix.Identity(4); b.rotation_mode='XYZ'
    bpy.context.view_layer.update()
    mouth=group['Mouth']; tongue=group['Tongue']
    # Restore mouth proportions from the original character's known world scale.
    # Bone parenting is retained; local scale ratios are taken from frame 1.
    mb=mouth.scale.copy(); mb.x*=1/.8; mb.z*=1/.10
    eyes=[group[s+'_'+p] for s in ('Left','Right') for p in ('Eye','Eye_White','Pupil')]
    actors[prefix]=(rig,group,mb,tongue.scale.copy(),{o.name:o.scale.copy() for o in eyes})

def cue_at(t):
    for speaker,start,end,cues in segments:
        if start<=t<end:
            for cue in cues:
                if cue['start']<=t-start<cue['end']: return speaker, cue['value']
            return speaker,'X'
    return None,'X'

for frame in range(1,TOTAL+1):
    t=(frame-1)/FPS
    speaker,shape=cue_at(t)
    for prefix,(rig,g,mb,tb,eb) in actors.items():
        active=prefix==speaker
        phase=0 if prefix=='A' else 1
        mw,mh=SHAPES.get(shape,SHAPES['X']) if active else SHAPES['X']
        mouth=g['Mouth']; mouth.scale=(mb.x*mw,mb.y,mb.z*mh)
        mouth.keyframe_insert(data_path='scale',frame=frame)
        tongue=g['Tongue']; tongue.hide_render=not active or mh<.35
        tongue.keyframe_insert(data_path='hide_render',frame=frame)
        # The original tongue is positioned for the closed mouth; leave it hidden
        # rather than risk protruding through the lip during this first test.
        tongue.hide_render=True
        tongue.keyframe_insert(data_path='hide_render',frame=frame)
        blink=.07+.93*min(1,abs((t+phase*.65+1.1)%3.2-1.6)/.12)
        for name,base in eb.items():
            eye=bpy.data.objects[name]; eye.scale=(base.x,base.y,base.z*blink)
            eye.keyframe_insert(data_path='scale',frame=frame)
        head=rig.pose.bones['Head']
        head.rotation_euler=(.035*math.sin(t*(3 if active else 1.8)+phase),0,.035*math.sin(t*2+phase))
        head.keyframe_insert(data_path='rotation_euler',frame=frame)
        arm=rig.pose.bones['Right_Upper_Arm' if prefix=='A' else 'Left_Upper_Arm']
        arm.rotation_euler=(.22*math.sin(t*4) if active else .025*math.sin(t*2),0,0)
        arm.keyframe_insert(data_path='rotation_euler',frame=frame)
scene.frame_start=1; scene.frame_end=TOTAL
scene.render.fps=FPS; scene.render.fps_base=1
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=640; scene.render.resolution_y=360
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(FRAMES/'frame_')
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/'character_conversation.blend'))
if PREVIEW:
    scene.frame_set(min(TOTAL,30)); scene.render.filepath=str(OUT/'conversation_preview.png')
    bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
    subprocess.run([ffmpeg,'-y','-framerate',str(FPS),'-start_number','1','-i',str(FRAMES/'frame_%04d.png'),'-i',str(combined),'-map','0:v:0','-map','1:a:0','-frames:v',str(TOTAL),'-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(OUT/'conversation_test.mp4')],check=True)
print('TOONFORGE CONVERSATION SUCCESS', TOTAL, 'frames')
