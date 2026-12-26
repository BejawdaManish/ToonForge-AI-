class ExpressiveHandPoseEngine:

    POSES = {
        "explaining": {
            "Index": (8, 12, 5),
            "Middle": (12, 16, 8),
            "Ring": (18, 24, 12),
            "Pinky": (24, 30, 16),
            "Thumb": (6, 12)
        },
        "conversational": {
            "Index": (15, 20, 10),
            "Middle": (18, 24, 12),
            "Ring": (24, 30, 16),
            "Pinky": (30, 36, 20),
            "Thumb": (12, 16)
        },
        "emphatic": {
            "Index": (25, 35, 18),
            "Middle": (30, 40, 22),
            "Ring": (35, 45, 25),
            "Pinky": (40, 50, 28),
            "Thumb": (18, 24)
        },
        "defensive": {
            "Index": (2, 4, 2),
            "Middle": (3, 5, 2),
            "Ring": (5, 7, 3),
            "Pinky": (8, 10, 5),
            "Thumb": (3, 5)
        },
        "apologetic": {
            "Index": (18, 24, 12),
            "Middle": (22, 28, 15),
            "Ring": (26, 32, 18),
            "Pinky": (30, 38, 22),
            "Thumb": (15, 20)
        },
        "appreciation": {
            "Index": (10, 14, 7),
            "Middle": (14, 18, 9),
            "Ring": (18, 22, 12),
            "Pinky": (24, 28, 16),
            "Thumb": (8, 12)
        },
        "shrug": {
            "Index": (5, 8, 4),
            "Middle": (8, 12, 6),
            "Ring": (12, 16, 8),
            "Pinky": (18, 22, 12),
            "Thumb": (5, 8)
        },
        "wave": {
            "Index": (3, 5, 2),
            "Middle": (5, 7, 3),
            "Ring": (7, 10, 5),
            "Pinky": (10, 14, 7),
            "Thumb": (5, 8)
        }
    }

    ALIASES = {
        "goodbye_wave": "wave"
    }

    PROTECTED = {
        "pointing",
        "fist",
        "affirmative",
        "celebration"
    }

    @classmethod
    def resolve(cls, gesture, fallback):

        if gesture in cls.PROTECTED:
            return dict(fallback)

        name = cls.ALIASES.get(gesture, gesture)

        return dict(
            cls.POSES.get(name, fallback)
        )

    @classmethod
    def statistics(cls):

        return {
            "expressive_poses": len(cls.POSES),
            "protected_gestures": len(cls.PROTECTED),
            "gesture_aliases": len(cls.ALIASES),
            "finger_joints_per_pose": 14
        }
