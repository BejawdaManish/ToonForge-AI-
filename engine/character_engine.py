import bpy
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'outputs'
ASSETS = ROOT / 'assets' / 'characters'
OUTPUT.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = 0.8
    return mat

white = material('Skin', (0.95, 0.95, 0.9))
black = material('Outline', (0.015, 0.015, 0.02))
blue = material('Blue Shirt', (0.04, 0.32, 0.85))
red = material('Tongue', (0.9, 0.12, 0.2))
ground_mat = material('Ground', (0.45, 0.62, 0.72))

def sphere(name, location, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj

def limb(name, start, end, radius, mat):
    start, end = Vector(start), Vector(end)
    direction = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=direction.length, location=(start + end)/2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = direction.to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(mat)
    return obj

sphere('Head_Outline', (0, 0, 3.2), (0.88, 0.43, 0.88), black)
sphere('Head', (0, -0.09, 3.2), (0.83, 0.43, 0.83), white)
for side, x in [('Left', -0.27), ('Right', 0.27)]:
    sphere(f'{side}_Eye', (x, -0.50, 3.32), (0.16, 0.065, 0.23), black)
    sphere(f'{side}_Eye_White', (x, -0.55, 3.32), (0.125, 0.045, 0.19), white)
    sphere(f'{side}_Pupil', (x+0.02, -0.59, 3.31), (0.065, 0.035, 0.10), black)
sphere('Mouth', (0, -0.51, 2.94), (0.25, 0.06, 0.12), black)
sphere('Tongue', (0, -0.565, 2.89), (0.12, 0.025, 0.04), red)
sphere('Body_Outline', (0, 0, 1.95), (0.53, 0.31, 0.72), black)
sphere('Body', (0, -0.07, 1.95), (0.48, 0.31, 0.67), blue)
for side, s in [('Left', -1), ('Right', 1)]:
    limb(f'{side}_Upper_Arm', (s*0.4, 0, 2.3), (s*0.85, 0, 1.85), 0.065, black)
    limb(f'{side}_Forearm', (s*0.85, 0, 1.85), (s*0.7, 0, 1.45), 0.065, black)
    sphere(f'{side}_Hand', (s*0.7, 0, 1.4), (0.12, 0.12, 0.12), white)
    limb(f'{side}_Leg', (s*0.24, 0, 1.35), (s*0.24, 0, 0.25), 0.075, black)
    sphere(f'{side}_Shoe', (s*0.24, -0.12, 0.15), (0.16, 0.25, 0.12), black)

bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
ground = bpy.context.object
ground.name = 'Ground'
ground.data.materials.append(ground_mat)
bpy.ops.object.camera_add(location=(0, -10, 3.5))
camera = bpy.context.object
camera.name = 'Main_Camera'
camera.rotation_euler = (Vector((0, 0, 2))-camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 5.2
scene = bpy.context.scene
scene.camera = camera

def area_light(name, location, power, size):
    bpy.ops.object.light_add(type='AREA', location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = power
    light.data.shape = 'DISK'
    light.data.size = size
    light.rotation_euler = (Vector((0, 0, 2))-light.location).to_track_quat('-Z', 'Y').to_euler()

area_light('Key_Light', (-3, -4, 6), 700, 5)
area_light('Fill_Light', (3, -2, 4), 350, 4)
area_light('Back_Light', (0, 3, 5), 500, 3)
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.world.color = (0.3, 0.3, 0.3)
scene.view_settings.view_transform = 'Standard'
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(OUTPUT / 'character_preview.png')
bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS / 'character_01.blend'))
bpy.ops.render.render(write_still=True)
print('TOONFORGE CHARACTER GENERATED SUCCESSFULLY')
print('Preview:', OUTPUT / 'character_preview.png')
