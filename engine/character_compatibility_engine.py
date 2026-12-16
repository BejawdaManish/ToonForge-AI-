
import bpy
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

ASSET_DIR = (
    ROOT / "assets" / "characters" / "templates"
)

OUTPUT = (
    ROOT / "outputs" / "character_compatibility"
)


REQUIRED_GROUPS = {

    "head": [
        "Head"
    ],

    "eyes": [
        "Left_Eye",
        "Right_Eye",
        "Left_Pupil",
        "Right_Pupil"
    ],

    "mouth": [
        "Mouth"
    ],

    "left_arm": [
        "Left_Upper_Arm",
        "Left_Forearm",
        "Left_Hand"
    ],

    "right_arm": [
        "Right_Upper_Arm",
        "Right_Forearm",
        "Right_Hand"
    ]

}


def vector_data(vector):

    return [
        round(float(value), 4)
        for value in vector
    ]


def inspect_character(path):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    objects = bpy.context.scene.objects

    object_names = set(
        obj.name for obj in objects
    )

    groups = {}

    missing = []

    for group, required in REQUIRED_GROUPS.items():

        absent = [
            name for name in required
            if name not in object_names
        ]

        groups[group] = {
            "available": not absent,
            "missing": absent
        }

        missing.extend(absent)

    geometry = {}

    for required in REQUIRED_GROUPS.values():

        for name in required:

            obj = objects.get(name)

            if obj is None:
                continue

            geometry[name] = {

                "type": obj.type,

                "location": vector_data(
                    obj.matrix_world.translation
                ),

                "dimensions": vector_data(
                    obj.dimensions
                ),

                "parent": (
                    obj.parent.name
                    if obj.parent
                    else None
                )

            }

    armatures = [
        obj.name for obj in objects
        if obj.type == "ARMATURE"
    ]

    shape_keys = {}

    for obj in objects:

        if obj.type != "MESH":
            continue

        keys = obj.data.shape_keys

        if keys:

            shape_keys[obj.name] = [
                key.name
                for key in keys.key_blocks
            ]

    result = {

        "character_id": path.stem,

        "total_objects": len(objects),

        "geometry_compatible": not missing,

        "missing_objects": missing,

        "groups": groups,

        "geometry": geometry,

        "armatures": armatures,

        "shape_keys": shape_keys,

        "object_names": sorted(object_names)

    }

    return result


def main():

    print("=" * 60)
    print("TOONFORGE CHARACTER COMPATIBILITY AUDIT")
    print("=" * 60)

    paths = sorted(
        ASSET_DIR.glob("*.blend")
    )

    if not paths:

        raise RuntimeError(
            "No character assets found"
        )

    results = []

    for path in paths:

        print("\nINSPECTING:", path.stem)

        try:

            result = inspect_character(path)

            results.append(result)

            print(
                "OBJECTS:",
                result["total_objects"]
            )

            print(
                "ARMATURES:",
                len(result["armatures"])
            )

            print(
                "SHAPE KEY OBJECTS:",
                len(result["shape_keys"])
            )

            print(
                "GEOMETRY COMPATIBLE:",
                result["geometry_compatible"]
            )

            if result["missing_objects"]:

                print(
                    "MISSING:",
                    result["missing_objects"]
                )

        except Exception as error:

            results.append({
                "character_id": path.stem,
                "geometry_compatible": False,
                "error": str(error)
            })

            print("ERROR:", error)

    compatible = sum(
        result["geometry_compatible"]
        for result in results
    )

    report = {

        "total_characters": len(results),

        "compatible": compatible,

        "incompatible": len(results) - compatible,

        "characters": results

    }

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = (
        OUTPUT / "compatibility_report.json"
    )

    destination.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print("TOTAL CHARACTERS:", len(results))

    print("GEOMETRY COMPATIBLE:", compatible)

    print(
        "INCOMPATIBLE:",
        len(results) - compatible
    )

    print("REPORT:", destination)

    print("TOONFORGE COMPATIBILITY AUDIT COMPLETE")

    print("=" * 60)


if __name__ == "__main__":

    main()
