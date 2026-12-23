import bpy
import math
import sys
import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT / "engine") not in sys.path:
    sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

SIDES = ("Left", "Right")


# ===================================
# UNIVERSAL CONTROLLER INTEGRATION
# ===================================

def resolve_controllers(scene, prefix=''):

    rig = {
        "root": scene.objects.get(prefix + "Root_Controller"),
        "head": scene.objects.get(prefix + "Head_Motion_Controller"),
        "arms": {},
        "elbows": {},
        "hands": {}
    }

    for side in SIDES:

        rig["arms"][side] = scene.objects.get(prefix + f"Gesture_{side}_Shoulder")

        rig["elbows"][side] = scene.objects.get(prefix + f"Gesture_{side}_Elbow")

        rig["hands"][side] = scene.objects.get(prefix + f"Gesture_{side}_Wrist")

    controls = [
        rig["root"],
        rig["head"],
        *rig["arms"].values(),
        *rig["elbows"].values(),
        *rig["hands"].values()
    ]

    if all(obj is None for obj in controls):
        if prefix:
            raise RuntimeError(
                f"Missing prefixed controllers: {prefix}"
            )

        rig = build_controllers(scene)

    elif any(obj is None for obj in controls):
        raise RuntimeError(
            "Incomplete universal controller hierarchy"
        )

    rig["controls"] = [
        *rig["arms"].values(),
        *rig["elbows"].values(),
        *rig["hands"].values()
    ]

    for side in SIDES:

        shoulder = rig["arms"][side]
        elbow = rig["elbows"][side]
        wrist = rig["hands"][side]

        if shoulder.parent != rig["root"]:
            raise RuntimeError(
                f"Invalid shoulder parent: {side}"
            )

        if elbow.parent != shoulder:
            raise RuntimeError(
                f"Invalid elbow parent: {side}"
            )

        if wrist.parent != elbow:
            raise RuntimeError(
                f"Invalid wrist parent: {side}"
            )

    return rig


# ===================================
# BODY PROPORTION EXTRACTION
# ===================================

def measure_proportions(rig):

    bpy.context.view_layer.update()

    root_inverse = (
        rig["root"].matrix_world.inverted()
    )

    def position(obj):
        return (
            root_inverse @ obj.matrix_world.translation
        )

    left = position(rig["arms"]["Left"])
    right = position(rig["arms"]["Right"])

    proportions = {
        "shoulder_width": (right - left).length,
        "sides": {}
    }

    for side in SIDES:

        shoulder = position(rig["arms"][side])
        elbow = position(rig["elbows"][side])
        wrist = position(rig["hands"][side])

        upper_arm = (elbow - shoulder).length
        forearm = (wrist - elbow).length

        proportions["sides"][side] = {
            "upper_arm": upper_arm,
            "forearm": forearm,
            "total_arm": upper_arm + forearm
        }

    values = [proportions["shoulder_width"]]

    for side in SIDES:
        values.extend(
            proportions["sides"][side].values()
        )

    if not all(
        math.isfinite(v) and v > 0.0001
        for v in values
    ):
        raise RuntimeError("Invalid body proportions")

    return proportions


# ===================================
# CHARACTER COMPATIBILITY TEST
# ===================================

def test_character(path):

    bpy.ops.wm.open_mainfile(filepath=str(path))

    scene = bpy.context.scene
    scene.frame_set(scene.frame_start)

    original = {
        obj.name: obj.matrix_world.copy()
        for obj in scene.objects
        if obj.type in {"MESH", "CURVE"}
    }

    rig = resolve_controllers(scene)

    proportions = measure_proportions(rig)

    bpy.context.view_layer.update()

    maximum_error = 0.0

    for name, before in original.items():

        after = scene.objects[name].matrix_world

        error = max(
            abs(before[r][c] - after[r][c])
            for r in range(4)
            for c in range(4)
        )

        maximum_error = max(
            maximum_error, error
        )

    if maximum_error > 0.0001:
        raise RuntimeError("Rest pose changed")

    print("CHARACTER:", path.stem)
    print("GESTURE CONTROLLERS:", len(rig["controls"]))

    print(
        "SHOULDER WIDTH:",
        round(proportions["shoulder_width"], 4)
    )

    for side in SIDES:

        data = proportions["sides"][side]

        print(
            side.upper(),
            "UPPER ARM:", round(data["upper_arm"], 4),
            "FOREARM:", round(data["forearm"], 4),
            "TOTAL:", round(data["total_arm"], 4)
        )

    print("REST POSE ERROR:", maximum_error)
    print("COMPATIBILITY: PASSED")

    return {
        "character": path.stem,
        "proportions": proportions,
        "rest_pose_error": maximum_error,
        "status": "passed"
    }


# ===================================
# VALIDATE ALL CHARACTER TEMPLATES
# ===================================

def main():

    templates = sorted(
        (ROOT / "assets/characters/templates")
        .glob("*.blend")
    )

    if not templates:
        raise RuntimeError("No templates found")

    results = []

    for path in templates:

        print("\n" + "=" * 60)

        try:
            results.append(test_character(path))

        except Exception as exc:

            print("COMPATIBILITY: FAILED")
            print("ERROR:", str(exc))

            results.append({
                "character": path.stem,
                "status": "failed",
                "error": str(exc)
            })

    passed = sum(
        r["status"] == "passed"
        for r in results
    )

    failed = len(results) - passed

    output = ROOT / "outputs/adaptive_gestures"
    output.mkdir(parents=True, exist_ok=True)

    report = output / "proportion_report.json"

    report.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("TOONFORGE BODY PROPORTION SUMMARY")
    print("=" * 60)
    print("TOTAL CHARACTERS:", len(results))
    print("PASSED:", passed)
    print("FAILED:", failed)
    print("REPORT:", report)

    if failed:
        raise RuntimeError(
            "Body proportion compatibility failed"
        )

    print("TOONFORGE BODY PROPORTION SUCCESS")


if __name__ == "__main__":
    main()
