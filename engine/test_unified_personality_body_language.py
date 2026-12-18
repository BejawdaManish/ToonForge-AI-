import bpy
import sys
import math
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import (
    build_controllers
)

from body_controller_engine import (
    build_body_controllers
)

from personality_engine import load_profile

from adaptive_context_gesture_engine import (
    AdaptiveContextGestureEngine
)

from unified_personality_body_language_engine import (
    UnifiedPersonalityBodyLanguageEngine
)

from torso_motion_engine import (
    TorsoMotionEngine
)

start = time.perf_counter()

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

templates = sorted(
    (ROOT / "assets/characters/templates").glob("*.blend")
)

assert len(templates) == 11

DIALOGUES = {
    "greeting": "Hello everyone!",
    "farewell": "See you tomorrow.",
    "question": "What are you doing?",
    "explanation": "Let me explain.",
    "direction": "Look over there.",
    "agreement": "I agree.",
    "disagreement": "I disagree.",
    "uncertainty": "I'm not sure.",
    "excitement": "This is amazing!",
    "surprise": "I can't believe it!",
    "emphasis": "This is very important.",
    "apology": "I'm sorry.",
    "gratitude": "Thank you.",
    "neutral": "I went to college."
}

roles = ("speaker", "listener")

strengths = (0.0, 0.5, 1.0)

torso_limits = tuple(
    math.radians(value)
    for value in TorsoMotionEngine.LIMITS
)

counts = {
    "integration_tests": 0,
    "pose_samples": 0,
    "context_checks": 0,
    "gesture_rotation_checks": 0,
    "gesture_limit_checks": 0,
    "torso_rotation_checks": 0,
    "torso_limit_checks": 0,
    "stationary_checks": 0,
    "head_preservation_checks": 0,
    "neutral_checks": 0,
    "endpoint_checks": 0,
    "repeatability_checks": 0,
    "restore_checks": 0
}

maximum_error = 0.0

results = []


def matrix_error(a, b):

    return max(
        abs(a[i][j] - b[i][j])
        for i in range(4)
        for j in range(4)
    )


