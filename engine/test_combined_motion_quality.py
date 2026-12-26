import math
import json

from pathlib import Path

from personality_engine import load_all_profiles
from motion_analysis_engine import analyze_motion

from trajectory_smoothing_engine import (
    TrajectorySmoothingEngine
)

from adaptive_trajectory_smoothing_engine import (
    AdaptiveTrajectorySmoothingEngine
)

from secondary_body_motion_engine import (
    SecondaryBodyMotionEngine
)

from anticipation_follow_through_engine import (
    AnticipationFollowThroughEngine
)

from cross_controller_synchronization_engine import (
    CrossControllerSynchronizationEngine
)


profiles = load_all_profiles()

assert len(profiles) == 11

metrics = (
    "displacement",
    "velocity",
    "acceleration",
    "jerk"
)

controllers = {
    "Gesture_Left_Shoulder": ("shoulder", 0.35),
    "Gesture_Right_Shoulder": ("shoulder", 0.45),
    "Gesture_Left_Elbow": ("elbow", 0.55),
    "Gesture_Right_Elbow": ("elbow", 0.65),
    "Gesture_Left_Wrist": ("wrist", 0.20),
    "Gesture_Right_Wrist": ("wrist", 0.25),
    "Torso_Controller": ("torso", 0.12)
}

import os

budget = float(
    os.getenv("TOONFORGE_TEST_CORRECTION_BUDGET", "9")
)

CrossControllerSynchronizationEngine.GROUP_BUDGET = (
    math.radians(budget)
)

results = []
checks = 0
maximum_group = 0.0

for character, profile in sorted(profiles.items()):

    for fps in (24, 30, 60):

        frames = fps * 6

        original = {}

        for index, (name, settings) in enumerate(
            controllers.items()
        ):

            joint, amplitude = settings

            track = []

            for frame in range(frames):

                t = frame / fps

                activity = (
                    0.05 if t < 1.0
                    else 1.0 if t < 3.0
                    else 0.5 if t < 4.0
                    else 0.05
                )

                phase = (
                    t * 4.0 * profile.motion_speed
                    + index * 0.15
                )

                track.append((
                    amplitude * activity * math.sin(phase),
                    amplitude * activity * 0.5 * math.cos(phase),
                    amplitude * activity * 0.25 * math.sin(phase * 0.5)
                ))

            original[name] = track

        legacy = TrajectorySmoothingEngine(
            fps=fps,
            motion_speed=profile.motion_speed
        ).smooth_tracks(original)

        refined = AdaptiveTrajectorySmoothingEngine(
            fps=fps,
            motion_speed=profile.motion_speed
        ).smooth_tracks(original)

        for name, settings in controllers.items():

            joint = settings[0]

            if joint == "torso":
                continue

            refined[name] = SecondaryBodyMotionEngine.refine(
                refined[name],
                fps,
                joint,
                profile.type
            )

            refined[name] = AnticipationFollowThroughEngine.refine(
                refined[name],
                fps,
                joint
            )

        refined = CrossControllerSynchronizationEngine.refine(
            original,
            refined
        )

        for name in controllers:

            assert len(refined[name]) == frames

            assert refined[name][0] == original[name][0]
            assert refined[name][-1] == original[name][-1]

        for frame in range(frames):

            combined = 0.0

            for name, settings in controllers.items():

                joint = settings[0]

                delta = tuple(
                    b - a
                    for a, b in zip(
                        original[name][frame],
                        refined[name][frame]
                    )
                )

                magnitude = math.sqrt(
                    sum(v * v for v in delta)
                )

                assert math.isfinite(magnitude)

                assert magnitude <= (
                    CrossControllerSynchronizationEngine.LIMITS[joint]
                    + 1e-9
                )

                combined += magnitude ** 2

                checks += 1

            combined = math.sqrt(combined)

            assert combined <= (
                CrossControllerSynchronizationEngine.GROUP_BUDGET
                + 1e-9
            )

            maximum_group = max(
                maximum_group, combined
            )

        comparison = {}

        for mode, tracks in (
            ("baseline", original),
            ("legacy", legacy),
            ("refined", refined)
        ):

            analyses = [
                analyze_motion(track, fps)
                for track in tracks.values()
            ]

            comparison[mode] = {
                metric: {
                    "maximum": max(
                        item[metric]["maximum"]
                        for item in analyses
                    ),
                    "rms": math.sqrt(
                        sum(
                            item[metric]["rms"] ** 2
                            for item in analyses
                        ) / len(analyses)
                    )
                }
                for metric in metrics
            }

        preservation = {}

        for mode, tracks in (
            ("legacy", legacy),
            ("refined", refined)
        ):

            errors = [
                math.degrees(b - a)
                for name in original
                for before, after in zip(
                    original[name], tracks[name]
                )
                for a, b in zip(before, after)
            ]

            preservation[mode] = {
                "rotation_error_rms": math.sqrt(
                    sum(v * v for v in errors)
                    / len(errors)
                ),
                "maximum_rotation_error": max(
                    abs(v) for v in errors
                )
            }

        reductions = {}

        for metric in metrics:

            before = comparison["baseline"][metric]["rms"]
            after = comparison["refined"][metric]["rms"]

            reductions[metric] = (
                100.0 * (before - after) / before
                if before > 0.0 else 0.0
            )

        results.append({
            "character": character,
            "personality": profile.type,
            "fps": fps,
            "comparison": comparison,
            "preservation": preservation,
            "reduction_percent": reductions
        })

        print(
            character,
            "FPS:", fps,
            "JERK REDUCTION:",
            round(reductions["jerk"], 2),
            "%"
        )


summary = {
    "characters": len(profiles),
    "test_cases": len(results),
    "controller_checks": checks,
    "maximum_group_correction_degrees": math.degrees(
        maximum_group
    )
}

for metric in metrics:

    values = [
        item["reduction_percent"][metric]
        for item in results
    ]

    summary[f"average_{metric}_reduction"] = round(
        sum(values) / len(values), 3
    )

    summary[f"minimum_{metric}_reduction"] = round(
        min(values), 3
    )

    summary[f"{metric}_improved_cases"] = sum(
        value > 0.0 for value in values
    )

summary["refined_beats_legacy_jerk_cases"] = sum(
    item["comparison"]["refined"]["jerk"]["rms"]
    < item["comparison"]["legacy"]["jerk"]["rms"]
    for item in results
)

summary["configured_budget"] = budget

for mode in ("legacy", "refined"):

    summary[f"{mode}_average_rotation_error_rms"] = (
        sum(
            item["preservation"][mode]["rotation_error_rms"]
            for item in results
        ) / len(results)
    )

output = (
    Path(__file__).resolve().parents[1]
    / "outputs/natural_animation_refinement"
)

output.mkdir(parents=True, exist_ok=True)

report = output / f"motion_budget_{budget:g}_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("=" * 65)
print("COMBINED MOTION QUALITY SUMMARY")
print("=" * 65)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("ENDPOINT PRESERVATION: PASSED")
print("FRAME COUNT PRESERVATION: PASSED")
print("INDIVIDUAL CORRECTION LIMITS: PASSED")
print("SHARED CORRECTION BUDGET: PASSED")
print("REPORT:", report)
print("TOONFORGE COMBINED MOTION ANALYSIS COMPLETE")
