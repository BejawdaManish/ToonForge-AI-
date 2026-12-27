from detailed_classroom_engine import (
    DetailedClassroomEngine
)

from detailed_residential_engine import (
    DetailedResidentialEngine
)

from detailed_workspace_engine import (
    DetailedWorkspaceEngine
)

from detailed_restaurant_engine import (
    DetailedRestaurantEngine
)

from detailed_outdoor_engine import (
    DetailedOutdoorEngine
)


class UnifiedDetailedEnvironmentEngine:

    PROFILE_VERSION = 1

    BUILDERS = {
        "classroom": DetailedClassroomEngine.build,
        "living_room": DetailedResidentialEngine.living_room,
        "bedroom": DetailedResidentialEngine.bedroom,
        "office": DetailedWorkspaceEngine.office,
        "gaming_room": DetailedWorkspaceEngine.gaming_room,
        "restaurant": DetailedRestaurantEngine.build,
        "street": DetailedOutdoorEngine.street,
        "park": DetailedOutdoorEngine.park
    }

    @classmethod
    def supported_environments(cls):

        return tuple(cls.BUILDERS.keys())

    @classmethod
    def supports(cls, environment):

        return environment in cls.BUILDERS

    @classmethod
    def build(cls, environment):

        if not cls.supports(environment):

            raise ValueError(
                f"Unsupported detailed environment: {environment}"
            )

        summary = cls.BUILDERS[environment]()

        return {
            **summary,
            "environment": environment,
            "detailed_environment": True,
            "profile_version": cls.PROFILE_VERSION
        }
