from full_body_gesture_coordinator import (
    FullBodyGestureCoordinator
)

from personality_movement_profile_engine import (
    PersonalityMovementProfile
)


class PersonalityGestureCoordinator(
    FullBodyGestureCoordinator
):

    def __init__(
        self,
        character_id,
        personality_movement=False
    ):

        if type(personality_movement) is not bool:

            raise ValueError(
                "Invalid personality movement flag"
            )

        self.character_id = character_id
        self.personality_movement = personality_movement
        self.personality = None

        duration = 0.35

        if personality_movement:

            profile = (
                PersonalityMovementProfile.from_character(
                    character_id
                )
            )

            settings = profile.evaluate()

            self.personality = settings["personality"]

            duration = settings["transition_duration"]

        super().__init__(
            transition_duration=duration
        )

    def statistics(self):

        result = super().statistics()

        result.update({
            "character_id": self.character_id,
            "personality": self.personality,
            "personality_movement":
                self.personality_movement,
            "transition_duration":
                self.transition_duration
        })

        return result
