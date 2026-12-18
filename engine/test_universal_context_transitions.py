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

from personality_engine import load_profile

from adaptive_context_gesture_engine import (
    AdaptiveContextGestureEngine
)

from context_gesture_transition_engine import (
    ContextGestureTransitionEngine
)

from body_controller_engine import (
    build_body_controllers
)

from adaptive_weight_shift_engine import (
    AdaptiveWeightShiftEngine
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

TRANSITION_DURATION = 0.30

SAMPLES_PER_TRANSITION = 10

start = time.perf_counter()

counts = {
    "transition_tests": 0,
    "pose_samples": 0,
    "rotation_checks": 0,
    "limit_checks": 0,
    "composition_checks": 0,
    "endpoint_checks": 0,
    "context_checks": 0,
    "isolation_checks": 0,
    "posture_preservation_checks": 0,
    "repeatability_checks": 0,
    "restore_checks": 0
}

passed = 0
failed = 0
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

assert len(templates) == 11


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

        # Initialize the gesture engine before
        # extending the torso hierarchy.

        engine = AdaptiveContextGestureEngine(
            rig,
            profile
        )

        build_body_controllers(
            scene,
            rig
        )

        posture = AdaptiveWeightShiftEngine(
            rig,
            profile
        )

        engine.reset()
        posture.reset()

        rest = engine.get_rest_pose()

        root = rig["root"]
        pelvis = rig["pelvis"]
        torso = rig["torso"]
        head = rig["head"]

        protected = {
            obj.name: obj
            for obj in (root, pelvis)
        }

        geometry = {
            obj.name: obj
            for obj in rig["objects"]
        }

        for region in (
            "lower_body",
            "pelvis"
        ):

            for name in rig["body_groups"][region]:

                protected[name] = geometry[name]

        baseline = {
            name: obj.matrix_world.copy()
            for name, obj in protected.items()
        }

        for out_index, outgoing in enumerate(
            DIALOGUES
        ):

            outgoing_text, outgoing_context = (
                outgoing
            )

            outgoing_role = (
                "listener"
                if outgoing_context == "listening"
                else "speaker"
            )

            for in_index, incoming in enumerate(
                DIALOGUES
            ):

                incoming_text, incoming_context = (
                    incoming
                )

                incoming_role = (
                    "listener"
                    if incoming_context == "listening"
                    else "speaker"
                )

                outgoing_settings = {
                    "role": outgoing_role,
                    "preferred_side": "right",
                    "strength": 0.85,
                    "duration": 1.5
                }

                incoming_settings = {
                    "role": incoming_role,
                    "preferred_side": "left",
                    "strength": 1.0,
                    "duration": 1.5
                }

                for sample in range(
                    SAMPLES_PER_TRANSITION
                ):

                    progress = sample / (
                        SAMPLES_PER_TRANSITION - 1
                    )

                    elapsed = (
                        progress
                        * TRANSITION_DURATION
                    )

                    outgoing_time = (
                        0.40 + elapsed
                    )

                    incoming_time = (
                        0.25 + elapsed
                    )

                    global_time = (
                        out_index * 15
                        + in_index
                        + elapsed
                    )

                    # Apply torso and weight shifting
                    # before evaluating hand gestures.

                    posture.apply(
                        "talking",
                        global_time
                    )

                    torso_before = (
                        torso.matrix_world.copy()
                    )

                    head_before = (
                        head.matrix_world.copy()
                    )

                    result = (
                        ContextGestureTransitionEngine
                        .apply(
                            engine,
                            outgoing_text,
                            incoming_text,
                            outgoing_time,
                            incoming_time,
                            elapsed,
                            transition_duration=(
                                TRANSITION_DURATION
                            ),
                            outgoing_settings=(
                                outgoing_settings
                            ),
                            incoming_settings=(
                                incoming_settings
                            )
                        )
                    )

                    counts["pose_samples"] += 1

                    assert (
                        result["outgoing_context"]
                        == outgoing_context
                    )

                    assert (
                        result["incoming_context"]
                        == incoming_context
                    )

                    counts["context_checks"] += 2

                    outgoing_pose = engine.evaluate(
                        outgoing_text,
                        outgoing_time,
                        **outgoing_settings
                    )["rotations"]

                    incoming_pose = engine.evaluate(
                        incoming_text,
                        incoming_time,
                        **incoming_settings
                    )["rotations"]

                    weight = result["weight"]

                    for key, controller in (
                        engine.controller_map.items()
                    ):

                        joint = key.split("_", 1)[1]

                        limit = (
                            engine.library.LIMITS[joint]
                        )

                        name = controller.name

                        actual = tuple(
                            controller.rotation_euler
                        )

                        expected = result[
                            "rotations"
                        ][name]

                        for axis in range(3):

                            error = abs(
                                actual[axis]
                                - expected[axis]
                            )

                            maximum_error = max(
                                maximum_error,
                                error
                            )

                            assert math.isfinite(
                                actual[axis]
                            )

                            assert error <= TOLERANCE

                            counts[
                                "rotation_checks"
                            ] += 1

                            assert abs(
                                actual[axis]
                            ) <= limit + TOLERANCE

                            counts[
                                "limit_checks"
                            ] += 1

                            a = outgoing_pose[
                                name
                            ][axis]

                            b = incoming_pose[
                                name
                            ][axis]

                            composed = (
                                a * (1 - weight)
                                + b * weight
                            )

                            assert abs(
                                actual[axis]
                                - composed
                            ) <= TOLERANCE

                            counts[
                                "composition_checks"
                            ] += 1

                            if sample == 0:

                                assert abs(
                                    actual[axis] - a
                                ) <= TOLERANCE

                                counts[
                                    "endpoint_checks"
                                ] += 1

                            elif sample == (
                                SAMPLES_PER_TRANSITION - 1
                            ):

                                assert abs(
                                    actual[axis] - b
                                ) <= TOLERANCE

                                counts[
                                    "endpoint_checks"
                                ] += 1

                    for name, obj in protected.items():

                        assert matrix_error(
                            obj.matrix_world,
                            baseline[name]
                        ) <= TOLERANCE

                        counts[
                            "isolation_checks"
                        ] += 1

                    assert matrix_error(
                        torso_before,
                        torso.matrix_world
                    ) <= TOLERANCE

                    assert matrix_error(
                        head_before,
                        head.matrix_world
                    ) <= TOLERANCE

                    counts[
                        "posture_preservation_checks"
                    ] += 2

                    repeated = (
                        ContextGestureTransitionEngine
                        .evaluate(
                            engine,
                            outgoing_text,
                            incoming_text,
                            outgoing_time,
                            incoming_time,
                            elapsed,
                            transition_duration=(
                                TRANSITION_DURATION
                            ),
                            outgoing_settings=(
                                outgoing_settings
                            ),
                            incoming_settings=(
                                incoming_settings
                            )
                        )
                    )

                    assert repeated == result

                    counts[
                        "repeatability_checks"
                    ] += 1

                counts["transition_tests"] += 1

            print(
                "TRANSITIONS PASSED:",
                outgoing_context
            )

        engine.reset()
        posture.reset()

        for controller in engine.controls:

            expected = rest[controller.name]

            assert max(
                abs(a - b)
                for a, b in zip(
                    controller.rotation_euler,
                    expected
                )
            ) <= TOLERANCE

            counts["restore_checks"] += 1

        assert max(
            abs(v)
            for v in torso.rotation_euler
        ) <= TOLERANCE

        counts["restore_checks"] += 1

        passed += 1

        results.append({
            "character": template.stem,
            "personality": profile.type,
            "status": "passed"
        })

        print(
            "CHARACTER PASSED:",
            template.stem
        )

    except Exception as error:

        failed += 1

        results.append({
            "character": template.stem,
            "status": "failed",
            "error": repr(error)
        })

        print(
            "CHARACTER FAILED:",
            repr(error)
        )


summary = {
    "characters": len(templates),
    "passed": passed,
    "failed": failed,
    "supported_contexts": len(DIALOGUES),
    "gesture_pairs": len(DIALOGUES) ** 2,

    **counts,

    "maximum_error": maximum_error,

    "total_counted_checks": sum(
        value
        for key, value in counts.items()
        if key.endswith("_checks")
    ),

    "execution_time": round(
        time.perf_counter() - start,
        3
    )
}

path = (
    OUTPUT
    / "universal_context_transition_report.json"
)

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("UNIVERSAL CONTEXT TRANSITION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

if failed:

    raise RuntimeError(
        "Universal context transition tests failed"
    )

print(
    "TOONFORGE UNIVERSAL CONTEXT TRANSITION SUCCESS"
)
