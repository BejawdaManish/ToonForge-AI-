import math
import os

from personality_standing_engine import (
    resolve_standing_profile
)


class WalkingArmSwingEngine:

    PROFILES = {
        "friendly":    (18.0, 10.0, 3.0),
        "energetic":   (28.0, 18.0, 5.0),
        "confident":   (22.0, 12.0, 4.0),
        "intelligent": (15.0, 10.0, 2.5),
        "calm":        (12.0, 8.0, 2.0),
        "strict":      (16.0, 9.0, 2.5),
        "adventurous": (25.0, 15.0, 4.5)
    }

    def __init__(self, character_id):

        self.character_id = character_id

        profile = resolve_standing_profile(
            character_id
        )

        self.personality = profile["personality"]

        (
            self.shoulder_amplitude,
            self.elbow_amplitude,
            self.torso_amplitude
        ) = self.PROFILES[self.personality]

    def evaluate(
        self,
        walking_result,
        intensity=1.0
    ):

        if (
            not math.isfinite(intensity)
            or not 0.0 <= intensity <= 1.0
        ):
            raise ValueError("Invalid arm swing intensity")

        phase = float(
            walking_result["feet"]["Left"]["phase"]
        )

        if not 0.0 <= phase < 1.0:
            raise ValueError("Invalid walking phase")

        cycle = 2.0 * math.pi * phase

        # Opposite arm movement relative to the
        # nominal forward position of each leg.
        swing = math.cos(
            cycle - math.pi * 0.1
        )

        natural_motion = (
            os.getenv(
                "TOONFORGE_NATURAL_WALKING_ARMS", "0"
            ) == "1"
        )

        shoulder_gain = 0.85 if natural_motion else 1.0
        elbow_gain = 0.65 if natural_motion else 1.0
        torso_gain = 0.80 if natural_motion else 1.0

        arms = {}

        for side in ("Left", "Right"):

            sign = (
                -1.0 if side == "Left" else 1.0
            )

            direction = sign * swing

            shoulder = (
                self.shoulder_amplitude
                * shoulder_gain
                * direction
                * intensity
            )

            elbow = (
                self.elbow_amplitude
                * elbow_gain
                * (
                    (0.45 + 0.25 * direction)
                    if natural_motion
                    else (0.65 + 0.35 * direction)
                )
                * intensity
            )

            arms[side] = {
                "shoulder_pitch_degrees": shoulder,
                "elbow_flexion_degrees": elbow,
                "shoulder_pitch_radians":
                    math.radians(shoulder),
                "elbow_flexion_radians":
                    math.radians(elbow),
                "swing_weight": direction
            }

        torso_twist = (
            -self.torso_amplitude
            * torso_gain
            * math.cos(cycle)
            * intensity
        )

        return {
            "character_id": self.character_id,
            "personality": self.personality,
            "phase": phase,
            "intensity": intensity,
            "arms": arms,
            "torso_twist_degrees": torso_twist,
            "torso_twist_radians":
                math.radians(torso_twist)
        }

    def statistics(self):

        return {
            "character_id": self.character_id,
            "personality": self.personality,
            "shoulder_amplitude":
                self.shoulder_amplitude,
            "elbow_amplitude":
                self.elbow_amplitude,
            "torso_amplitude":
                self.torso_amplitude,
            "alternating_arm_swing": True,
            "adaptive_elbow_flexion": True,
            "torso_counter_rotation": True,
            "personality_driven": True,
            "blender_independent": True
        }