for template in templates:

    print("\n" + "=" * 60)
    print("CHARACTER:", template.stem)
    print("=" * 60)

    bpy.ops.wm.open_mainfile(
        filepath=str(template)
    )

    scene = bpy.context.scene

    rig = build_controllers(scene)

    profile = load_profile(
        template.stem
    )

    # Prepare gestures before extending
    # the original controller hierarchy.

    gestures = AdaptiveContextGestureEngine(
        rig,
        profile
    )

    build_body_controllers(
        scene,
        rig
    )

    engine = UnifiedPersonalityBodyLanguageEngine(
        rig,
        profile,
        gestures
    )

    engine.reset()

    bpy.context.view_layer.update()

    rest = gestures.get_rest_pose()

    protected = [
        rig["root"],
        rig["pelvis"]
    ]

    for region in ("lower_body", "pelvis"):

        for name in rig["body_groups"][region]:

            protected.append(
                bpy.data.objects[name]
            )

    stationary = {
        obj.name: obj.matrix_world.copy()
        for obj in protected
    }

    original_geometry = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
    }

    head = rig["head"]

    head_rotation = tuple(
        head.rotation_euler
    )

    for context, dialogue in DIALOGUES.items():

        for role in roles:

            for strength in strengths:

                counts["integration_tests"] += 1

                initial = engine.evaluate(
                    dialogue,
                    0.0,
                    role=role,
                    strength=strength
                )

                end_time = (
                    initial["duration"]
                    + initial["reaction_delay"]
                )

                for sample in range(31):

                    t = end_time * sample / 30

                    if sample == 30:

                        t = end_time

                    result = engine.apply(
                        dialogue,
                        t,
                        role=role,
                        strength=strength
                    )

                    counts["pose_samples"] += 1

                    assert result["context"] == context

                    assert result["gesture_context"] == (
                        context
                        if role == "speaker"
                        else "listening"
                    )

                    counts["context_checks"] += 2

                    neutral = (
                        strength == 0.0
                        or t < result["reaction_delay"]
                    )

                    endpoint = sample in (0, 30)

                    for key, controller in (
                        gestures.controller_map.items()
                    ):

                        side, joint = key.split("_", 1)

                        limit = gestures.library.LIMITS[
                            joint
                        ]

                        actual = tuple(
                            controller.rotation_euler
                        )

                        expected = result[
                            "gesture_rotations"
                        ][controller.name]

                        for axis in range(3):

                            error = abs(
                                actual[axis]
                                - expected[axis]
                            )

                            maximum_error = max(
                                maximum_error,
                                error
                            )

                            assert error < 1e-5

                            counts[
                                "gesture_rotation_checks"
                            ] += 1

                            assert math.isfinite(
                                actual[axis]
                            )

                            assert abs(actual[axis]) <= (
                                limit + 1e-6
                            )

                            counts[
                                "gesture_limit_checks"
                            ] += 1

                            if neutral or endpoint:

                                assert abs(
                                    actual[axis]
                                    - rest[controller.name][axis]
                                ) < 1e-5

                                if neutral:

                                    counts[
                                        "neutral_checks"
                                    ] += 1

                                if endpoint:

                                    counts[
                                        "endpoint_checks"
                                    ] += 1

                    actual_torso = tuple(
                        rig["torso"].rotation_euler
                    )

                    for axis in range(3):

                        error = abs(
                            actual_torso[axis]
                            - result["torso_rotation"][axis]
                        )

                        maximum_error = max(
                            maximum_error,
                            error
                        )

                        assert error < 1e-5

                        counts[
                            "torso_rotation_checks"
                        ] += 1

                        assert math.isfinite(
                            actual_torso[axis]
                        )

                        assert abs(actual_torso[axis]) <= (
                            torso_limits[axis] + 1e-6
                        )

                        counts["torso_limit_checks"] += 1

                        if neutral or endpoint:

                            assert abs(
                                actual_torso[axis]
                            ) < 1e-5

                            if neutral:

                                counts["neutral_checks"] += 1

                            if endpoint:

                                counts["endpoint_checks"] += 1

                    for obj in protected:

                        assert matrix_error(
                            obj.matrix_world,
                            stationary[obj.name]
                        ) < 1e-5

                        counts["stationary_checks"] += 1

                    assert tuple(
                        head.rotation_euler
                    ) == head_rotation

                    counts[
                        "head_preservation_checks"
                    ] += 1

                    repeated = engine.evaluate(
                        dialogue,
                        t,
                        role=role,
                        strength=strength
                    )

                    assert repeated == result

                    counts["repeatability_checks"] += 1

        print("CONTEXT PASSED:", context)

    engine.reset()

    bpy.context.view_layer.update()

    for obj in rig["objects"]:

        assert matrix_error(
            obj.matrix_world,
            original_geometry[obj.name]
        ) < 1e-5

        counts["restore_checks"] += 1

    results.append({
        "character": template.stem,
        "personality": profile.type,
        "statistics": engine.statistics(),
        "status": "passed"
    })

    print("CHARACTER PASSED:", template.stem)


summary = {
    "characters": len(templates),
    "passed": len(results),
    "failed": 0,
    "supported_personalities": 7,
    "tested_contexts": len(DIALOGUES),
    "supported_roles": len(roles),
    **counts,
    "maximum_error": maximum_error,
    "total_counted_checks": sum(counts.values()),
    "execution_time": round(
        time.perf_counter() - start,
        3
    )
}

path = (
    OUTPUT
    / "unified_personality_body_language_report.json"
)

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("UNIFIED PERSONALITY BODY LANGUAGE SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE UNIFIED PERSONALITY BODY LANGUAGE SUCCESS")
