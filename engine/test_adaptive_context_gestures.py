import bpy
import sys
import json
import math
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import (
    build_controllers
)

from personality_engine import (
    load_profile
)

from adaptive_context_gesture_engine import (
    AdaptiveContextGestureEngine
)

from asymmetric_gesture_engine import (
    AsymmetricGestureEngine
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

TOLERANCE = 1e-5

start = time.perf_counter()

passed = 0
failed = 0

context_tests = 0
pose_samples = 0
rotation_checks = 0
limit_checks = 0
neutral_checks = 0
endpoint_checks = 0
isolation_checks = 0
asymmetry_checks = 0
repeatability_checks = 0
scale_checks = 0
limited_channels = 0

maximum_error = 0.0

results = []


def matrix_error(a, b):

    return max(
        abs(a[i][j] - b[i][j])
        for i in range(4)
        for j in range(4)
    )


templates = sorted(
    TEMPLATES.glob("*.blend")
)

assert len(templates) == 11, (
    "Expected 11 templates",
    len(templates)
)

for template in templates:

    print("\n" + "=" * 60)
    print("CHARACTER:", template.stem)
    print("=" * 60)

    try:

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

        rest = engine.get_rest_pose()

        root_matrix = (
            rig["root"].matrix_world.copy()
        )

        head_matrix = (
            rig["head"].matrix_world.copy()
        )

        for key, scale in engine.scales.items():

            assert math.isfinite(scale)

            assert 0.75 <= scale <= 1.25

            scale_checks += 2

        for dialogue, context in DIALOGUES:

            role = (
                "listener"
                if context == "listening"
                else "speaker"
            )

            for side in ("left", "right"):

                for strength in (
                    0.0, 0.5, 1.0
                ):

                    initial = engine.evaluate(
                        dialogue,
                        0.0,
                        role=role,
                        strength=strength,
                        preferred_side=side
                    )

                    assert (
                        initial["context"]
                        == context
                    )

                    assert not (
                        initial["using_fallback"]
                    )

                    duration = initial[
                        "effective_duration"
                    ]

                    weights = (
                        AsymmetricGestureEngine
                        .get_weights(initial["style"])
                    )

                    for sample in range(31):

                        t = duration * sample / 30

                        result = engine.apply(
                            dialogue,
                            t,
                            role=role,
                            strength=strength,
                            preferred_side=side
                        )

                        pose_samples += 1

                        limited_channels += result[
                            "limited_channels"
                        ]

                        for key, controller in (
                            engine.controller_map.items()
                        ):

                            joint_side, joint = (
                                key.split("_", 1)
                            )

                            expected = result[
                                "rotations"
                            ][controller.name]

                            actual = tuple(
                                controller.rotation_euler
                            )

                            limit = (
                                engine.library
                                .LIMITS[joint]
                            )

                            for axis in range(3):

                                error = abs(
                                    actual[axis]
                                    - expected[axis]
                                )

                                maximum_error = max(
                                    maximum_error,
                                    error
                                )

                                assert (
                                    error <= TOLERANCE
                                )

                                rotation_checks += 1

                                assert (
                                    abs(actual[axis])
                                    <= limit + TOLERANCE
                                )

                                limit_checks += 1

                            base = rest[
                                controller.name
                            ]

                            if strength == 0:

                                assert max(
                                    abs(a - b)
                                    for a, b in zip(
                                        actual, base
                                    )
                                ) <= TOLERANCE

                                neutral_checks += 1

                            if sample in (0, 30):

                                assert max(
                                    abs(a - b)
                                    for a, b in zip(
                                        actual, base
                                    )
                                ) <= TOLERANCE

                                endpoint_checks += 1

                            if weights[joint_side] == 0:

                                assert max(
                                    abs(a - b)
                                    for a, b in zip(
                                        actual, base
                                    )
                                ) <= TOLERANCE

                                asymmetry_checks += 1

                        assert matrix_error(
                            root_matrix,
                            rig["root"].matrix_world
                        ) <= TOLERANCE

                        assert matrix_error(
                            head_matrix,
                            rig["head"].matrix_world
                        ) <= TOLERANCE

                        isolation_checks += 2

                        repeated = engine.evaluate(
                            dialogue,
                            t,
                            role=role,
                            strength=strength,
                            preferred_side=side
                        )

                        assert repeated == result

                        repeatability_checks += 1

                    context_tests += 1

            print("CONTEXT PASSED:", context)

        engine.reset()

        for controller in engine.controls:

            expected = rest[controller.name]

            assert max(
                abs(a - b)
                for a, b in zip(
                    controller.rotation_euler,
                    expected
                )
            ) <= TOLERANCE

        passed += 1

        results.append({
            **engine.statistics(),
            "status": "passed"
        })

        print("CHARACTER PASSED:", template.stem)

    except Exception as error:

        failed += 1

        results.append({
            "character": template.stem,
            "status": "failed",
            "error": repr(error)
        })

        print("CHARACTER FAILED:", repr(error))


summary = {
    "characters": len(templates),
    "passed": passed,
    "failed": failed,

    "context_tests": context_tests,
    "pose_samples": pose_samples,

    "rotation_checks": rotation_checks,
    "limit_checks": limit_checks,

    "neutral_checks": neutral_checks,
    "endpoint_checks": endpoint_checks,

    "isolation_checks": isolation_checks,
    "asymmetry_checks": asymmetry_checks,

    "repeatability_checks":
        repeatability_checks,

    "scale_checks": scale_checks,

    "limited_channels": limited_channels,

    "maximum_error": maximum_error,

    "total_counted_checks": (
        rotation_checks
        + limit_checks
        + neutral_checks
        + endpoint_checks
        + isolation_checks
        + asymmetry_checks
        + repeatability_checks
        + scale_checks
    ),

    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "adaptive_context_gesture_report.json"

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("ADAPTIVE CONTEXT GESTURE SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

if failed:

    raise RuntimeError(
        "Adaptive context gesture tests failed"
    )

print("TOONFORGE ADAPTIVE CONTEXT GESTURE SUCCESS")
