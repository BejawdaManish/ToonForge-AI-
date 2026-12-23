import bpy
import sys
import math
import json
import hashlib

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers
from adaptive_gesture_engine import measure_proportions
from arm_joint_validation_engine import surface_distance

SOURCE = ROOT / "outputs/arm_fitting/upgraded"
OUTPUT = ROOT / "outputs/arm_fitting/dynamic"

OUTPUT.mkdir(parents=True, exist_ok=True)

CHARACTERS = (
    "athlete_01",
    "teacher_01",
    "student_01",
)

SIDES = ("Left", "Right")

TOLERANCE = 0.01
MATRIX_TOLERANCE = 0.0001


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matrix_error(a, b):

    return max(
        abs(a[i][j] - b[i][j])
        for i in range(4)
        for j in range(4)
    )


def main():

    report = {}

    total_poses = 0
    total_checks = 0
    failed_checks = 0
    max_gap = 0.0

    for character in CHARACTERS:

        source = SOURCE / f"{character}.blend"

        original_hash = checksum(source)

        bpy.ops.wm.open_mainfile(
            filepath=str(source)
        )

        bpy.context.view_layer.update()

        scene = bpy.context.scene

        print("=" * 60)
        print("CHARACTER:", character)

        rig = build_controllers(scene)

        proportions = measure_proportions(rig)

        controls = rig["controls"]

        rest = {
            obj.name: obj.matrix_basis.copy()
            for obj in controls
        }

        geometry_rest = {
            obj.name: obj.matrix_world.copy()
            for obj in rig["objects"]
        }

        report[character] = {
            "proportions": proportions,
            "poses": []
        }

        def reset():

            for obj in controls:
                obj.matrix_basis = rest[obj.name]

            bpy.context.view_layer.update()

        for side in SIDES:

            upper = scene.objects[f"{side}_Upper_Arm"]
            forearm = scene.objects[f"{side}_Forearm"]
            hand = scene.objects[f"{side}_Hand"]

            body = scene.objects["Body"]

            other_side = (
                "Right" if side == "Left" else "Left"
            )

            moving_names = {
                upper.name,
                forearm.name,
                hand.name
            }

            protected = [
                obj for obj in rig["objects"]
                if obj.name not in moving_names
            ]

            tests = (
                ("Shoulder", rig["arms"][side],
                 (15, 30, 45, 60)),

                ("Elbow", rig["elbows"][side],
                 (30, 60, 90, 120)),

                ("Wrist", rig["hands"][side],
                 (15, 30, 45)),
            )

            for joint, controller, angles in tests:

                for degrees in angles:

                    for direction in (-1, 1):

                        reset()

                        controller.rotation_euler.x += (
                            math.radians(
                                degrees * direction
                            )
                        )

                        bpy.context.view_layer.update()

                        total_poses += 1

                        pose = {
                            "side": side,
                            "joint": joint,
                            "degrees": degrees * direction,
                            "checks": []
                        }

                        pairs = (
                            ("Shoulder", body, upper),
                            ("Elbow", upper, forearm),
                            ("Wrist", forearm, hand)
                        )

                        for name, first, second in pairs:

                            gap, intersections = (
                                surface_distance(
                                    first, second
                                )
                            )

                            max_gap = max(max_gap, gap)

                            status = (
                                "PASSED"
                                if gap <= TOLERANCE
                                else "REVIEW"
                            )

                            total_checks += 1

                            if status == "REVIEW":
                                failed_checks += 1

                            pose["checks"].append({
                                "connection": name,
                                "gap": round(gap, 6),
                                "intersections": intersections,
                                "status": status
                            })

                        protection_error = max(
                            (
                                matrix_error(
                                    geometry_rest[obj.name],
                                    obj.matrix_world
                                )
                                for obj in protected
                            ),
                            default=0.0
                        )

                        if protection_error > MATRIX_TOLERANCE:
                            raise RuntimeError(
                                "Protected geometry moved"
                            )

                        pose["protected_error"] = (
                            protection_error
                        )

                        report[character]["poses"].append(
                            pose
                        )

                        print(
                            side,
                            joint,
                            degrees * direction,
                            "| MAX GAP:",
                            max(
                                c["gap"]
                                for c in pose["checks"]
                            )
                        )

        reset()

        restoration_error = max(
            matrix_error(
                geometry_rest[obj.name],
                obj.matrix_world
            )
            for obj in rig["objects"]
        )

        if restoration_error > MATRIX_TOLERANCE:
            raise RuntimeError(
                "Rest pose restoration failed"
            )

        report[character]["restoration_error"] = (
            restoration_error
        )

        if checksum(source) != original_hash:
            raise RuntimeError("Source asset changed")

        print("RESTORATION ERROR:", restoration_error)
        print("SOURCE ASSET: UNCHANGED")

    destination = OUTPUT / "dynamic_arm_report.json"

    destination.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("=" * 60)
    print("TOONFORGE DYNAMIC ARM VALIDATION SUMMARY")
    print("=" * 60)
    print("CHARACTERS:", len(CHARACTERS))
    print("TOTAL POSES:", total_poses)
    print("JOINT CHECKS:", total_checks)
    print("PASSED:", total_checks - failed_checks)
    print("REVIEW REQUIRED:", failed_checks)
    print("MAX GAP:", round(max_gap, 6))
    print("REPORT:", destination)

    if failed_checks:
        print("DYNAMIC ARM CORRECTION REQUIRED")
    else:
        print("TOONFORGE DYNAMIC ARM CONTACT SUCCESS")


if __name__ == "__main__":
    main()
