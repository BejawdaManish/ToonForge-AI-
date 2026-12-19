import bpy
import math
import argparse
import sys
import shutil
import subprocess
from pathlib import Path
from mathutils import Vector
sys.path.insert(
    0, str(Path(__file__).resolve().parent)
)

from indic_parler_camera_engine import setup_production_camera

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/production/indic_parler_environments'
ASSETS = ROOT / 'outputs/production/indic_parler_scenes'
OUT.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)
p = argparse.ArgumentParser()
p.add_argument('--scene', choices=['living_room', 'classroom', 'street', 'park', 'office', 'restaurant', 'bedroom', 'gaming_room'], default='living_room')
p.add_argument('--preview', action='store_true')
p.add_argument('--vertical', action='store_true')
p.add_argument('--cinematic', action='store_true')
args = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/production/indic_parler_story_conversation.blend'))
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

if args.scene == 'living_room':
    box('Floor',(0,1,-.13),(15,15,.24),floor,0)
    for i in range(-7,8):
        box('Floor seam',(i*.85,1,-.008),(.018,15,.008),wood,0)
    box('Back wall',(0,4.5,6),(30,.22,12),wall)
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

else:
    blue=mat('Blue',(.12,.35,.75)); yellow=mat('Yellow',(.95,.72,.12))
    gray=mat('Gray',(.28,.31,.36)); grass=mat('Grass',(.24,.55,.16))
    purple=mat('Purple',(.38,.12,.65)); pink=mat('Pink',(.9,.3,.5))
    outdoor=args.scene in ('street','park')
    box('Floor',(0,1,-.13),(100,100,.24),grass if args.scene=='park' else gray if outdoor else floor,0)
    if not outdoor:
        box('Back wall',(0,4.5,6),(30,.22,12),wall)
        box('Baseboard',(0,4.32,.13),(15,.12,.26),cream)
    def table(x,y,w=2,d=1,h=1.1):
        box('Table top',(x,y,h),(w,d,.15),wood)
        for dx in (-w*.4,w*.4):
            for dy in (-d*.35,d*.35): box('Leg',(x+dx,y+dy,h/2),(.13,.13,h),wood)
    def chair(x,y):
        box('Seat',(x,y,.65),(.7,.7,.15),blue)
        box('Back',(x,y+.32,1.05),(.7,.13,.8),blue)
        for dx in (-.25,.25):
            for dy in (-.25,.25): box('Chair leg',(x+dx,y+dy,.3),(.09,.09,.6),wood)
    def tree(x,y):
        box('Trunk',(x,y,1.3),(.35,.35,2.6),wood)
        for dx,dz in ((0,0),(-.6,.3),(.6,.3),(0,.8)):
            ball('Canopy',(x+dx,y,2.8+dz),(.85,.8,.85),green)
    def monitor(x,y,z):
        box('Monitor',(x,y,z),(1.3,.18,.85),black)
        box('Display',(x,y-.11,z),(1.16,.04,.71),screen)
        box('Stand',(x,y,z-.55),(.3,.3,.35),gray)
    if args.scene=='classroom':
        box('Board frame',(0,4.3,3.4),(6,.18,2.5),wood)
        box('Blackboard',(0,4.17,3.4),(5.7,.08,2.2),mat('Board',(.045,.19,.13)))
        for x in (-3.5,0,3.5):
            table(x,2.6,1.7,.9); chair(x,3.45)
            box('Book',(x,2.6,1.23),(.45,.3,.09),yellow)
    elif args.scene=='street':
        box('Road',(0,0,-.005),(20,3,.04),black,0)
        box('Sidewalk',(0,2.1,.06),(20,1.2,.15),cream)
        for i,x in enumerate((-6,-3,0,3,6)):
            h=4+(i%3)*.8
            box('Building',(x,5,h/2),(2.7,2,h),[blue,cream,rug][i%3])
            for z in (1.8,3.1):
                for dx in (-.65,.65): box('Window',(x+dx,3.96,z),(.65,.06,.8),glass)
            box('Door',(x,3.95,.65),(.65,.07,1.3),wood)
        for x in (-4,4):
            box('Lamp post',(x,2.2,1.8),(.12,.12,3.6),gray)
            ball('Lamp',(x,2.2,3.65),(.24,.24,.24),yellow)
    elif args.scene=='park':
        box('Path',(0,0,.015),(20,2.8,.05),cream,0)
        for x,y in ((-4,2.8),(4,2.8),(-1,5),(2,6),(-6,5),(6,5)): tree(x,y)
        for x in (-2.7,2.7):
            box('Bench seat',(x,2.4,.65),(1.8,.65,.15),wood)
            box('Bench back',(x,2.72,1.05),(1.8,.13,.65),wood)
            for dx in (-.65,.65): box('Bench leg',(x+dx,2.4,.3),(.16,.5,.6),gray)
    elif args.scene in ('office','gaming_room'):
        gaming=args.scene=='gaming_room'
        for x in (-2.5,2.5):
            table(x,2.8,2.3,1.2); chair(x,3.7); monitor(x,2.95,1.85)
            box('Keyboard',(x,2.35,1.22),(.75,.28,.07),black)
            box('PC',(x+.85,2.9,.65),(.4,.65,1.2),black)
            if gaming:
                box('RGB strip',(x+.85,2.55,.65),(.06,.04,1),pink)
                box('Wall accent',(x,4.31,3.6),(2.1,.08,.12),purple)
        if not gaming:
            box('Cabinet',(0,4,1.2),(1.4,.7,2.4),gray)
            for z in (.5,1.2,1.9): box('Handle',(0,3.61,z),(.45,.08,.08),black)
    elif args.scene=='restaurant':
        box('Counter',(0,3.8,.75),(6,.8,1.5),wood)
        box('Counter top',(0,3.8,1.55),(6.2,1,.15),cream)
        for x in (-3.2,3.2):
            table(x,1.8,1.5,1.3); chair(x,2.8)
            ball('Plate',(x,1.8,1.2),(.35,.35,.045),cream)
            ball('Food',(x,1.8,1.28),(.18,.18,.09),yellow)
        box('Menu board',(0,4.32,3.4),(4,.12,1.5),black)
        for i in range(4): box('Menu line',(-.6,4.23,3.85-i*.28),(2.1,.04,.06),cream)
    elif args.scene=='bedroom':
        box('Bed frame',(-2.1,2.9,.4),(3,2.5,.65),wood)
        box('Mattress',(-2.1,2.9,.85),(2.9,2.4,.4),cream)
        box('Blanket',(-2.1,2.4,1.08),(2.85,1.35,.14),blue)
        for x in (-2.8,-1.4): box('Pillow',(x,3.65,1.15),(1,.6,.25),cream,.1)
        box('Headboard',(-2.1,4,1.2),(3,.2,1.6),wood)
        box('Wardrobe',(3.5,3.8,1.65),(2.3,1,3.3),wood)
        for x in (3.35,3.65): box('Handle',(x,3.25,1.65),(.07,.1,.35),black)
        table(.2,3.4,.8,.8,.75)
        ball('Lamp shade',(.2,3.4,1.15),(.3,.3,.35),yellow)

