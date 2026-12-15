import bpy
import math
import argparse
import sys
import shutil
import subprocess
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/environments'
ASSETS = ROOT / 'assets/environments'
OUT.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)
p = argparse.ArgumentParser()
p.add_argument('--scene', choices=['living_room'], default='living_room')
p.add_argument('--preview', action='store_true')
p.add_argument('--vertical', action='store_true')
args = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/characters/character_conversation.blend'))
scene = bpy.context.scene
scene.frame_set(1)
for obj in list(scene.objects):
    if obj.name == 'Ground' or obj.type == 'LIGHT':
        bpy.data.objects.remove(obj, do_unlink=True)

def mat(name, rgb):
    m = bpy.data.materials.new('Room_'+name)
    m.diffuse_color = (*rgb,1)
    m.use_nodes = True
    s = m.node_tree.nodes.get('Principled BSDF')
    s.inputs['Base Color'].default_value = (*rgb,1)
    s.inputs['Roughness'].default_value = .75
    return m

wall=mat('Wall',(.48,.72,.70)); wood=mat('Wood',(.43,.23,.12))
floor=mat('Floor',(.65,.40,.23)); cream=mat('Cream',(.95,.86,.68))
sofa=mat('Sofa',(.19,.38,.54)); cushion=mat('Cushion',(.95,.55,.17))
black=mat('Black',(.025,.03,.04)); screen=mat('Screen',(.12,.22,.29))
glass=mat('Window',(.58,.83,.97)); green=mat('Leaves',(.13,.48,.19))
rug=mat('Rug',(.70,.30,.22)); pot=mat('Pot',(.65,.25,.12))

def box(name, loc, size, material, bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name='Room_'+name; o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    if bevel:
        b=o.modifiers.new('Rounded edges','BEVEL'); b.width=bevel; b.segments=3
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o

def ball(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=loc)
    o=bpy.context.object; o.name='Room_'+name; o.scale=scale; o.data.materials.append(material)
    for poly in o.data.polygons: poly.use_smooth=True
    return o

box('Floor',(0,1,-.13),(15,15,.24),floor,0)
for i in range(-7,8):
    box('Floor seam',(i*.85,1,-.008),(.018,15,.008),wood,0)
box('Back wall',(0,4.5,3.5),(15,.22,7),wall)
box('Left wall',(-7.4,1,3.5),(.22,7,7),wall)
box('Baseboard',(0,4.32,.13),(15,.12,.26),cream)
box('Rug',(0,0,.025),(5.7,3.0,.05),rug,.025)
# Furniture stays behind or beside the animated actors.
box('Sofa base',(0,2.65,.42),(4.5,1.25,.65),sofa,.16)
box('Sofa back',(0,3.18,1.15),(4.5,.36,1.35),sofa,.14)
for x in (-2.15,2.15): box('Sofa arm',(x,2.65,.85),(.42,1.35,.8),sofa,.14)
for x in (-1.25,0,1.25): box('Seat',(x,2.52,.82),(1.15,1.0,.26),sofa,.10)
for x in (-1.45,1.45):
    o=box('Pillow',(x,2.92,1.32),(.64,.25,.62),cushion,.12); o.rotation_euler.y=.18 if x<0 else -.18
box('Window frame',(-2.4,4.34,4.25),(3.5,.16,2.1),cream)
box('Window glass',(-2.4,4.23,4.25),(3.23,.06,1.84),glass)
box('Window mullion',(-2.4,4.17,4.25),(.09,.08,1.84),cream)
box('Window crossbar',(-2.4,4.17,4.25),(3.23,.08,.09),cream)
for x in (-4.05,-.75):
    for j in range(5): box('Curtain',(x+(j-2)*.13,4.04,4.22),(.18,.16,2.35),sofa,.07)
box('TV cabinet',(3.9,3.65,.48),(2.6,.9,.85),wood,.08)
box('TV',(3.9,3.72,1.55),(2.45,.25,1.35),black,.06)
box('TV screen',(3.9,3.57,1.55),(2.22,.04,1.13),screen,.02)
box('Coffee table top',(-3.6,1.25,.72),(1.5,.95,.18),wood,.09)
for x in (-4.15,-3.05):
    for y in (.95,1.55): box('Table leg',(x,y,.34),(.14,.14,.68),wood)
for x in (-5.1,5.4):
    box('Planter',(x,3.0,.35),(.65,.65,.7),pot,.1)
    for j in range(7):
        a=j*2.4
        ball('Leaf',(x+.34*math.cos(a),3+.34*math.sin(a),.9+j*.13),(.27,.23,.48),green)
box('Wall art',(2.4,4.32,4.2),(1.6,.12,1.3),wood)
box('Art canvas',(2.4,4.23,4.2),(1.4,.05,1.1),cream)
ball('Art sun',(2.65,4.17,4.43),(.25,.04,.25),cushion)

def light(name, loc, energy, size, target):
    bpy.ops.object.light_add(type='AREA',location=loc)
    o=bpy.context.object; o.name='Room_'+name; o.data.energy=energy; o.data.shape='DISK'; o.data.size=size
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(-4,-5,7),1100,6,(0,0,2))
light('Fill',(4,-3,5),750,5,(0,0,2))
light('Rim',(0,3,6),650,4,(0,0,2))
cam=scene.camera
cam.animation_data_clear(); cam.location=(0,-13,3.6)
cam.rotation_euler=(Vector((0,1,2.25))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'; cam.data.ortho_scale=10.0 if not args.vertical else 10.8
scene.render.resolution_x=360 if args.vertical else 960
scene.render.resolution_y=640 if args.vertical else 540
scene.render.resolution_percentage=100
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.image_settings.file_format='PNG'
frames=OUT/('living_room_vertical_frames' if args.vertical else 'living_room_frames')
frames.mkdir(exist_ok=True)
scene.render.filepath=str(frames/'frame_')
scene.frame_set(1)
suffix='_vertical' if args.vertical else ''
bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/f'living_room{suffix}.blend'))
if args.preview:
    scene.frame_set(min(scene.frame_end,30))
    scene.render.filepath=str(OUT/f'living_room{suffix}_preview.png')
    bpy.ops.render.render(write_still=True)
else:
    ffmpeg=shutil.which('ffmpeg')
    audio=ROOT/'outputs/conversation_audio/conversation.wav'
    if not ffmpeg or not audio.exists(): raise RuntimeError('FFmpeg or conversation.wav missing')
    bpy.ops.render.render(animation=True)
    fps=scene.render.fps/scene.render.fps_base
    subprocess.run([ffmpeg,'-y','-framerate',str(fps),'-start_number',str(scene.frame_start),'-i',str(frames/'frame_%04d.png'),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-frames:v',str(scene.frame_end-scene.frame_start+1),'-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-af','volume=0.8','-b:a','128k','-movflags','+faststart',str(OUT/f'living_room{suffix}.mp4')],check=True)
print('TOONFORGE ENVIRONMENT SUCCESS')
