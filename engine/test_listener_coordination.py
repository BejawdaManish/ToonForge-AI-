import math
import json
import time

from pathlib import Path

from personality_engine import load_all_profiles
from listener_reaction_scheduler import ListenerReactionScheduler
from listener_coordination_engine import ListenerCoordinationEngine
from universal_facial_engine import NEUTRAL, EMOTIONS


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

checks = {
    "frame_checks": 0,
    "head_checks": 0,
    "facial_checks": 0,
    "torso_checks": 0,
    "synchronization_checks": 0,
    "interruption_checks": 0,
    "deterministic_checks": 0,
    "continuity_checks": 0
}

results = []

for character, profile in profiles.items():

    scheduler = ListenerReactionScheduler(profile)
    engine = ListenerCoordinationEngine(profile)

    peak_head = 0.0
    peak_torso = 0.0
    peak_face = 0.0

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

            for frame in range(3 * fps + 1):

                t = frame / fps

                reaction = scheduler.evaluate(event, t)

                result = engine.evaluate(reaction)

                checks["frame_checks"] += 1

                head = result["head_rotation"]
                torso = result["torso_degrees"]
                face = result["facial_config"]

                for axis, value in enumerate(head):

                    assert math.isfinite(value)

                    assert abs(math.degrees(value)) <= (
                        engine.head.LIMITS[axis] + 1e-8
                    )

                    checks["head_checks"] += 1

                for axis, value in enumerate(torso):

                    assert math.isfinite(value)

                    assert abs(value) <= (
                        engine.TORSO_LIMITS[axis]
                    )

                    checks["torso_checks"] += 1

                target = EMOTIONS.get(
                    reaction["facial_emotion"],
                    NEUTRAL
                )

                assert len(face) == len(NEUTRAL)

                for base, goal, value in zip(
                    NEUTRAL, target, face
                ):

                    assert math.isfinite(value)

                    assert (
                        min(base, goal) - 1e-8
                        <= value
                        <= max(base, goal) + 1e-8
                    )

                    checks["facial_checks"] += 1

                if not reaction["active"]:

                    assert head == (0.0, 0.0, 0.0)
                    assert torso == (0.0, 0.0, 0.0)
                    assert face == tuple(NEUTRAL)

                assert result["weight"] == reaction["weight"]

                checks["synchronization_checks"] += 1

                if previous is not None:

                    difference = max(
                        abs(math.degrees(a - b))
                        for a, b in zip(
                            head,
                            previous["head_rotation"]
                        )
                    )

                    assert difference <= 5.0

                    checks["continuity_checks"] += 1

                previous = result

                for role in ("speaker", "idle"):

                    stopped = engine.evaluate(
                        scheduler.evaluate(
                            event,
                            t,
                            role=role
                        )
                    )

                    assert not stopped["active"]

                    assert stopped["head_rotation"] == (
                        0.0, 0.0, 0.0
                    )

                    assert stopped["torso_degrees"] == (
                        0.0, 0.0, 0.0
                    )

                    assert stopped["facial_config"] == (
                        tuple(NEUTRAL)
                    )

                    checks["interruption_checks"] += 1

                assert result == engine.evaluate(reaction)

                checks["deterministic_checks"] += 1

                peak_head = max(
                    peak_head,
                    max(abs(math.degrees(v)) for v in head)
                )

                peak_torso = max(
                    peak_torso,
                    max(abs(v) for v in torso)
                )

                peak_face = max(
                    peak_face,
                    max(
                        abs(a - b)
                        for a, b in zip(face, NEUTRAL)
                    )
                )

    results.append({
        "character": character,
        "personality": profile.type,
        "maximum_head_rotation": peak_head,
        "maximum_torso_rotation": peak_torso,
        "maximum_facial_change": peak_face,
        "status": "passed"
    })

    print("CHARACTER PASSED:", character)
    print("HEAD ROTATION:", round(peak_head, 4))
    print("TORSO ROTATION:", round(peak_torso, 4))
    print("FACIAL CHANGE:", round(peak_face, 4))


summary = {
    "total_characters": len(profiles),
    "passed_characters": len(results),
    "tested_fps": list(FPS_VALUES),
    **checks,
    "total_checks": sum(checks.values()),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started, 3
    )
}

report = OUTPUT / "listener_coordination_report.json"

report.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("LISTENER COORDINATION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report)
print("TOONFORGE LISTENER COORDINATION SUCCESS")