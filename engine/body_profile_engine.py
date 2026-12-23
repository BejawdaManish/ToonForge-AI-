from copy import deepcopy


BODY_PROFILES = {
    "balanced": {
        "shoulder_width": 1.00,
        "chest_width": 1.00,
        "waist_width": 0.90,
        "torso_depth": 1.00,
        "arm_thickness": 1.00,
        "leg_thickness": 1.00,
        "hand_size": 1.00,
        "foot_size": 1.00,
    },
    "slim": {
        "shoulder_width": 0.90,
        "chest_width": 0.88,
        "waist_width": 0.78,
        "torso_depth": 0.88,
        "arm_thickness": 0.85,
        "leg_thickness": 0.85,
        "hand_size": 0.95,
        "foot_size": 0.95,
    },
    "athletic": {
        "shoulder_width": 1.20,
        "chest_width": 1.15,
        "waist_width": 0.88,
        "torso_depth": 1.10,
        "arm_thickness": 1.15,
        "leg_thickness": 1.10,
        "hand_size": 1.05,
        "foot_size": 1.05,
    },
    "broad": {
        "shoulder_width": 1.15,
        "chest_width": 1.18,
        "waist_width": 1.12,
        "torso_depth": 1.15,
        "arm_thickness": 1.10,
        "leg_thickness": 1.08,
        "hand_size": 1.05,
        "foot_size": 1.05,
    },
    "compact": {
        "shoulder_width": 0.92,
        "chest_width": 0.95,
        "waist_width": 0.92,
        "torso_depth": 0.95,
        "arm_thickness": 0.95,
        "leg_thickness": 0.95,
        "hand_size": 0.95,
        "foot_size": 0.95,
    },
}


CHARACTER_PROFILES = {
    "athlete_01": "athletic",
    "businessman_01": "balanced",
    "college_student_01": "compact",
    "developer_01": "slim",
    "doctor_01": "balanced",
    "gamer_01": "compact",
    "scientist_01": "slim",
    "student_01": "compact",
    "tall_student_01": "slim",
    "teacher_01": "broad",
    "traveller_01": "athletic",
}


def get_body_profile(profile_name):

    if profile_name not in BODY_PROFILES:
        raise ValueError(
            f"Unknown body profile: {profile_name}"
        )

    return deepcopy(BODY_PROFILES[profile_name])


def resolve_body_profile(character_id, override=None):

    profile_name = (
        override
        if override is not None
        else CHARACTER_PROFILES.get(
            character_id, "balanced"
        )
    )

    return {
        "name": profile_name,
        "parameters": get_body_profile(profile_name),
    }


def validate_body_profile(profile):

    required = set(BODY_PROFILES["balanced"])

    if set(profile) != required:
        raise ValueError("Invalid body profile fields")

    for name, value in profile.items():

        if type(value) not in (int, float):
            raise ValueError(f"Invalid value: {name}")

        if not 0.7 <= value <= 1.4:
            raise ValueError(f"Out of range: {name}")

    return True
