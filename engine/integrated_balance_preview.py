import bpy
import sys
import os
import math

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

from multi_character_loader import load_character
from full_body_assembly_engine import assemble_full_body
from body_controller_engine import build_body_controllers
from full_body_standing_engine import FullBodyStandingEngine
from personality_balance_engine import PersonalityBalanceEngine


OUTPUT = ROOT / "outputs" / "dynamic_balance" / "integrated"

OUTPUT.mkdir(parents=True, exist_ok=True)

CHARACTERS = tuple(
    path.stem
    for path in sorted(
        (ROOT / "assets" / "characters" / "templates").glob("*.blend")
    )
)

assert len(CHARACTERS) == 11

FRAMES = 180
FPS = 30


def matrix_error(a, b):

    return max(
        abs(a[r][c] - b[r][c])
        for r in range(4)
        for c in range(4)
    )


def generate(character):

    bpy.ops.wm.read_factory_settings(
        use_empty=True
    )

    scene = bpy.context.scene

    actor = load_character(
        scene, "A", character
    )

    assemble_full_body(scene, actor)

    build_body_controllers(
        scene,
        actor["rig"],
        actor=actor
    )

    standing = FullBodyStandingEngine(actor)

    standing.apply(
        strength=0.85,
        direction=0.0
    )

    engine = PersonalityBalanceEngine(actor)

    root = actor["rig"]["root"]
    pelvis = actor["rig"]["pelvis"]
    torso = actor["rig"]["torso"]

    pelvis_base = pelvis.location.copy()
    torso_base = torso.rotation_euler.copy()

    root_base = root.matrix_world.copy()

    protected = {
        obj.name: (
            obj,
            obj.matrix_world.copy()
        )
        for obj in actor["leg_rig"].controllers.values()
    }

    for side in ("Left", "Right"):

        obj = actor["objects"][
            f"{side}_Advanced_Sole"
        ]

        protected[obj.name] = (
            obj,
            obj.matrix_world.copy()
        )

    scene.frame_start = 1
    scene.frame_end = FRAMES
    scene.render.fps = FPS

    maximum_root_error = 0.0
    maximum_protected_error = 0.0
    maximum_offset = 0.0

    minimum_margin = float("inf")

    stable_frames = 0
    active_frames = 0
    improved_frames = 0

    print("=" * 60)
    print("BALANCE CHARACTER:", character)
    print("PROFILE:", engine.profile)
    print("=" * 60)

    for frame in range(1, FRAMES + 1):

        scene.frame_set(frame)

        t = (frame - 1) / (FRAMES - 1)

        phase = 2.0 * math.pi * t

        lean = math.radians(10.0) * math.sin(phase)

        forward = (
            math.radians(4.0)
            * math.sin(phase * 2.0)
        )

        pelvis.location = pelvis_base.copy()

        torso.rotation_euler = torso_base.copy()

        torso.rotation_euler.y += lean
        torso.rotation_euler.x += forward

        bpy.context.view_layer.update()

        result = engine.apply(
            pelvis_base,
            dt=1.0 / FPS
        )

        before = result["balance"]
        compensation = result["compensation"]

        mass = engine.balance.mass_engine.evaluate()

        after = engine.balance.support_engine.evaluate(
            mass["ground_projection"]
        )

        if after["stable"]:
            stable_frames += 1

        offset = compensation["offset_magnitude"]

        if offset > 1e-6:

            active_frames += 1

            if (
                after["balance_margin"]
                > before["current_margin"] + 1e-6
            ):
                improved_frames += 1

        minimum_margin = min(
            minimum_margin,
            after["balance_margin"]
        )

        maximum_offset = max(
            maximum_offset,
            offset
        )

        maximum_root_error = max(
            maximum_root_error,
            matrix_error(
                root.matrix_world,
                root_base
            )
        )

        for obj, original in protected.values():

            maximum_protected_error = max(
                maximum_protected_error,
                matrix_error(
                    obj.matrix_world,
                    original
                )
            )

        torso.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

        pelvis.keyframe_insert(
            data_path="location",
            frame=frame
        )

    assert stable_frames == FRAMES, (
        f"{character}: unstable animation frames"
    )

    assert math.isfinite(minimum_margin)

    assert minimum_margin >= 0.0

    assert maximum_root_error < 1e-5

    assert maximum_protected_error < 1e-5

    assert maximum_offset <= (
        engine.profile["maximum_offset"] + 1e-6
    )

    for obj in scene.objects:

        if obj.type == "EMPTY":
            obj.hide_set(True)

    for screen in bpy.data.screens:

        for area in screen.areas:

            if area.type == "VIEW_3D":

                area.spaces.active.shading.color_type = (
                    "MATERIAL"
                )

    scene.frame_set(1)

    path = OUTPUT / f"{character}_balance.blend"

    bpy.ops.wm.save_as_mainfile(
        filepath=str(path)
    )

    print("=" * 60)
    print("CHARACTER BALANCE SUMMARY")
    print("=" * 60)

    print("CHARACTER:", character)
    print("FRAMES:", FRAMES)
    print("STABLE_FRAMES:", stable_frames)
    print("ACTIVE_FRAMES:", active_frames)
    print("IMPROVED_FRAMES:", improved_frames)
    print("MINIMUM_MARGIN:", minimum_margin)
    print("MAXIMUM_OFFSET:", maximum_offset)
    print("MAXIMUM_ROOT_ERROR:", maximum_root_error)

    print(
        "MAXIMUM_PROTECTED_ERROR:",
        maximum_protected_error
    )

    print("OUTPUT:", path)

    print("CHARACTER BALANCE PREVIEW SUCCESS")


for character in CHARACTERS:

    generate(character)

print("=" * 60)
print("INTEGRATED BALANCE PREVIEW SUMMARY")
print("=" * 60)

print("CHARACTERS:", len(CHARACTERS))
print("FRAMES_PER_CHARACTER:", FRAMES)
print("TOTAL_FRAMES:", len(CHARACTERS) * FRAMES)
print("INTEGRATED BALANCE PREVIEW SUCCESS")
