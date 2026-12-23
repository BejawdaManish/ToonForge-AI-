import bpy

from body_profile_engine import resolve_body_profile

from adaptive_torso_fitting_engine import fit_torso

from adaptive_arm_fitting_engine import (
    fit_arm,
    center
)

from multi_character_controller_engine import (
    build_actor_controllers
)

from adaptive_hand_fitting_engine import (
    initialize_actor_hands
)

from leg_controller_engine import (
    initialize_actor_legs
)


def assemble_full_body(scene, actor):

    if actor.get("full_body_assembled"):
        return actor

    character = actor["character_id"]
    objects = actor["objects"]

    profile = resolve_body_profile(character)
    parameters = profile["parameters"]

    required = [
        "Body",
        "Body_Outline",
        "Left_Upper_Arm",
        "Left_Forearm",
        "Left_Hand",
        "Right_Upper_Arm",
        "Right_Forearm",
        "Right_Hand"
    ]

    missing = [
        name for name in required
        if name not in objects
    ]

    if missing:
        raise RuntimeError(
            f"Missing body geometry: {missing}"
        )

    print("=" * 60)
    print("FULL BODY ASSEMBLY:", actor["actor_id"])
    print("CHARACTER:", character)
    print("BODY PROFILE:", profile["name"])
    print("=" * 60)

    print("ASSEMBLY STAGE 1: TORSO")

    for name in ("Body", "Body_Outline"):

        fit_torso(objects[name], parameters)

        objects[name]["advanced_torso"] = True

    print("ASSEMBLY STAGE 2: ARMS")

    for side in ("Left", "Right"):

        upper = objects[f"{side}_Upper_Arm"]
        forearm = objects[f"{side}_Forearm"]
        hand = objects[f"{side}_Hand"]

        elbow_target = center(forearm)
        wrist_target = center(hand)

        fit_arm(
            upper,
            "upper_arm",
            elbow_target,
            parameters["arm_thickness"]
        )

        fit_arm(
            forearm,
            "forearm",
            wrist_target,
            parameters["arm_thickness"]
        )

        upper["advanced_arm"] = True
        forearm["advanced_arm"] = True

    bpy.context.view_layer.update()

    print("ASSEMBLY STAGE 3: BODY CONTROLLERS")

    build_actor_controllers(scene, actor)

    print("ASSEMBLY STAGE 4: HANDS AND FINGERS")

    initialize_actor_hands(scene, actor)

    print("ASSEMBLY STAGE 5: LEGS AND FOOTWEAR")

    initialize_actor_legs(scene, actor)

    footwear = [
        obj for obj in actor["collection"].objects
        if obj.get("advanced_footwear")
    ]

    if len(footwear) != 4:
        raise RuntimeError(
            "Incomplete full body footwear"
        )

    actor["full_body_assembled"] = True
    actor["body_profile"] = profile["name"]

    actor["collection"]["full_body_assembled"] = True
    actor["collection"]["body_profile"] = profile["name"]

    print("TORSO MESHES:", 2)
    print("ARM MESHES:", 4)
    print("HANDS:", len(actor["finger_rigs"]))
    print("FINGER CONTROLLERS:", sum(
        rig.statistics()["controllers"]
        for rig in actor["finger_rigs"].values()
    ))
    print("LEG CONTROLLERS:", len(
        actor["leg_rig"].controllers
    ))
    print("FOOTWEAR MESHES:", len(footwear))

    print("FULL BODY ASSEMBLY SUCCESS:", character)

    return actor
