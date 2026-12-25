
from locomotion_trajectory_engine import (
    measure_locomotion_trajectories
)

from multi_character_safety_layout import (
    MultiCharacterSafetyLayout
)

from animated_root_translation_engine import (
    resolve_root_x_curve,
    translate_animated_root_x
)


def correct_production_locomotion_spacing(
    scene,
    actors,
    safety_gap=0.25
):

    actors = list(actors)

    trajectories = measure_locomotion_trajectories(
        scene, actors
    )

    order = sorted(
        trajectories,
        key=lambda aid: trajectories[aid][
            scene.frame_start
        ]["root_position"][0]
    )

    engine = MultiCharacterSafetyLayout(
        safety_gap=safety_gap
    )

    layout = engine.calculate(
        trajectories,
        order
    )

    offsets = layout["offsets"]

    translations = []

    # Validate all affected roots before modifying them.

    for actor in actors:

        aid = actor["actor_id"]

        if abs(offsets[aid]) > 1e-12:

            resolve_root_x_curve(
                actor["rig"]["root"]
            )

    applied = []

    try:

        for actor in actors:

            aid = actor["actor_id"]

            result = translate_animated_root_x(
                scene,
                actor["rig"]["root"],
                offsets[aid]
            )

            translations.append(result)

            if result["modified"]:
                applied.append(actor)

        corrected = (
            measure_locomotion_trajectories(
                scene, actors
            )
            if layout["correction_required"]
            else trajectories
        )

        maximum_error = 0.0
        checks = 0

        for aid, frames in trajectories.items():

            for frame, before in frames.items():

                after = corrected[aid][frame]

                for axis in ("x", "y", "z"):

                    delta = (
                        offsets[aid]
                        if axis == "x"
                        else 0.0
                    )

                    for side in ("minimum", "maximum"):

                        key = f"{side}_{axis}"

                        error = abs(
                            after[key]
                            - before[key]
                            - delta
                        )

                        maximum_error = max(
                            maximum_error, error
                        )

                        if error > 0.0001:

                            raise RuntimeError(
                                "Safety translation changed geometry"
                            )

                        checks += 1

                for index in range(3):

                    delta = (
                        offsets[aid]
                        if index == 0
                        else 0.0
                    )

                    error = abs(
                        after["root_position"][index]
                        - before["root_position"][index]
                        - delta
                    )

                    maximum_error = max(
                        maximum_error, error
                    )

                    if error > 0.0001:

                        raise RuntimeError(
                            "Root trajectory preservation failed"
                        )

                    checks += 1

        verification = engine.calculate(
            corrected,
            order
        )

        if verification["correction_required"]:

            raise RuntimeError(
                "Locomotion spacing correction incomplete"
            )

    except Exception:

        for actor in reversed(applied):

            aid = actor["actor_id"]

            translate_animated_root_x(
                scene,
                actor["rig"]["root"],
                -offsets[aid]
            )

        raise

    report = {
        "actors": len(actors),
        "actor_order": order,
        "offsets": offsets,
        "correction_required":
            layout["correction_required"],
        "pair_checks": layout["pair_checks"],
        "preservation_checks": checks,
        "maximum_preservation_error":
            maximum_error,
        "translated_keyframes": sum(
            item["translated_keyframes"]
            for item in translations
        ),
        "translations": translations,
        "safety_gap": safety_gap,
        "failed": 0
    }

    print("=" * 60)
    print("PRODUCTION LOCOMOTION SAFETY SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(key.upper(), ":", value)

    return report