def light(name, loc, energy, size, target):
    bpy.ops.object.light_add(type='AREA',location=loc)
    o=bpy.context.object; o.name='Room_'+name; o.data.energy=energy; o.data.shape='DISK'; o.data.size=size
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(-4,-5,7),1100,6,(0,0,2))
light('Fill',(4,-3,5),750,5,(0,0,2))
light('Rim',(0,3,6),650,4,(0,0,2))
if scene.camera is None:
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object

cam=scene.camera
cam.animation_data_clear(); cam.location=(0,-13,3.6)
cam.rotation_euler=(Vector((0,1,2.25))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'; cam.data.ortho_scale=10.0 if not args.vertical else 9.5
scene.render.resolution_x=720 if args.vertical else 1280
scene.render.resolution_y=1280 if args.vertical else 720
scene.render.resolution_percentage=100
if args.cinematic:
    setup_production_camera(scene)
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.image_settings.file_format='PNG'
frames=OUT/(args.scene + ('_vertical_frames' if args.vertical else '_frames'))
frames.mkdir(exist_ok=True)
scene.render.filepath=str(frames/'frame_')
scene.frame_set(1)
suffix='_vertical' if args.vertical else ''
bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/f'{args.scene}{suffix}.blend'))
if args.preview:
    scene.frame_set(scene.frame_start)
    scene.render.filepath=str(OUT/f'{args.scene}{suffix}_preview.png')
    bpy.ops.render.render(write_still=True)
else:
    ffmpeg=shutil.which('ffmpeg')
    audio=ROOT/'outputs/universal_audio/story_hi_parler/conversation.wav'
    if not ffmpeg or not audio.exists(): raise RuntimeError('FFmpeg or conversation.wav missing')
    bpy.ops.render.render(animation=True)
    fps=scene.render.fps/scene.render.fps_base
    subprocess.run([ffmpeg,'-y','-framerate',str(fps),'-start_number',str(scene.frame_start),'-i',str(frames/'frame_%04d.png'),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-frames:v',str(scene.frame_end-scene.frame_start+1),'-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-af','volume=0.8','-b:a','128k','-movflags','+faststart',str(OUT/f'{args.scene}{suffix}.mp4')],check=True)
print('TOONFORGE PRODUCTION ENVIRONMENT SUCCESS')
