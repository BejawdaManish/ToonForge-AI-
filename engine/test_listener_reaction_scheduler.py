import json
import math
import time

from pathlib import Path

from personality_engine import load_all_profiles

from listener_reaction_scheduler import (
    ListenerReactionScheduler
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
    ("I disagree with you.", "angry"),
    ("This is amazing!", "happy"),
    ("I can't believe it!", "surprised"),
    ("I am sorry.", "sad"),
    ("Thank you.", "happy"),
    ("See you tomorrow.", "neutral")
)

FPS_VALUES = (24, 30, 60)

schedule_checks = 0
frame_checks = 0
envelope_checks = 0
continuity_checks = 0
interruption_checks = 0
deterministic_checks = 0
independence_checks = 0
short_event_checks = 0

results = []

for character, profile in profiles.items():

    scheduler = ListenerReactionScheduler(
        profile
    )

    for event_id, (dialogue, emotion) in enumerate(
        CASES
    ):

        event = scheduler.schedule(
            dialogue,
            start=0.0,
            end=3.0,
            emotion=emotion,
            event_id=event_id
        )

        assert event["delay"] > 0

        assert event["duration"] > 0

        assert event["reaction_end"] <= 3.0

        schedule_checks += 1

        repeated = scheduler.schedule(
            dialogue,
            0.0,
            3.0,
            emotion,
            event_id
        )

        assert repeated == event

        deterministic_checks += 1

        for fps in FPS_VALUES:

            previous = None

            for frame in range(3 * fps + 1):

                t = frame / fps

                result = scheduler.evaluate(
                    event,
                    t
                )

                weight = result["weight"]

                assert math.isfinite(weight)

                assert 0.0 <= weight <= 1.0

                if not result["active"]:
                    assert weight == 0.0

                frame_checks += 1

                for channel in (
                    "effective_head_strength",
                    "effective_facial_strength",
                    "effective_gesture_strength"
                ):

                    assert (
                        0.0 <= result[channel] <= 1.0
                    )

                envelope_checks += 1

                if previous is not None:

                    assert abs(
                        weight - previous
                    ) <= 0.5

                    continuity_checks += 1

                previous = weight

                for role in ("speaker", "idle"):

                    interrupted = scheduler.evaluate(
                        event,
                        t,
                        role=role
                    )

                    assert not interrupted["active"]

                    assert interrupted["weight"] == 0.0

                    interruption_checks += 1

    # Identical personality, different actor IDs.

    actor_a = ListenerReactionScheduler(
        profile, actor_id="Actor_A"
    )

    actor_b = ListenerReactionScheduler(
        profile, actor_id="Actor_B"
    )

    for event_id in range(20):

        a = actor_a.schedule(
            "Hello everyone!",
            0.0, 3.0,
            event_id=event_id
        )

        b = actor_b.schedule(
            "Hello everyone!",
            0.0, 3.0,
            event_id=event_id
        )

        assert abs(
            a["delay"] - b["delay"]
        ) > 1e-9

        independence_checks += 1

    short_event = scheduler.schedule(
        "Hi!",
        0.0,
        0.05
    )

    assert not short_event["scheduled"]

    assert scheduler.evaluate(
        short_event,
        0.03
    )["weight"] == 0.0

    short_event_checks += 1

    results.append({
        "character": character,
        "personality": profile.type,
        "status": "passed"
    })

    print("CHARACTER PASSED:", character)


summary = {
    "total_characters": len(profiles),
    "passed_characters": len(results),
    "personality_types": len({
        p.type for p in profiles.values()
    }),
    "tested_fps": list(FPS_VALUES),
    "schedule_checks": schedule_checks,
    "frame_checks": frame_checks,
    "envelope_checks": envelope_checks,
    "continuity_checks": continuity_checks,
    "interruption_checks": interruption_checks,
    "deterministic_checks": deterministic_checks,
    "independence_checks": independence_checks,
    "short_event_checks": short_event_checks,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

report = OUTPUT / "listener_reaction_scheduler_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("LISTENER REACTION SCHEDULER SUMMARY")
print("=" * 60)

for key, value in summary.items():

    print(key.upper(), ":", value)

print("REPORT:", report)

print("TOONFORGE LISTENER REACTION SCHEDULER SUCCESS")