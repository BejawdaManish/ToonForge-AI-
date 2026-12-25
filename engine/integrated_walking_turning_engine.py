import math

import bpy
from mathutils import Vector

from walking_turning_coordinator import WalkingTurningCoordinator
from contact_preserving_walking_engine import ContactPreservingWalkingEngine
from production_turning_engine import ProductionTurningEngine

from personality_movement_profile_engine import (
    PersonalityMovementProfile
)


class IntegratedWalkingTurningEngine:

    TOLERANCE = 0.0001

    def __init__(self, actor, instructions, fps=30):

        self.actor = actor
        self.root = actor["rig"]["root"]
        self.fps = fps

        forward = self.root.matrix_world.to_3x3() @ Vector(
            (0.0, -1.0, 0.0)
        )

        heading = math.degrees(
            math.atan2(forward.x, -forward.y)
        )

        self.coordinator = WalkingTurningCoordinator(
            instructions,
            initial_heading=heading
        )

        self.controllers = None
        self.ground_height = None

    def capture(self):

        return {
            obj.name: obj.matrix_basis.copy()
            for obj in self.controllers
        }

    @staticmethod
    def matrix_error(a, b):

        return max(
            abs(a[r][c] - b[r][c])
            for r in range(4)
            for c in range(4)
        )

    def heading(self):

        forward = self.root.matrix_world.to_3x3() @ Vector(
            (0.0, -1.0, 0.0)
        )

        return math.degrees(
            math.atan2(forward.x, -forward.y)
        )

    def animate(self, scene):

        initial = ContactPreservingWalkingEngine(
            self.actor,
            duration=4.0
        )

        self.ground_height = initial.ground_height

        self.controllers = list(initial.controllers)

        head = self.actor["rig"]["head"]

        if head not in self.controllers:
            self.controllers.append(head)

        initial.apply(0.0)

        scene.render.fps = self.fps
        scene.render.fps_base = 1.0
        scene.frame_start = 1

        scene.frame_end = round(
            self.coordinator.duration * self.fps
        ) + 1

        expected = {}

        maximum_target_error = 0.0
        maximum_penetration = 0.0
        maximum_boundary_error = 0.0
        maximum_heading_error = 0.0
        maximum_playback_error = 0.0

        keyframes = 0
        boundary_checks = 0

        walking_distance = 0.0

        for segment in self.coordinator.segments:

            mode = segment["mode"]

            start = round(
                segment["start"] * self.fps
            ) + 1

            end = round(
                segment["end"] * self.fps
            ) + 1

            count = end - start

            if count <= 0:
                raise ValueError("Segment too short")

            baseline = self.capture()

            root_start = self.root.matrix_world.translation.copy()

            engine = None

            if mode == "walk":

                speed_factor = segment["speed_factor"]

                if segment.get("personality_movement", False):

                    profile = PersonalityMovementProfile.from_character(
                        self.actor["character_id"]
                    )

                    speed_factor = profile.walking_speed(
                        speed_factor
                    )

                engine = ContactPreservingWalkingEngine(
                    self.actor,
                    duration=segment["duration"],
                    speed_factor=speed_factor,
                    ground_height=self.ground_height
                )

            elif mode == "turn":

                engine = ProductionTurningEngine(
                    self.actor,
                    angle=segment["angle"],
                    duration=segment["duration"],
                    ground_height=self.ground_height,
                    personality_movement=segment.get(
                        "personality_movement", False
                    )
                )

            print(
                f"SEGMENT {segment['index'] + 1}: "
                f"{mode.upper()} | {start} -> {end}"
            )

            for frame in range(start, end + 1):

                elapsed = (
                    segment["duration"]
                    * (frame - start) / count
                )

                if engine is not None:

                    result = engine.apply(
                        elapsed,
                        dt=1.0 / self.fps
                    )

                    maximum_target_error = max(
                        maximum_target_error,
                        result["maximum_target_error"]
                    )

                    maximum_penetration = max(
                        maximum_penetration,
                        result["maximum_penetration"]
                    )

                else:

                    for obj in self.controllers:

                        obj.matrix_basis = baseline[
                            obj.name
                        ].copy()

                    bpy.context.view_layer.update()

                current = self.capture()

                if frame in expected:

                    error = max(
                        self.matrix_error(
                            current[name],
                            expected[frame][name]
                        )
                        for name in current
                    )

                    maximum_boundary_error = max(
                        maximum_boundary_error,
                        error
                    )

                    if error > self.TOLERANCE:

                        print("BOUNDARY DIAGNOSTICS")
                        print("CHARACTER:", self.actor["character_id"])
                        print("MODE:", mode)
                        print("FRAME:", frame)

                        for name in current:

                            controller_error = self.matrix_error(
                                current[name],
                                expected[frame][name]
                            )

                            if controller_error > 1e-6:

                                print(
                                    "CONTROLLER:", name,
                                    "ERROR:", controller_error
                                )

                                print(
                                    "PREVIOUS LOCATION:",
                                    tuple(expected[frame][name].translation)
                                )

                                print(
                                    "CURRENT LOCATION:",
                                    tuple(current[name].translation)
                                )

                        raise RuntimeError(
                            f"Movement boundary mismatch: "
                            f"frame={frame}, error={error}"
                        )

                    boundary_checks += 1

                for obj in self.controllers:

                    for channel in (
                        "location",
                        "rotation_euler",
                        "scale"
                    ):

                        if not obj.keyframe_insert(
                            data_path=channel,
                            frame=frame
                        ):

                            raise RuntimeError(
                                "Keyframe insertion failed"
                            )

                        keyframes += 1

                expected[frame] = current

            heading_error = abs(
                (
                    self.heading()
                    - segment["end_heading"]
                    + 180.0
                ) % 360.0 - 180.0
            )

            maximum_heading_error = max(
                maximum_heading_error,
                heading_error
            )

            if heading_error > 0.001:
                raise RuntimeError("Segment heading mismatch")

            if mode == "walk":

                walking_distance += (
                    self.root.matrix_world.translation
                    - root_start
                ).length

        assert len(expected) == scene.frame_end

        for frame in range(
            scene.frame_start,
            scene.frame_end + 1
        ):

            scene.frame_set(frame)

            bpy.context.view_layer.update()

            current = self.capture()

            for name, matrix in current.items():

                error = self.matrix_error(
                    matrix,
                    expected[frame][name]
                )

                maximum_playback_error = max(
                    maximum_playback_error,
                    error
                )

                if error > self.TOLERANCE:

                    raise RuntimeError(
                        f"Playback mismatch: "
                        f"{frame}, {name}, {error}"
                    )

        scene.frame_set(1)

        return {
            "character": self.actor["character_id"],
            "segments": len(self.coordinator.segments),
            "duration": self.coordinator.duration,
            "fps": self.fps,
            "frames": scene.frame_end,
            "controllers": len(self.controllers),
            "keyframe_insertions": keyframes,
            "boundary_checks": boundary_checks,
            "walking_distance": walking_distance,
            "final_heading": self.coordinator.final_heading,
            "maximum_target_error": maximum_target_error,
            "maximum_penetration": maximum_penetration,
            "maximum_boundary_error": maximum_boundary_error,
            "maximum_heading_error": maximum_heading_error,
            "maximum_playback_error": maximum_playback_error,
            "failed": 0
        }
