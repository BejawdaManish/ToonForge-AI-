import math


class PelvisWeightShiftEngine:

    ROLE_WEIGHTS = {
        "speaker": 1.0,
        "listener": 0.65,
        "idle": 0.25
    }

    EMOTION_WEIGHTS = {
        "neutral": 1.0,
        "talking": 1.0,
        "happy": 1.15,
        "angry": 1.2,
        "confused": 0.8,
        "surprised": 1.1,
        "sad": 0.5
    }

    MAX_LATERAL_RATIO = 0.008
    MAX_FORWARD_RATIO = 0.003
    MAX_VERTICAL_RATIO = 0.002

    MAX_PITCH = 1.0
    MAX_ROLL = 2.0
    MAX_YAW = 1.5

    def __init__(
        self,
        body_height,
        intensity=1.0,
        motion_speed=1.0,
        phase_offset=0.0
    ):

        values = (
            body_height,
            intensity,
            motion_speed,
            phase_offset
        )

        if not all(math.isfinite(v) for v in values):
            raise ValueError("Invalid pelvis settings")

        if body_height <= 0:
            raise ValueError("Invalid body height")

        if motion_speed <= 0:
            raise ValueError("Invalid motion speed")

        self.body_height = body_height

        self.intensity = max(
            0.0, min(1.0, intensity)
        )

        self.motion_speed = motion_speed
        self.phase_offset = phase_offset

        self.reset()

    def reset(self):

        self.phase = self.phase_offset
        self.strength = 0.0

    def evaluate(
        self,
        dt,
        role="idle",
        emotion="neutral",
        strength=1.0
    ):

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid time step")

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        if role not in self.ROLE_WEIGHTS:
            raise ValueError("Invalid role")

        strength = max(0.0, min(1.0, strength))

        target_strength = min(
            1.0,
            self.ROLE_WEIGHTS[role]
            * self.EMOTION_WEIGHTS.get(emotion, 1.0)
            * self.intensity
            * strength
        )

        alpha = 1.0 - math.exp(
            -dt * self.motion_speed / 0.45
        )

        self.strength += (
            target_strength - self.strength
        ) * alpha

        self.phase = (
            self.phase
            + dt * self.motion_speed
            * 2.0 * math.pi / 4.0
        ) % (2.0 * math.pi)

        wave = math.sin(self.phase)
        secondary = math.sin(self.phase * 2.0)

        weight = self.strength
        height = self.body_height

        lateral = (
            wave * height
            * self.MAX_LATERAL_RATIO * weight
        )

        forward = (
            secondary * height
            * self.MAX_FORWARD_RATIO * weight
        )

        vertical = (
            (math.cos(self.phase * 2.0) - 1.0)
            * 0.5 * height
            * self.MAX_VERTICAL_RATIO * weight
        )

        pitch = (
            secondary * self.MAX_PITCH * weight
        )

        roll = (
            wave * self.MAX_ROLL * weight
        )

        yaw = (
            wave * self.MAX_YAW * weight
        )

        return {
            "location_offset": (
                lateral,
                forward,
                vertical
            ),
            "rotation_offset": (
                math.radians(pitch),
                math.radians(roll),
                math.radians(yaw)
            ),
            "weight_distribution": (
                0.5 - wave * weight * 0.2,
                0.5 + wave * weight * 0.2
            ),
            "role": role,
            "emotion": emotion,
            "strength": weight,
            "phase": self.phase
        }

    def statistics(self):

        return {
            "body_height": self.body_height,
            "intensity": self.intensity,
            "motion_speed": self.motion_speed,
            "adaptive_scaling": True,
            "smooth_weight_transitions": True,
            "role_aware": True,
            "emotion_aware": True,
            "procedural_weight_shift": True
        }