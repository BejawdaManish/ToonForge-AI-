import bpy
import sys
import math
import json
import time

from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import (
    build_controllers
)

from body_controller_engine import (
    build_body_controllers
)

from personality_engine import load_profile

from personality_posture_engine import (
    PersonalityPostureEngine
)

from torso_motion_engine import (
    TorsoMotionEngine
)

start = time.perf_counter()

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

TEMPLATES = (
    ROOT / "assets/characters/templates"
)

templates = sorted(
    TEMPLATES.glob("*.blend")
)

assert len(templates) == 11

motions = tuple(
    TorsoMotionEngine.MOTIONS
)

roles = ("speaker", "listener")

strengths = (0.0, 0.5, 1.0)

limits = tuple(
    math.radians(value)
    for value in TorsoMotionEngine.LIMITS
)

counts = {
    "posture_tests": 0,
    "pose_samples": 0,
    "rotation_checks": 0,
    "limit_checks": 0,
    "configuration_checks": 0,
    "stationary_checks": 0,
    "gesture_preservation_checks": 0,
    "neutral_checks": 0,
    "repeatability_checks": 0,
    "role_checks": 0,
    "disabled_checks": 0,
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

    build_body_controllers(
        scene,
        rig
    )

    profile = load_profile(
        template.stem
    )

    engine = PersonalityPostureEngine(
        rig,
        profile
    )

    engine.reset()

    bpy.context.view_layer.update()

    protected = [
        rig["root"],
        rig["pelvis"]
    ]

    for region in (
        "lower_body",
        "pelvis"
    ):

        for name in rig["body_groups"][region]:

            protected.append(
                bpy.data.objects[name]
            )

    stationary = {
        obj.name: obj.matrix_world.copy()
        for obj in protected
    }

    arms = [
        *rig["arms"].values(),
        *rig["elbows"].values(),
        *rig["hands"].values()
    ]

    arm_rotations = {
        obj.name: tuple(obj.rotation_euler)
        for obj in arms
    }

    original_geometry = {
        obj.name: obj.matrix_world.copy()
        for obj in rig["objects"]
    }

    character_maximum = [0.0, 0.0, 0.0]

    for motion in motions:

        for role in roles:

            for strength in strengths:

                counts["posture_tests"] += 1

                config = (
                    engine.body_language.evaluate(
                        role,
                        strength
                    )
                )

                for sample in range(31):

                    t = sample / 30

                    result = engine.apply(
                        motion,
                        t,
                        role,
                        strength
                    )

                    counts["pose_samples"] += 1

                    expected = result["rotation"]

                    actual = tuple(
                        rig["torso"].rotation_euler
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

                        assert error < 1e-5

                        counts["rotation_checks"] += 1

                        assert abs(actual[axis]) <= (
                            limits[axis] + 1e-6
                        )

                        counts["limit_checks"] += 1

                        character_maximum[axis] = max(
                            character_maximum[axis],
                            abs(math.degrees(actual[axis]))
                        )

                        if strength == 0.0:

                            assert abs(
                                actual[axis]
                            ) < 1e-9

                            counts["neutral_checks"] += 1

                    for key in (
                        "torso_strength",
                        "weight_shift_strength",
                        "transition_duration"
                    ):

                        assert result[key] == config[key]

                        counts[
                            "configuration_checks"
                        ] += 1

                    for obj in protected:

                        error = matrix_error(
                            obj.matrix_world,
                            stationary[obj.name]
                        )

                        assert error < 1e-5

                        counts["stationary_checks"] += 1

                    for obj in arms:

                        assert tuple(
                            obj.rotation_euler
                        ) == arm_rotations[obj.name]

                        counts[
                            "gesture_preservation_checks"
                        ] += 1

                    repeated = engine.evaluate(
                        motion,
                        t,
                        role,
                        strength
                    )

                    assert result == repeated

                    counts[
                        "repeatability_checks"
                    ] += 1

                    speaker = (
                        engine.body_language.evaluate(
                            "speaker",
                            strength
                        )
                    )

                    listener = (
                        engine.body_language.evaluate(
                            "listener",
                            strength
                        )
                    )

                    for key in (
                        "torso_strength",
                        "weight_shift_strength"
                    ):

                        assert (
                            listener[key]
                            <= speaker[key] + 1e-9
                        )

                        counts["role_checks"] += 1

        print("MOTION PASSED:", motion)


    for gestures, reactions, role in (
        (False, True, "speaker"),
        (False, True, "listener"),
        (True, False, "listener")
    ):

        disabled_profile = SimpleNamespace(
            type=profile.type,
            motion_speed=profile.motion_speed,
            gesture_intensity=profile.gesture_intensity,
            enabled=lambda feature: {
                "gestures": gestures,
                "listener_reactions": reactions
            }.get(feature, True)
        )

        disabled_engine = PersonalityPostureEngine(
            rig,
            disabled_profile
        )

        for motion in motions:

            result = disabled_engine.evaluate(
                motion,
                0.5,
                role
            )

            for value in result["rotation"]:

                assert abs(value) < 1e-9

                counts["disabled_checks"] += 1


    engine.reset()

    bpy.context.view_layer.update()

    for obj in rig["objects"]:

        error = matrix_error(
            obj.matrix_world,
            original_geometry[obj.name]
        )

        assert error < 1e-5

        counts["restore_checks"] += 1

    results.append({
        "character": template.stem,
        "personality": profile.type,
        "maximum_rotation_degrees":
            character_maximum,
        "status": "passed"
    })

    print(
        "MAXIMUM ROTATIONS:",
        character_maximum
    )

    print("CHARACTER PASSED:", template.stem)


summary = {
    "characters": len(templates),
    "passed": len(results),
    "failed": 0,
    "supported_personalities": 7,
    "supported_motions": len(motions),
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
    / "personality_posture_report.json"
)

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY POSTURE SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE PERSONALITY POSTURE SUCCESS")
