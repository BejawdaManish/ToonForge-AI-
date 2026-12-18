class BodyLanguageEngine:

    REGIONS = (
        "head",
        "arms",
        "torso",
        "pelvis",
        "lower_body"
    )

    @staticmethod
    def classify(name):

        # Support namespaced multi-character geometry.
        name = name.split("__", 1)[-1]

        if (
            name == "Head"
            or name.startswith("Head_")
            or name.startswith("Left_Eye")
            or name.startswith("Right_Eye")
            or name in {
                "Left_Pupil",
                "Right_Pupil",
                "Mouth",
                "Tongue"
            }
        ):
            return "head"

        for side in ("Left", "Right"):

            if name in {
                f"{side}_Upper_Arm",
                f"{side}_Forearm",
                f"{side}_Hand"
            }:
                return "arms"

            if (
                name.startswith(f"{side}_Leg")
                or name.startswith(f"{side}_Shoe")
                or name.startswith(f"{side}_Foot")
            ):
                return "lower_body"

        if name == "Body_Waist":
            return "pelvis"

        if (
            name == "Body"
            or name.startswith("Body_")
            or name == "Neck_Mesh"
        ):
            return "torso"

        return "unknown"

    @classmethod
    def classify_geometry(cls, names):

        groups = {
            region: []
            for region in cls.REGIONS
        }

        groups["unknown"] = []

        for name in names:

            region = cls.classify(name)

            groups[region].append(name)

        return groups
