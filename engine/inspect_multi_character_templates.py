import bpy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/characters/templates"

CHARACTERS = [
    "gamer_01",
    "doctor_01",
    "student_01"
]

for character in CHARACTERS:

    path = ASSETS / f"{character}.blend"

    if not path.exists():
        raise FileNotFoundError(path)

    bpy.ops.wm.open_mainfile(filepath=str(path))

    scene = bpy.context.scene

    print("\n" + "=" * 60)
    print("CHARACTER:", character)
    print("SCENE:", scene.name)

    print("\nCOLLECTIONS:")

    for collection in scene.collection.children:
        print(
            collection.name,
            "| Objects:",
            len(collection.all_objects)
        )

    print("\nSCENE METADATA:")

    for key in scene.keys():
        print(key, ":", str(scene[key]))

    print("\nOBJECTS:")

    for obj in scene.objects:

        print(
            obj.name,
            "| Type:", obj.type,
            "| Parent:",
            obj.parent.name if obj.parent else "None",
            "| Animation:",
            bool(obj.animation_data),
            "| Collections:",
            [c.name for c in obj.users_collection]
        )

    print("\nTOTAL OBJECTS:", len(scene.objects))

    geometry = [
        obj for obj in scene.objects
        if obj.type in {"MESH", "CURVE"}
        and obj.name != "Ground"
    ]

    print("CHARACTER GEOMETRY:", len(geometry))

    print("CAMERAS:", sum(
        obj.type == "CAMERA"
        for obj in scene.objects
    ))

    print("LIGHTS:", sum(
        obj.type == "LIGHT"
        for obj in scene.objects
    ))

print("\nTOONFORGE TEMPLATE INSPECTION SUCCESS")
