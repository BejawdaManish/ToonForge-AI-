from actor_emotion_resolver import ActorEmotionResolver

from listener_context_engine import ListenerContextEngine

from emotion_movement_profile_engine import EmotionMovementProfile


ACTORS = ["A", "B", "C"]

EMOTIONS = list(EmotionMovementProfile.PROFILES)

timeline = []

for index, emotion in enumerate(EMOTIONS):

    start = 1.0 + index * 3.0

    timeline.append({
        "speaker": ACTORS[index % 3],
        "start": start,
        "end": start + 2.0,
        "text": "The book is on the table.",
        "emotion": emotion
    })


engine = ActorEmotionResolver(
    ACTORS,
    timeline
)

speaker_checks = 0
listener_checks = 0
idle_checks = 0
profile_checks = 0

for line in timeline:

    for fraction in (0.0, 0.25, 0.5, 0.75, 0.99):

        time = line["start"] + fraction * 2.0

        for actor in ACTORS:

            result = engine.evaluate(actor, time)

            assert result["actor_id"] == actor

            if actor == line["speaker"]:

                assert result["role"] == "speaker"
                assert result["emotion"] == line["emotion"]
                assert result["strength"] == 1.0
                assert result["source"] == "own_dialogue"

                speaker_checks += 1

            else:

                expected = ListenerContextEngine.evaluate(
                    line["text"],
                    emotion=line["emotion"],
                    strength=1.0
                )

                assert result["role"] == "listener"

                assert (
                    result["emotion"]
                    == expected["facial_emotion"]
                )

                assert (
                    result["strength"]
                    == expected["strength"]
                )

                assert result["source"] == "listener_reaction"

                listener_checks += 1

            expected_profile = EmotionMovementProfile.evaluate(
                result["emotion"],
                result["strength"]
            )

            for key in expected_profile:

                assert result[key] == expected_profile[key]

                profile_checks += 1

    for actor in ACTORS:

        result = engine.evaluate(
            actor,
            line["end"]
        )

        assert result["role"] == "idle"
        assert result["emotion"] == "neutral"
        assert result["strength"] == 0.0
        assert result["walking_multiplier"] == 1.0
        assert result["turning_bias"] == 0.0

        idle_checks += 1


overlapping = ActorEmotionResolver(
    ACTORS,
    [
        {
            "speaker": "A",
            "start": 1.0,
            "end": 3.0,
            "text": "The book is here.",
            "emotion": "happy"
        },
        {
            "speaker": "B",
            "start": 2.0,
            "end": 4.0,
            "text": "The book is there.",
            "emotion": "sad"
        }
    ]
)

a = overlapping.evaluate("A", 2.5)
b = overlapping.evaluate("B", 2.5)
c = overlapping.evaluate("C", 2.5)

assert a["role"] == "speaker"
assert b["role"] == "speaker"
assert c["role"] == "listener"

assert a["emotion"] == "happy"
assert b["emotion"] == "sad"

assert a["overlapping_dialogue"]
assert b["overlapping_dialogue"]
assert c["overlapping_dialogue"]

assert (
    a["walking_multiplier"]
    > b["walking_multiplier"]
)

print("=" * 60)
print("ACTOR EMOTION RESOLUTION SUMMARY")
print("=" * 60)

print("ACTORS:", len(ACTORS))
print("SUPPORTED EMOTIONS:", len(EMOTIONS))
print("SPEAKER CHECKS:", speaker_checks)
print("LISTENER CHECKS:", listener_checks)
print("IDLE CHECKS:", idle_checks)
print("PROFILE CHECKS:", profile_checks)
print("SIMULTANEOUS SPEAKERS: PASSED")
print("ACTOR ISOLATION: PASSED")
print("FAILED: 0")

print("TOONFORGE ACTOR EMOTION RESOLUTION SUCCESS")
