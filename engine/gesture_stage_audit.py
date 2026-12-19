import bpy
import math
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def audit_gestures(scene, actors, stage):

    original_frame = scene.frame_current
    report = {}

    for actor in actors:

        actor_id = actor["actor_id"]
        rig = actor["rig"]

        for side in ("Left", "Right"):

            shoulder = rig["arms"][side]
            elbow = rig["elbows"][side]
            wrist = rig["hands"][side]

            samples = []

            for frame in range(
                scene.frame_start,
                scene.frame_end + 1
            ):
                scene.frame_set(frame)
                bpy.context.view_layer.update()

                inverse = rig["torso"].matrix_world.inverted()

                position = inverse @ wrist.matrix_world.translation

                samples.append({
                    "shoulder": math.degrees(shoulder.rotation_euler.x),
                    "elbow": math.degrees(elbow.rotation_euler.x),
                    "hand_y": position.y,
                    "hand_z": position.z
                })

            report[f"{actor_id}_{side}"] = {
                key: {
                    "min": round(min(s[key] for s in samples), 4),
                    "max": round(max(s[key] for s in samples), 4)
                }
                for key in samples[0]
            }

    scene.frame_set(original_frame)
    bpy.context.view_layer.update()

    destination = ROOT / "outputs/production/gesture_audit"
    destination.mkdir(parents=True, exist_ok=True)

    (destination / f"{stage}.json").write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("GESTURE AUDIT:", stage)

    for name, values in report.items():
        print(name, values)

    return report
