import bpy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from mouth_shape_engine import SHAPES

SOURCE = ROOT / "outputs/universal_audio/story_hi_parler"
OUTPUT = ROOT / "outputs/production"

bpy.ops.wm.open_mainfile(
    filepath=str(
        OUTPUT / "indic_parler_story_conversation.blend"
    )
)

scene = bpy.context.scene

cues = json.loads(
    (SOURCE / "mouth_cues.json").read_text(
        encoding="utf-8-sig"
    )
)["mouthCues"]

fps = scene.render.fps / scene.render.fps_base

report = {}

for speaker in ("A", "B"):

    controller = bpy.data.objects.get(
        f"{speaker}__Face_Mouth_Controller"
    )

    assert controller is not None

    actor_cues = [
        cue for cue in cues
        if cue["speaker"] == speaker
    ]

    results = []
    mismatches = 0
    silent_mismatches = 0
    active_frames = 0

    for frame in range(
        scene.frame_start,
        scene.frame_end + 1
    ):

        scene.frame_set(frame)

        t = (frame - scene.frame_start) / fps

        shape = "X"

        for cue in actor_cues:

            if cue["start"] <= t < cue["end"]:

                shape = cue["value"]
                break

        expected = SHAPES[shape]

        actual = (
            float(controller.scale.x),
            float(controller.scale.z)
        )

        error = max(
            abs(a - b)
            for a, b in zip(actual, expected)
        )

        if shape != "X":
            active_frames += 1

        if error > 0.0001:

            mismatches += 1

            if shape == "X":
                silent_mismatches += 1

        results.append({
            "frame": frame,
            "time": round(t, 6),
            "expected_shape": shape,
            "expected_scale": expected,
            "actual_scale": actual,
            "error": error
        })

    summary = {
        "frames": len(results),
        "active_frames": active_frames,
        "mismatches": mismatches,
        "silent_mismatches": silent_mismatches,
        "maximum_error": max(
            row["error"] for row in results
        ),
        "minimum_opening": min(
            row["actual_scale"][1]
            for row in results
        ),
        "maximum_opening": max(
            row["actual_scale"][1]
            for row in results
        )
    }

    report[speaker] = {
        "summary": summary,
        "frames": results
    }

    print("\nACTOR:", speaker)

    for key, value in summary.items():
        print(key.upper(), ":", value)

destination = OUTPUT / "v4_lipsync_diagnostics.json"

destination.write_text(
    json.dumps(report, indent=4),
    encoding="utf-8"
)

print("\nREPORT:", destination)
print("TOONFORGE LIP SYNC DIAGNOSTIC SUCCESS")