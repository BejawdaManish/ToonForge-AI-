import re


ROLE_ALIASES = {
    "teacher": ["teacher", "professor", "lecturer", "educator"],
    "student": ["student", "schoolboy", "schoolgirl", "pupil"],
    "college_student": ["college student", "university student"],
    "tall_student": ["tall student"],
    "doctor": ["doctor", "physician", "surgeon"],
    "developer": ["developer", "programmer", "coder"],
    "scientist": ["scientist", "researcher", "chemist"],
    "businessman": ["businessman", "entrepreneur", "ceo"],
    "gamer": ["gamer", "streamer"],
    "athlete": ["athlete", "footballer", "runner"],
    "traveller": ["traveller", "traveler", "tourist", "explorer"]
}


ENVIRONMENT_ROLES = {
    "classroom": ("teacher", "student"),
    "gaming_room": ("gamer", "college_student"),
    "hospital": ("doctor", "student"),
    "office": ("businessman", "developer"),
    "laboratory": ("scientist", "college_student"),
    "gym": ("athlete", "college_student")
}


def find_role(text):

    text = str(text).casefold()

    aliases = sorted(
        [
            (alias, role)
            for role, values in ROLE_ALIASES.items()
            for alias in values
        ],
        key=lambda item: len(item[0]),
        reverse=True
    )

    for alias, role in aliases:

        if re.search(
            r"\b" + re.escape(alias) + r"\b",
            text
        ):
            return role

    return None


def detect_speaker_roles(story, speakers):

    environment = str(
        story.get("environment", "")
    ).casefold()

    defaults = ENVIRONMENT_ROLES.get(
        environment,
        ("college_student", "student")
    )

    results = {}

    for index, speaker in enumerate(speakers):

        speaker_id = speaker["id"]
        name = speaker.get("name", "")

        explicit = find_role(name)

        if explicit:
            role = explicit
            source = "speaker_name"
        else:
            role = defaults[index % len(defaults)]
            source = "environment"

        results[speaker_id] = {
            "role": role,
            "source": source,
            "character_id": role + "_01"
        }

    return results
