import math


class IdleMotionEngine:

    ROLE_WEIGHTS = {
        "idle": 1.0,
        "listener": 0.55,
        "speaker": 0.20
    }

    MAX_BREATHING_RATIO = 0.0015

    TORSO_LIMITS = (0.6, 0.4, 0.3)

    SHOULDER_LIMITS = (0.4, 0.3, 0.2)

    def __init__(
        self,
        body_height,
        intensity=1.0,
        motion_speed=1.0,
        phase_offset=0.0
    ):

        if not all(
            math.isfinite(v)
            for v in (
                body_height,
                intensity,
                motion_speed,
                phase_offset
            )
        ):
            raise ValueError("Invalid idle settings")

        if body_height <= 0 or motion_speed <= 0:
            raise ValueError("Invalid motion proportions")

        self.body_height = body_height
        self.intensity = max(0.0, min(1.0, intensity))
        self.motion_speed = motion_speed
        self.phase_offset = phase_offset

        self.reset()

    def reset(self):

        self.phase = self.phase_offset % (2 * math.pi)
        self.secondary_phase = self.phase
        self.strength = 0.0

    def evaluate(
        self,
        dt,
        role="idle",
        strength=1.0
    ):

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid time step")

        if not math.isfinite(strength):
            raise ValueError("Invalid strength")

        if role not in self.ROLE_WEIGHTS:
            raise ValueError("Invalid animation role")

        strength = max(0.0, min(1.0, strength))

        target = (
            self.ROLE_WEIGHTS[role]
            * self.intensity
            * strength
        )

        # Smooth role transitions.

        alpha = 1.0 - math.exp(
            -dt * self.motion_speed / 0.6
        )

        self.strength += (
            target - self.strength
        ) * alpha

        # Continuous breathing and secondary movement.

        self.phase = (
            self.phase
            + dt * self.motion_speed
            * 2.0 * math.pi / 4.5
        ) % (2.0 * math.pi)

        self.secondary_phase = (
            self.secondary_phase
            + dt * self.motion_speed
            * 2.0 * math.pi / 7.3
        ) % (2.0 * math.pi)

        breathing = (
            math.sin(self.phase)
            if getattr(self, "breathing_enabled", True)
            else 0.0
        )

        sway = math.sin(self.secondary_phase)

        weight = self.strength

        vertical = (
            breathing
            * self.body_height
            * self.MAX_BREATHING_RATIO
            * weight
        )

        torso = (
            math.radians(0.6 * breathing * weight),
            math.radians(0.4 * sway * weight),
            math.radians(0.3 * sway * weight)
        )

        left_shoulder = (
            math.radians(0.4 * breathing * weight),
            math.radians(0.3 * sway * weight),
            math.radians(0.2 * sway * weight)
        )

        right_shoulder = (
            math.radians(0.4 * breathing * weight),
            math.radians(-0.3 * sway * weight),
            math.radians(-0.2 * sway * weight)
        )

        return {
            "role": role,
            "strength": weight,
            "breathing": breathing,
            "breathing_offset": vertical,
            "torso_rotation": torso,
            "left_shoulder_rotation": left_shoulder,
            "right_shoulder_rotation": right_shoulder,
            "phase": self.phase
        }

    def statistics(self):

        return {
            "body_height": self.body_height,
            "intensity": self.intensity,
            "motion_speed": self.motion_speed,
            "procedural_breathing": True,
            "secondary_motion": True,
            "smooth_role_transitions": True,
            "independent_motion_phase": True
        }
