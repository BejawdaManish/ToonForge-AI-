import json
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CONFIG = ROOT / "config/characters"

PERSONALITY_TYPES = {
    "energetic",
    "confident",
    "friendly",
    "intelligent",
    "calm",
    "strict",
    "adventurous"
}

ANIMATION_FEATURES = (
    "facial_expressions",
    "blinking",
    "lip_sync",
    "gestures",
    "listener_reactions",
    "head_motion"
)

# Proposed procedural motion speed multipliers.
# These can be tuned after visual testing.

PERSONALITY_STYLES = {
    "energetic": {
        "motion_speed": 1.20,
        "facial_intensity": 1.0
    },
    "confident": {
        "motion_speed": 0.90,
        "facial_intensity": 0.75
    },
    "friendly": {
        "motion_speed": 1.0,
        "facial_intensity": 0.90
    },
    "intelligent": {
        "motion_speed": 0.85,
        "facial_intensity": 0.80
    },
    "calm": {
        "motion_speed": 0.70,
        "facial_intensity": 0.65
    },
    "strict": {
        "motion_speed": 0.95,
        "facial_intensity": 0.85
    },
    "adventurous": {
        "motion_speed": 1.10,
        "facial_intensity": 0.95
    }
}


def validate_intensity(value, name):

    if isinstance(value, bool):

        raise ValueError(
            f"Invalid intensity: {name}"
        )

    if not isinstance(value, (int, float)):

        raise ValueError(
            f"Invalid intensity type: {name}"
        )

    if not math.isfinite(value):

        raise ValueError(
            f"Non-finite intensity: {name}"
        )

    if not 0.0 <= value <= 1.0:

        raise ValueError(
            f"Intensity outside range: {name}"
        )

    return float(value)


class PersonalityProfile:

    def __init__(self, config):

        self.character_id = config["id"]

        self.name = config["name"]

        personality = config["personality"]

        self.type = personality["type"]

        if self.type not in PERSONALITY_TYPES:

            raise ValueError(
                f"Unknown personality: {self.type}"
            )

        self.gesture_intensity = validate_intensity(
            personality["gesture_intensity"],
            "gesture_intensity"
        )

        self.head_motion_intensity = validate_intensity(
            personality["head_motion_intensity"],
            "head_motion_intensity"
        )

        self.reaction_intensity = validate_intensity(
            personality["reaction_intensity"],
            "reaction_intensity"
        )

        style = PERSONALITY_STYLES[self.type]

        self.motion_speed = style["motion_speed"]

        self.facial_intensity = style["facial_intensity"]

        self.animation = {}

        for feature in ANIMATION_FEATURES:

            enabled = config["animation"][feature]

            if not isinstance(enabled, bool):

                raise ValueError(
                    f"Invalid animation flag: {feature}"
                )

            self.animation[feature] = enabled

    def enabled(self, feature):

        return self.animation[feature]

    def to_dict(self):

        return {
            "character_id": self.character_id,
            "name": self.name,
            "type": self.type,
            "gesture_intensity": self.gesture_intensity,
            "head_motion_intensity": self.head_motion_intensity,
            "reaction_intensity": self.reaction_intensity,
            "motion_speed": self.motion_speed,
            "facial_intensity": self.facial_intensity,
            "animation": dict(self.animation)
        }


def load_all_profiles():

    profiles = {}

    for path in sorted(CONFIG.glob("*.json")):

        config = json.loads(
            path.read_text(
                encoding="utf-8-sig"
            )
        )

        profile = PersonalityProfile(config)

        if profile.character_id in profiles:

            raise RuntimeError(
                f"Duplicate character: {profile.character_id}"
            )

        profiles[profile.character_id] = profile

    if not profiles:

        raise RuntimeError(
            "No personality configurations found"
        )

    return profiles


def load_profile(character_id):

    profiles = load_all_profiles()

    if character_id not in profiles:

        raise KeyError(
            f"Unknown character: {character_id}"
        )

    return profiles[character_id]


if __name__ == "__main__":

    profiles = load_all_profiles()

    for profile in profiles.values():

        print(json.dumps(
            profile.to_dict(),
            indent=4
        ))

    print("TOTAL PROFILES:", len(profiles))

    print(
        "PERSONALITY TYPES:",
        len({p.type for p in profiles.values()})
    )

    print("TOONFORGE PERSONALITY ENGINE SUCCESS")
