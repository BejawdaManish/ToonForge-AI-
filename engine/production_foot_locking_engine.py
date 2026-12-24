import bpy
import math

from mathutils import Vector

from ground_detection_engine import GroundDetectionEngine
from foot_contact_engine import FootContactEngine
from foot_locking_engine import FootLockingEngine
from ground_penetration_engine import GroundPenetrationEngine
from ik_pelvis_compensation_engine import IKPelvisCompensationEngine
from center_of_mass_engine import CenterOfMassEngine
from foot_support_engine import FootSupportEngine


TOLERANCE = 0.0001
SIDES = ("Left", "Right")


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


def sole_height(actor, side):

    depsgraph = bpy.context.evaluated_depsgraph_get()

    obj = actor["objects"][
        f"{side}_Advanced_Sole"
    ].evaluated_get(depsgraph)

    return min(
        (obj.matrix_world @ vertex.co).z
        for vertex in obj.data.vertices
    )


def require(condition, message):

    if not condition:
        raise RuntimeError(message)


def animate_production_foot_locking(
    scene,
    actors,
    manifest,
    ground_height=None
):

    require(
        not scene.get("production_foot_locking"),
        "Foot locking already applied"
    )

    actors = list(actors)

    advanced = [
        actor for actor in actors
        if actor.get("full_body_assembled")
    ]

    total = int(manifest["total_frames"])
    fps = float(manifest["fps"])

    require(
        total > 0 and math.isfinite(fps) and fps > 0,
        "Invalid animation timing"
    )

    report = {
        "actors": len(advanced),
        "legacy_actors_skipped": len(actors) - len(advanced),
        "frames": total,
        "actor_frames": 0,
        "contact_checks": 0,
        "lock_checks": 0,
        "lock_acquisitions": 0,
        "lock_releases": 0,
        "stable_frames": 0,
        "corrected_frames": 0,
        "keyframes": 0,
        "protected_checks": 0,
        "playback_checks": 0,
        "maximum_target_error": 0.0,
        "maximum_penetration": 0.0,
        "maximum_length_error": 0.0,
        "maximum_root_error": 0.0,
        "maximum_protected_error": 0.0,
        "maximum_playback_error": 0.0,
        "maximum_pelvis_offset": 0.0,
        "minimum_balance_margin": None,
        "failed": 0
    }

    if not advanced:
        return report

    scene.frame_set(1)
    bpy.context.view_layer.update()

    if ground_height is None:

        ground_height = min(
            sole_height(actor, side)
            for actor in advanced
            for side in SIDES
        )

        report["ground_source"] = "calibrated_flat_plane"

    else:

        report["ground_source"] = "explicit_flat_plane"

    require(
        math.isfinite(ground_height),
        "Invalid ground height"
    )

    report["ground_height"] = ground_height

    ground = GroundDetectionEngine(
        ground_height=ground_height
    )

    engines = {}
    baseline = {}
    expected = {}

    print("FOOT LOCKING: INITIALIZATION")

    for actor in advanced:

        aid = actor["actor_id"]

        pelvis = IKPelvisCompensationEngine(actor)
        contact = FootContactEngine(actor, ground)
        locking = FootLockingEngine(actor)

        penetration = GroundPenetrationEngine(
            actor, ground
        )

        controllers = [
            pelvis.upper_pelvis,
            pelvis.lower_pelvis
        ]

        for joints in pelvis.ik.joints.values():
            controllers.extend(joints.values())

        modified = set(controllers)

        protected = [
            obj for obj in actor["collection"].objects
            if obj not in modified
        ]

        targets = {}

        # Preserve the initial horizontal foot positions.
        # Align both soles to the common ground plane.

        for side in SIDES:

            ankle = pelvis.ik.joints[side]["Ankle"]

            target = ankle.matrix_world.copy()

            target.translation.z += (
                ground_height - sole_height(actor, side)
            )

            targets[side] = target

        engines[aid] = {
            "pelvis": pelvis,
            "contact": contact,
            "locking": locking,
            "penetration": penetration,
            "mass": CenterOfMassEngine(actor),
            "support": FootSupportEngine(actor),
            "controllers": controllers,
            "protected": protected,
            "targets": targets
        }

        print(
            "FOOT LOCKING ACTOR:", aid,
            "CHARACTER:", actor["character_id"]
        )

    print("FOOT LOCKING: BASELINE CAPTURE")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        baseline[frame] = {}

        for actor in advanced:

            aid = actor["actor_id"]
            data = engines[aid]

            baseline[frame][aid] = {
                "pelvis":
                    data["pelvis"].capture_baseline(),

                "controllers": {
                    obj: obj.matrix_basis.copy()
                    for obj in data["controllers"]
                },

                "protected": {
                    obj: obj.matrix_basis.copy()
                    for obj in data["protected"]
                },

                "root":
                    actor["rig"]["root"].matrix_world.copy()
            }

    print("FOOT LOCKING: ANIMATION GENERATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)

        expected[frame] = {}

        for actor in advanced:

            aid = actor["actor_id"]

            data = engines[aid]
            original = baseline[frame][aid]

            pelvis = data["pelvis"]
            locking = data["locking"]

            for obj, matrix in original["controllers"].items():
                obj.matrix_basis = matrix.copy()

            bpy.context.view_layer.update()

            before = {
                side:
                    pelvis.ik.joints[side]["Ankle"]
                    .matrix_world.translation.copy()
                for side in SIDES
            }

            result = pelvis.apply(
                data["targets"],
                original["pelvis"],
                dt=1.0 / fps,
                immediate=True
            )

            require(
                result["all_targets_reached"],
                f"Unreachable foot target: {aid}, frame {frame}"
            )

            report["maximum_pelvis_offset"] = max(
                report["maximum_pelvis_offset"],
                result["offset_magnitude"]
            )

            report["maximum_target_error"] = max(
                report["maximum_target_error"],
                result["maximum_target_error"]
            )

            for leg in result["legs"].values():

                report["maximum_length_error"] = max(
                    report["maximum_length_error"],
                    leg["upper_length_error"],
                    leg["lower_length_error"]
                )

                require(
                    leg["rotation_error"] <= 0.001,
                    "Foot orientation error"
                )

            contacts = data["contact"].evaluate()

            require(
                contacts["contact_count"] == 2,
                f"Ground contact lost: {aid}, frame {frame}"
            )

            locks = locking.evaluate(
                contacts,
                intended_planted={
                    "Left": True,
                    "Right": True
                }
            )

            require(
                locks["locked_count"] == 2,
                f"Foot lock lost: {aid}, frame {frame}"
            )

            ground_result = data["penetration"].evaluate()

            require(
                not ground_result["unsupported_feet"],
                "Unsupported ground"
            )

            depth = ground_result["maximum_penetration"]

            require(
                depth <= TOLERANCE,
                f"Ground penetration: {aid}, frame {frame}"
            )

            report["maximum_penetration"] = max(
                report["maximum_penetration"], depth
            )

            mass = data["mass"].evaluate()

            support = data["support"].evaluate(
                mass["ground_projection"]
            )

            require(
                support["stable"],
                f"Unstable corrected pose: {aid}, frame {frame}"
            )

            margin = support["balance_margin"]

            require(
                math.isfinite(margin),
                "Invalid balance margin"
            )

            if report["minimum_balance_margin"] is None:

                report["minimum_balance_margin"] = margin

            else:

                report["minimum_balance_margin"] = min(
                    report["minimum_balance_margin"],
                    margin
                )

            report["stable_frames"] += 1

            corrected = False

            for side in SIDES:

                ankle = pelvis.ik.joints[side]["Ankle"]

                movement = (
                    ankle.matrix_world.translation
                    - before[side]
                ).length

                if movement > 1e-6:
                    corrected = True

                target = data["targets"][side]

                error = matrix_error(
                    ankle.matrix_world, target
                )

                require(
                    error <= TOLERANCE,
                    f"Foot transform error: {aid}, {side}"
                )

                require(
                    matrix_error(
                        ankle.matrix_world,
                        locking.get_target(side)
                    ) <= TOLERANCE,
                    "Persistent foot lock drift"
                )

                report["lock_checks"] += 1
                report["contact_checks"] += 1

            if corrected:
                report["corrected_frames"] += 1

            root_error = matrix_error(
                actor["rig"]["root"].matrix_world,
                original["root"]
            )

            require(
                root_error <= TOLERANCE,
                "Root transform changed"
            )

            report["maximum_root_error"] = max(
                report["maximum_root_error"],
                root_error
            )

            expected[frame][aid] = {}

            for obj in data["controllers"]:

                for channel in (
                    "location",
                    "rotation_euler",
                    "scale"
                ):

                    require(
                        obj.keyframe_insert(
                            data_path=channel,
                            frame=frame
                        ),
                        "Foot locking keyframe failed"
                    )

                    report["keyframes"] += 1

                expected[frame][aid][obj] = (
                    obj.matrix_basis.copy()
                )

            report["actor_frames"] += 1

        if frame % 60 == 0:

            print(
                "FOOT LOCKING FRAME:",
                frame, "/", total
            )

    print("FOOT LOCKING: PLAYBACK VERIFICATION")

    for frame in range(1, total + 1):

        scene.frame_set(frame)
        bpy.context.view_layer.update()

        for actor in advanced:

            aid = actor["actor_id"]
            data = engines[aid]
            original = baseline[frame][aid]

            for obj, wanted in expected[frame][aid].items():

                error = matrix_error(
                    obj.matrix_basis, wanted
                )

                require(
                    error <= TOLERANCE,
                    f"Playback error: {obj.name}"
                )

                report["maximum_playback_error"] = max(
                    report["maximum_playback_error"],
                    error
                )

                report["playback_checks"] += 1

            for obj, wanted in original["protected"].items():

                error = matrix_error(
                    obj.matrix_basis, wanted
                )

                require(
                    error <= TOLERANCE,
                    f"Protected animation changed: {obj.name}"
                )

                report["maximum_protected_error"] = max(
                    report["maximum_protected_error"],
                    error
                )

                report["protected_checks"] += 1

            require(
                matrix_error(
                    actor["rig"]["root"].matrix_world,
                    original["root"]
                ) <= TOLERANCE,
                "Root playback error"
            )

            for side in SIDES:

                ankle = (
                    data["pelvis"].ik.joints[side]["Ankle"]
                )

                require(
                    matrix_error(
                        ankle.matrix_world,
                        data["targets"][side]
                    ) <= TOLERANCE,
                    "Foot playback drift"
                )

            ground_result = data["penetration"].evaluate()

            require(
                not ground_result["unsupported_feet"],
                "Unsupported playback ground"
            )

            require(
                ground_result["maximum_penetration"]
                <= TOLERANCE,
                "Playback ground penetration"
            )

            mass = data["mass"].evaluate()

            support = data["support"].evaluate(
                mass["ground_projection"]
            )

            require(
                support["stable"],
                "Unstable playback pose"
            )

    report["lock_acquisitions"] = sum(
        data["locking"].acquisitions
        for data in engines.values()
    )

    report["lock_releases"] = sum(
        data["locking"].releases
        for data in engines.values()
    )

    require(
        report["actor_frames"] == total * len(advanced),
        "Incomplete actor frames"
    )

    require(
        report["stable_frames"] == report["actor_frames"],
        "Incomplete stable frames"
    )

    require(
        report["lock_acquisitions"] == len(advanced) * 2,
        "Unexpected lock acquisitions"
    )

    require(
        report["lock_releases"] == 0,
        "Unexpected foot release"
    )

    scene.frame_set(1)
    bpy.context.view_layer.update()

    scene["production_foot_locking"] = True

    print("=" * 60)
    print("PRODUCTION FOOT LOCKING SUMMARY")
    print("=" * 60)

    for key, value in report.items():
        print(f"{key.upper()}: {value}")

    print("PRODUCTION FOOT LOCKING SUCCESS")

    return report
