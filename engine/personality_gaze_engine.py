
import math
import os


class PersonalityGazeEngine:

    PROFILES = {
        "energetic": {
            "contact": 0.75,
            "look_away": 0.35,
            "speed": 1.20,
            "yaw": 8.0,
            "pitch": 4.0
        },
        "confident": {
            "contact": 0.90,
            "look_away": 0.40,
            "speed": 0.90,
            "yaw": 4.0,
            "pitch": 2.0
        },
        "friendly": {
            "contact": 0.85,
            "look_away": 0.55,
            "speed": 1.00,
            "yaw": 5.0,
            "pitch": 3.0
        },
        "intelligent": {
            "contact": 0.70,
            "look_away": 0.85,
            "speed": 0.85,
            "yaw": 7.0,
            "pitch": 5.0
        },
        "calm": {
            "contact": 0.80,
            "look_away": 0.90,
            "speed": 0.70,
            "yaw": 4.0,
            "pitch": 2.0
        },
        "strict": {
            "contact": 0.95,
            "look_away": 0.40,
            "speed": 0.95,
            "yaw": 3.0,
            "pitch": 1.5
        },
        "adventurous": {
            "contact": 0.65,
            "look_away": 0.50,
            "speed": 1.10,
            "yaw": 9.0,
            "pitch": 5.0
        }
    }

    def __init__(self, personality):

        personality = personality.lower().strip()

        if personality not in self.PROFILES:

            raise ValueError(
                f"Unknown personality: {personality}"
            )

        self.personality = personality

        self.profile = dict(
            self.PROFILES[personality]
        )

    @staticmethod
    def smoothstep(value):

        value = max(0.0, min(1.0, value))

        return value * value * (3.0 - 2.0 * value)

    def evaluate(
        self,
        time,
        role="speaker",
        emotion="neutral",
        phase_offset=0.0
    ):

        if role not in (
            "speaker", "listener", "idle"
        ):

            raise ValueError("Invalid gaze role")

        if not all(
            math.isfinite(v)
            for v in (time, phase_offset)
        ):

            raise ValueError("Invalid gaze time")

        profile = self.profile

        contact = profile["contact"]

        if role == "listener":

            contact += 0.08

        elif role == "idle":

            contact -= 0.25

        if emotion == "confused":

            contact -= 0.12

        elif emotion == "surprised":

            contact += 0.05

        elif emotion == "sad":

            contact -= 0.10

        contact = max(
            0.20, min(0.97, contact)
        )

        away_duration = (
            profile["look_away"]
            / profile["speed"]
        )

        period = (
            away_duration / (1.0 - contact)
        )

        contact_duration = (
            period - away_duration
        )

        elapsed = time + phase_offset

        if os.environ.get(
            "TOONFORGE_NATURAL_GAZE", "0"
        ) == "1":

            # Smooth, deterministic timing variation.
            # Preserve reproducibility across renders.

            elapsed += (
                0.18 * math.sin(
                    0.73 * elapsed + phase_offset
                )
                + 0.09 * math.sin(
                    1.31 * elapsed + phase_offset
                )
            )

        cycle_index = math.floor(
            elapsed / period
        )

        cycle = elapsed % period

        weight = 0.0

        if cycle >= contact_duration:

            progress = (
                cycle - contact_duration
            ) / away_duration

            weight = self.smoothstep(
                math.sin(math.pi * progress)
            )

        direction = (
            1 if cycle_index % 2 == 0
            else -1
        )

        yaw = (
            direction
            * profile["yaw"]
            * weight
        )

        pitch = (
            profile["pitch"] * weight
        )

        if emotion == "sad":

            pitch *= -1

        return {
            "personality": self.personality,
            "role": role,
            "emotion": emotion,
            "contact_ratio": contact,
            "contact_weight": 1.0 - weight,
            "look_away_weight": weight,
            "yaw_offset": yaw,
            "pitch_offset": pitch,
            "motion_speed": profile["speed"],
            "period": period,
            "looking_away": weight > 0.001
        }

    def apply(
        self,
        tracker,
        adaptive,
        target,
        time,
        role="speaker",
        emotion="neutral",
        phase_offset=0.0
    ):

        behaviour = self.evaluate(
            time,
            role,
            emotion,
            phase_offset
        )

        targets = tracker.evaluate(target)

        eyes = {}

        for side, state in targets.items():

            if state["valid"]:

                yaw = (
                    state["raw_yaw"]
                    + behaviour["yaw_offset"]
                )

                pitch = (
                    state["raw_pitch"]
                    + behaviour["pitch_offset"]
                )

            else:

                yaw = 0.0
                pitch = 0.0

            eyes[side] = adaptive.apply_eye(
                side, yaw, pitch
            )

        return {
            "behaviour": behaviour,
            "eyes": eyes
        }
