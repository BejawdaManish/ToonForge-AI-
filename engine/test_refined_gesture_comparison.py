import bpy
import sys
import json

from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import (
    build_controllers
)

from personality_engine import load_profile

from adaptive_context_gesture_engine import (
    AdaptiveContextGestureEngine
)

from procedural_hand_gesture_engine import (
    ProceduralHandGestureEngine
)

from refined_hand_gesture_engine import (
    RefinedHandGestureEngine
)

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

TEMPLATES = (
    ROOT / "assets/characters/templates"
)

DIALOGUES = [
    ("Hello everyone!", "greeting"),
    ("See you tomorrow.", "farewell"),
    ("What are you doing?", "question"),
    ("Let me explain.", "explanation"),
    ("Look over there.", "direction"),
    ("I agree.", "agreement"),
    ("I disagree.", "disagreement"),
    ("I'm not sure.", "uncertainty"),
    ("This is amazing!", "excitement"),
    ("I can't believe it!", "surprise"),
    ("This is very important.", "emphasis"),
    ("I'm sorry.", "apology"),
    ("Thank you.", "gratitude"),
    ("I went to college.", "neutral"),
    ("", "listening")
]

results = []

pose_samples = 0
rotation_checks = 0
improved_elevation = 0
improved_extension = 0


def center(obj):

    return sum(
        (
            obj.matrix_world @ Vector(corner)
            for corner in obj.bound_box
        ),
        Vector((0, 0, 0))
    ) / 8


templates = sorted(
    TEMPLATES.glob("*.blend")
)

assert len(templates) == 11

for template in templates:

    print("\nCHARACTER:", template.stem)

    bpy.ops.wm.open_mainfile(
        filepath=str(template)
    )

    scene = bpy.context.scene

    rig = build_controllers(scene)

    profile = load_profile(
        template.stem
    )

    engine = AdaptiveContextGestureEngine(
        rig,
        profile
    )

    engine.reset()

    hand = next(
        obj for obj in rig["objects"]
        if obj.name == "Right_Hand"
    )

    rest_center = center(hand)

    for dialogue, context in DIALOGUES:

        role = (
            "listener"
            if context == "listening"
            else "speaker"
        )

        measurements = {}

        for version, library in (
            ("V1", ProceduralHandGestureEngine),
            ("V2", RefinedHandGestureEngine)
        ):

            engine.library = library

            engine.reset()

            elevations = []
            extensions = []
            forward_movements = []

            for sample in range(61):

                t = 1.5 * sample / 60

                result = engine.apply(
                    dialogue,
                    t,
                    role=role,
                    preferred_side="right",
                    duration=1.5
                )

                assert result["context"] == context

                position = center(hand)

                delta = position - rest_center

                elevations.append(delta.z)
                extensions.append(delta.x)
                forward_movements.append(-delta.y)

                pose_samples += 1

                for key, controller in (
                    engine.controller_map.items()
                ):

                    joint = key.split("_", 1)[1]

                    limit = library.LIMITS[joint]

                    for value in (
                        controller.rotation_euler
                    ):

                        assert abs(value) <= (
                            limit + 1e-5
                        )

                        rotation_checks += 1

            measurements[version] = {
                "peak_elevation":
                    max(elevations),

                "peak_outward_extension":
                    max(extensions),

                "peak_forward_movement":
                    max(forward_movements)
            }

        old = measurements["V1"]
        new = measurements["V2"]

        elevation_gain = (
            new["peak_elevation"]
            - old["peak_elevation"]
        )

        extension_gain = (
            new["peak_outward_extension"]
            - old["peak_outward_extension"]
        )

        if elevation_gain > 0.0001:

            improved_elevation += 1

        if extension_gain > 0.0001:

            improved_extension += 1

        results.append({
            "character": template.stem,
            "context": context,
            "V1": old,
            "V2": new,
            "elevation_gain": elevation_gain,
            "extension_gain": extension_gain
        })

        print(
            f"{context:14s} | "
            f"HEIGHT V1={old['peak_elevation']:.4f} "
            f"V2={new['peak_elevation']:.4f} | "
            f"GAIN={elevation_gain:+.4f} | "
            f"OUTWARD GAIN={extension_gain:+.4f}"
        )

    engine.reset()


summary = {
    "characters": len(templates),

    "contexts": len(DIALOGUES),

    "gesture_comparisons": len(results),

    "pose_samples": pose_samples,

    "rotation_checks": rotation_checks,

    "improved_elevation_cases":
        improved_elevation,

    "improved_extension_cases":
        improved_extension,

    "failed": 0
}

path = (
    OUTPUT
    / "refined_gesture_comparison_report.json"
)

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("REFINED GESTURE COMPARISON SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE REFINED GESTURE COMPARISON SUCCESS")
