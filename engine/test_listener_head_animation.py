import json
import math
import time

from pathlib import Path

from personality_engine import load_all_profiles

from listener_reaction_scheduler import (
    ListenerReactionScheduler
)

from listener_head_animation_engine import (
    ListenerHeadAnimationEngine
)


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/listener_reactions"

OUTPUT.mkdir(parents=True, exist_ok=True)

started = time.perf_counter()

profiles = load_all_profiles()

CASES = (
    ("Hello everyone!", "happy"),
    ("How does this work?", "confused"),
    ("Let me explain this.", "neutral"),
    ("Look over there.", "neutral"),
    ("I agree with you.", "happy"),
    ("I disagree with you.", "angry"),
    ("I am not sure.", "confused"),
    ("This is amazing!", "happy"),
    ("I can't believe it!", "surprised"),
    ("This is very important.", "neutral"),
    ("I am sorry.", "sad"),
    ("Thank you.", "happy"),
    ("See you tomorrow.", "neutral"),
    ("The computer is on the table.", "neutral")
)

FPS_VALUES = (24, 30, 60)

frame_checks = 0
rotation_checks = 0
continuity_checks = 0
rest_checks = 0
interruption_checks = 0
deterministic_checks = 0
movement_checks = 0

maximum_rotation = 0.0

results = []

for character, profile in profiles.items():

    scheduler = ListenerReactionScheduler(profile)

    engine = ListenerHeadAnimationEngine(profile)

    character_maximum = 0.0

    for event_id, (dialogue, emotion) in enumerate(CASES):

        event = scheduler.schedule(
            dialogue,
            0.0,
            3.0,
            emotion,
            event_id
        )

        for fps in FPS_VALUES:

            previous = None

            peak = 0.0

            for frame in range(3 * fps + 1):

                t = frame / fps

                reaction = scheduler.evaluate(
                    event,
                    t
                )

                result = engine.evaluate(reaction)

                rotation = result["rotation_degrees"]

                radians = result["rotation_radians"]

                assert len(rotation) == 3

                frame_checks += 1

                for axis, value in enumerate(rotation):

                    assert math.isfinite(value)

                    assert abs(value) <= engine.LIMITS[axis]

                    assert abs(
                        math.radians(value) - radians[axis]
                    ) < 1e-9

                    rotation_checks += 1

                magnitude = max(
                    abs(v) for v in rotation
                )

                peak = max(peak, magnitude)

                maximum_rotation = max(
                    maximum_rotation,
                    magnitude
                )

                character_maximum = max(
                    character_maximum,
                    magnitude
                )

                if not reaction["active"]:

                    assert rotation == (0.0, 0.0, 0.0)

                    rest_checks += 1

                if previous is not None:

                    difference = max(
                        abs(a - b)
                        for a, b in zip(
                            rotation,
                            previous
                        )
                    )

                    assert difference <= 5.0

                    continuity_checks += 1

                previous = rotation

                for role in ("speaker", "idle"):

                    interrupted = scheduler.evaluate(
                        event,
                        t,
                        role=role
                    )

                    stopped = engine.evaluate(
                        interrupted
                    )

                    assert stopped["rotation_degrees"] == (
                        0.0, 0.0, 0.0
                    )

                    interruption_checks += 1

                assert result == engine.evaluate(
                    reaction
                )

                deterministic_checks += 1

            if event["scheduled"] and event["head_strength"] > 0:

                assert peak > 1e-6

                movement_checks += 1

    results.append({
        "character": character,
        "personality": profile.type,
        "maximum_rotation": character_maximum,
        "status": "passed"
    })

    print("CHARACTER PASSED:", character)

    print("MAX ROTATION:", character_maximum)


summary = {
    "total_characters": len(profiles),
    "passed_characters": len(results),
    "personality_types": len({
        p.type for p in profiles.values()
    }),
    "tested_fps": list(FPS_VALUES),
    "frame_checks": frame_checks,
    "rotation_checks": rotation_checks,
    "continuity_checks": continuity_checks,
    "rest_checks": rest_checks,
    "interruption_checks": interruption_checks,
    "deterministic_checks": deterministic_checks,
    "movement_checks": movement_checks,
    "maximum_rotation": maximum_rotation,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

report = OUTPUT / "listener_head_animation_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("LISTENER HEAD ANIMATION SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE LISTENER HEAD ANIMATION SUCCESS")