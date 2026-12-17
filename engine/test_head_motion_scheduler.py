import math
import json

from pathlib import Path

from head_motion_scheduler import HeadMotionScheduler

from universal_head_motion_library import evaluate_motion

ROOT = Path(__file__).resolve().parents[1]

story = {
    "dialogue": [
        {"speaker": "A", "emotion": "happy"},
        {"speaker": "B", "emotion": "confused"},
        {"speaker": "A", "emotion": "angry"},
        {"speaker": "B", "emotion": "surprised"},
        {"speaker": "A", "emotion": "sad"},
        {"speaker": "B", "emotion": "neutral"}
    ]
}

timeline = [
    {
        "speaker": line["speaker"],
        "start": index * 3.0,
        "end": index * 3.0 + 2.5
    }
    for index, line in enumerate(story["dialogue"])
]

FPS = 30
DURATION = 18
FRAMES = FPS * DURATION

results = []

total_checks = 0

for character in ("A", "B"):

    scheduler = HeadMotionScheduler(
        character,
        story,
        timeline
    )

    counts = {
        "speaker": 0,
        "listener": 0,
        "idle": 0
    }

    maximum_rotation = 0.0

    print("\nCHARACTER:", character)

    for segment in scheduler.segments:

        print(
            "SEGMENT:",
            segment["role"],
            segment["motion"],
            round(segment["start"], 2),
            round(segment["end"], 2)
        )

    for frame in range(FRAMES):

        t = frame / FPS

        state = scheduler.evaluate(t)

        role = state["role"]

        counts[role] += 1

        rotation = state["rotation"]

        assert len(rotation) == 3

        assert all(
            math.isfinite(v)
            for v in rotation
        )

        assert 0 <= state["weight"] <= 1

        active = [
            line
            for line in timeline
            if line["start"] <= t < line["end"]
        ]

        if any(
            line["speaker"] == character
            for line in active
        ):

            assert role == "speaker"

        if role == "speaker":

            assert any(
                line["speaker"] == character
                for line in active
            )

        elif role == "listener":

            assert any(
                line["speaker"] != character
                for line in active
            )

            assert state["weight"] <= 0.75

        else:

            assert rotation == evaluate_motion(
                "idle", t
            )

        maximum_rotation = max(
            maximum_rotation,
            max(abs(v) for v in rotation)
        )

        total_checks += 1

    assert all(
        value > 0
        for value in counts.values()
    )

    # Check transitions at segment boundaries.

    for segment in scheduler.segments:

        for boundary in (
            segment["start"],
            segment["end"]
        ):

            before = scheduler.evaluate(
                max(0, boundary - 0.000001)
            )["rotation"]

            after = scheduler.evaluate(
                boundary + 0.000001
            )["rotation"]

            error = max(
                abs(a - b)
                for a, b in zip(before, after)
            )

            assert error < 0.001

    results.append({
        "character": character,
        "segments": len(scheduler.segments),
        "frames": FRAMES,
        "role_counts": counts,
        "maximum_rotation_degrees": maximum_rotation,
        "status": "passed"
    })

    print("SPEAKER FRAMES:", counts["speaker"])
    print("LISTENER FRAMES:", counts["listener"])
    print("IDLE FRAMES:", counts["idle"])
    print("TRANSITIONS: PASSED")
    print("SCHEDULER: PASSED")

output = ROOT / "outputs/universal_head_motion"

output.mkdir(parents=True, exist_ok=True)

report = output / "scheduler_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("TOONFORGE HEAD MOTION SCHEDULER SUMMARY")
print("=" * 60)

print("CHARACTERS:", len(results))
print("DIALOGUE SEGMENTS:", len(timeline))
print("TOTAL FRAME CHECKS:", total_checks)
print("PASSED:", len(results))
print("FAILED: 0")
print("REPORT:", report)
print("TOONFORGE HEAD MOTION SCHEDULER SUCCESS")
