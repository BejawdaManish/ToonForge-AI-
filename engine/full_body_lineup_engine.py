import bpy
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs" / "full_body" / "characters"
OUTPUT = ROOT / "outputs" / "full_body"

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

files = sorted(SOURCE.glob("*.blend"))

if len(files) != 11:
    raise RuntimeError("Expected 11 assembled characters")

for index, path in enumerate(files):

    with bpy.data.libraries.load(
        str(path), link=False
    ) as (source, target):

        target.collections = [
            name for name in source.collections
            if name == "Actor_A"
        ]

    collections = [
        c for c in target.collections
        if c is not None
    ]

    if len(collections) != 1:
        raise RuntimeError(
            f"Missing actor collection: {path.stem}"
        )

    collection = collections[0]
    collection.name = path.stem

    scene.collection.children.link(collection)

    roots = [
        obj for obj in collection.objects
        if obj.parent is None
    ]

    column = index % 6
    row = index // 6

    offset = Vector((
        (column - 2.5) * 3.0,
        0,
        -row * 5.0
    ))

    for obj in roots:
        obj.location += offset

    for obj in collection.objects:

        if obj.type == "EMPTY":
            obj.hide_set(True)

    print("LINEUP READY:", path.stem)

bpy.context.view_layer.update()

for screen in bpy.data.screens:

    for area in screen.areas:

        if area.type == "VIEW_3D":

            space = area.spaces.active

            space.overlay.show_overlays = False
            space.shading.type = "SOLID"
            space.shading.color_type = "MATERIAL"

            region = space.region_3d
            region.view_distance = 25
            region.view_location = (0, 0, -0.5)
            region.view_rotation = (
                0.70710678, 0.70710678, 0, 0
            )
            region.view_perspective = "ORTHO"

destination = OUTPUT / "full_body_lineup.blend"

bpy.ops.wm.save_as_mainfile(
    filepath=str(destination)
)

print("CHARACTERS:", len(files))
print("LINEUP:", destination)
print("FULL BODY LINEUP SUCCESS")
