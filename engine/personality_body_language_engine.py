import math


class PersonalityBodyLanguageEngine:

    SETTINGS = {

        "energetic": {
            "gesture_scale": 1.00,
            "torso_scale": 1.00,
            "weight_shift_scale": 1.00,
            "listener_activity": 0.85,
            "asymmetry": 0.80,
            "transition_duration": 0.22
        },

        "calm": {
            "gesture_scale": 0.60,
            "torso_scale": 0.55,
            "weight_shift_scale": 0.50,
            "listener_activity": 0.35,
            "asymmetry": 0.30,
            "transition_duration": 0.45
        },

        "confident": {
            "gesture_scale": 0.85,
            "torso_scale": 0.70,
            "weight_shift_scale": 0.65,
            "listener_activity": 0.50,
            "asymmetry": 0.55,
            "transition_duration": 0.35
        },

        "friendly": {
            "gesture_scale": 0.90,
            "torso_scale": 0.85,
            "weight_shift_scale": 0.80,
            "listener_activity": 0.75,
            "asymmetry": 0.65,
            "transition_duration": 0.32
        },

        "intelligent": {
            "gesture_scale": 0.75,
            "torso_scale": 0.65,
            "weight_shift_scale": 0.55,
            "listener_activity": 0.65,
            "asymmetry": 0.70,
            "transition_duration": 0.38
        },

        "strict": {
            "gesture_scale": 0.80,
            "torso_scale": 0.60,
            "weight_shift_scale": 0.45,
            "listener_activity": 0.40,
            "asymmetry": 0.45,
            "transition_duration": 0.28
        },

        "adventurous": {
            "gesture_scale": 0.95,
            "torso_scale": 0.95,
            "weight_shift_scale": 0.90,
            "listener_activity": 0.80,
            "asymmetry": 0.75,
            "transition_duration": 0.25
        }
    }

    ROLES = ("speaker", "listener")

    def __init__(self, profile):

        if profile.type not in self.SETTINGS:

            raise ValueError(
                f"Unsupported personality: {profile.type}"
            )

        self.profile = profile

        self.settings = dict(
            self.SETTINGS[profile.type]
        )

        self.motion_speed = float(
            profile.motion_speed
        )

        if (
            not math.isfinite(self.motion_speed)
            or self.motion_speed <= 0
        ):

            raise ValueError(
                "Invalid personality motion speed"
            )

        self.validate_settings()


    def validate_settings(self):

        for key, value in self.settings.items():

            if not math.isfinite(value):

                raise ValueError(
                    f"Invalid setting: {key}"
                )

            if key == "transition_duration":

                if not 0.15 <= value <= 0.60:

                    raise ValueError(
                        "Invalid transition duration"
                    )

            elif not 0.0 <= value <= 1.0:

                raise ValueError(
                    f"Setting outside limits: {key}"
                )


    @staticmethod
    def clamp(value):

        return max(
            0.0,
            min(1.0, value)
        )


    def evaluate(
        self,
        role="speaker",
        strength=1.0
    ):

        if role not in self.ROLES:

            raise ValueError(
                f"Unsupported role: {role}"
            )

        strength = float(strength)

        if not math.isfinite(strength):

            raise ValueError(
                "Invalid body language strength"
            )

        strength = self.clamp(strength)

        enabled = self.profile.enabled(
            "gestures"
        )

        listener_enabled = self.profile.enabled(
            "listener_reactions"
        )

        if not enabled:

            strength = 0.0

        if (
            role == "listener"
            and not listener_enabled
        ):

            strength = 0.0

        role_factor = (
            self.settings["listener_activity"]
            if role == "listener"
            else 1.0
        )

        effective_strength = (
            strength * role_factor
        )

        return {

            "personality":
                self.profile.type,

            "role":
                role,

            "gesture_strength":
                self.clamp(
                    self.settings["gesture_scale"]
                    * effective_strength
                ),

            "torso_strength":
                self.clamp(
                    self.settings["torso_scale"]
                    * effective_strength
                ),

            "weight_shift_strength":
                self.clamp(
                    self.settings["weight_shift_scale"]
                    * effective_strength
                ),

            "asymmetry":
                self.clamp(
                    self.settings["asymmetry"]
                    * effective_strength
                ),

            "listener_activity":
                self.settings["listener_activity"],

            "transition_duration":
                self.settings["transition_duration"],

            "motion_speed":
                self.motion_speed,

            "gestures_enabled":
                enabled,

            "listener_reactions_enabled":
                listener_enabled
        }


    def statistics(self):

        return {

            "personality":
                self.profile.type,

            "supported_personalities":
                len(self.SETTINGS),

            "configuration_parameters":
                len(self.settings),

            "supported_roles":
                len(self.ROLES),

            "motion_speed":
                self.motion_speed,

            "settings":
                dict(self.settings),

            "external_api_required":
                False
        }
