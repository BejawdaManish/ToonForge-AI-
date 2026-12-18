import math
import hashlib

from idle_motion_engine import IdleMotionEngine


class PersonalityIdleEngine:

    PERSONALITY_INTENSITY = {
        "energetic": 1.0,
        "confident": 0.65,
        "friendly": 0.80,
        "intelligent": 0.55,
        "calm": 0.40,
        "strict": 0.45,
        "adventurous": 0.90
    }

    def __init__(
        self,
        profile,
        body_height,
        actor_id="A"
    ):

        self.profile = profile
        self.actor_id = actor_id

        if profile.type not in self.PERSONALITY_INTENSITY:

            raise ValueError("Unknown personality")

        self.intensity = (
            self.PERSONALITY_INTENSITY[profile.type]
            * profile.gesture_intensity
        )

        # Stable, independent phase for each actor.

        identity = (
            f"{profile.character_id}:{actor_id}"
        )

        digest = hashlib.sha256(
            identity.encode("utf-8")
        ).digest()

        seed = int.from_bytes(
            digest[:8], "big"
        )

        self.phase_offset = (
            seed / (2 ** 64)
        ) * 2.0 * math.pi

        self.engine = IdleMotionEngine(
            body_height=body_height,
            intensity=self.intensity,
            motion_speed=profile.motion_speed,
            phase_offset=self.phase_offset
        )

    def evaluate(
        self,
        dt,
        role="idle",
        strength=1.0
    ):

        if not math.isfinite(strength):

            raise ValueError("Invalid strength")

        if not self.profile.enabled("gestures"):

            strength = 0.0

        if role == "listener":

            if not self.profile.enabled(
                "listener_reactions"
            ):

                strength = 0.0

        result = self.engine.evaluate(
            dt,
            role=role,
            strength=strength
        )

        return {
            **result,
            "actor_id": self.actor_id,
            "personality": self.profile.type,
            "personality_intensity": self.intensity,
            "motion_speed": self.profile.motion_speed,
            "phase_offset": self.phase_offset
        }

    def reset(self):

        self.engine.reset()

    def statistics(self):

        return {
            **self.engine.statistics(),
            "actor_id": self.actor_id,
            "personality": self.profile.type,
            "personality_intensity": self.intensity,
            "phase_offset": self.phase_offset,
            "personality_aware": True,
            "deterministic_actor_phase": True,
            "independent_idle_behaviour": True
        }