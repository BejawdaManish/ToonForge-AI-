
import bpy
import sys
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))

from universal_controller_engine import build_controllers

from universal_facial_engine import (
    build_face,
    configure_camera,
    smoothstep
)

from universal_lipsync_engine import (
    build_mouth,
    apply_mouth,
    world_dimensions,
    geometry_center
)

ASSETS = ROOT / "assets/characters/templates"
OUTPUT = ROOT / "outputs/mouth_shapes"

FPS = 30

# =====================================
# RHUBARB MOUTH SHAPE LIBRARY
# =====================================

SHAPES = {
    "X": (0.80, 0.10),
    "A": (0.85, 0.045),
    "B": (1.00, 0.24),
    "C": (1.05, 0.85),
    "D": (0.95, 1.65),
    "E": (0.68, 1.05),
    "F": (0.40, 0.65),
    "G": (0.85, 0.20),
    "H": (0.80, 0.75)
}

DESCRIPTIONS = {
    "X": "Rest",
    "A": "Closed lips",
    "B": "Slightly open",
    "C": "Medium open",
    "D": "Wide open",
    "E": "Rounded",
    "F": "Puckered",
    "G": "F and V sounds",
    "H": "L sound"
}


# =====================================
# SHAPE APPLICATION
# =====================================

def get_shape(shape):

    return SHAPES.get(
        str(shape).upper(),
        SHAPES["X"]
    )


def apply_shape(mouth_rig, shape):

    width, opening = get_shape(shape)

    apply_mouth(
        mouth_rig,
        width,
        opening
    )


# =====================================
# SMOOTH TRANSITIONS
# =====================================

def blend_shapes(first, second, progress):

    a = get_shape(first)
    b = get_shape(second)

    weight = smoothstep(progress)

    return tuple(
        x + (y - x) * weight
        for x, y in zip(a, b)
    )


def apply_transition(
    mouth_rig,
    first,
    second,
    progress
):

    width, opening = blend_shapes(
        first,
        second,
        progress
    )

    apply_mouth(
        mouth_rig,
        width,
        opening
    )


# =====================================
# AUTOMATED SHAPE TESTS
# =====================================

def verify_shapes(mouth_rig):

    mouth = mouth_rig["mouth"]

    apply_mouth(mouth_rig)

    base = world_dimensions(mouth)
    center = geometry_center(mouth)

    for shape, (width, opening) in SHAPES.items():

        apply_shape(mouth_rig, shape)

        dimensions = world_dimensions(mouth)

        if abs(
            dimensions.x - base.x * width
        ) > 0.0001:

            raise RuntimeError(
                f"Width failed: {shape}"
            )

        if abs(
            dimensions.z - base.z * opening
        ) > 0.0001:

            raise RuntimeError(
                f"Opening failed: {shape}"
            )

        if (
            geometry_center(mouth) - center
        ).length > 0.0001:

            raise RuntimeError(
                f"Pivot drift: {shape}"
            )

        print(
            "SHAPE PASSED:",
            shape,
            "|",
            DESCRIPTIONS[shape]
        )

    transitions = 0

    for first in SHAPES:

        for second in SHAPES:

            for progress in (0, 0.5, 1):

                apply_transition(
                    mouth_rig,
                    first,
                    second,
                    progress
                )

                expected = blend_shapes(
                    first,
                    second,
                    progress
                )

                dimensions = world_dimensions(mouth)

                if abs(
                    dimensions.x - base.x * expected[0]
                ) > 0.0001:

                    raise RuntimeError(
                        "Transition width failed"
                    )

                if abs(
                    dimensions.z - base.z * expected[1]
                ) > 0.0001:

                    raise RuntimeError(
                        "Transition opening failed"
                    )

            transitions += 1

    if get_shape("UNKNOWN") != SHAPES["X"]:

        raise RuntimeError("Fallback failed")

    apply_shape(mouth_rig, "X")

    print("SHAPES PASSED:", len(SHAPES))
    print("TRANSITIONS PASSED:", transitions)
    print("REST FALLBACK: PASSED")
    print("MOUTH SHAPE COMPATIBILITY: PASSED")


# =====================================
# SHAPE DEMONSTRATION
# =====================================

def create_demo(scene, mouth_rig):

    sequence = list(SHAPES) + ["X"]

    frames_per_shape = 30

    total = len(sequence) * frames_per_shape

    scene.frame_start = 1
    scene.frame_end = total

    scene.render.fps = FPS
    scene.render.fps_base = 1

    controller = mouth_rig["controller"]

    scene.timeline_markers.clear()

    for index, shape in enumerate(sequence):

        scene.timeline_markers.new(
            f"{shape} - {DESCRIPTIONS[shape]}",
            frame=index * frames_per_shape + 1
        )

    for frame in range(1, total + 1):

        index = (frame - 1) // frames_per_shape

        local = (frame - 1) % frames_per_shape

        current = sequence[index]

        previous = (
            sequence[index - 1]
            if index > 0 else "X"
        )

        progress = min(1.0, local / 5)

        apply_transition(
            mouth_rig,
            previous,
            current,
            progress
        )

        controller.keyframe_insert(
            data_path="scale",
            frame=frame
        )

    scene.frame_set(1)

    print("DEMO FRAMES:", total)
    print("DEMO DURATION:", total / FPS)


# =====================================
# CHARACTER PROCESSING
# =====================================

def process_character(path, args):

    bpy.ops.wm.open_mainfile(
        filepath=str(path)
    )

    scene = bpy.context.scene

    scene.frame_set(scene.frame_start)

    rig = build_controllers(scene)

    build_face(scene, rig)

    mouth_rig = build_mouth(scene, rig)

    verify_shapes(mouth_rig)

    if args.demo:

        create_demo(scene, mouth_rig)

        configure_camera(scene)

        OUTPUT.mkdir(
            parents=True,
            exist_ok=True
        )

        destination = OUTPUT / (
            f"{path.stem}_shapes_demo.blend"
        )

        bpy.context.preferences.filepaths.save_version = 0

        bpy.ops.wm.save_as_mainfile(
            filepath=str(destination)
        )

        print("SAVED:", destination)


# =====================================
# COMMAND LINE
# =====================================

def main():

    parser = argparse.ArgumentParser()

    group = parser.add_mutually_exclusive_group(
        required=True
    )

    group.add_argument("--character")
    group.add_argument("--all", action="store_true")

    parser.add_argument(
        "--demo",
        action="store_true"
    )

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    paths = sorted(ASSETS.glob("*.blend"))

    if args.character:

        paths = [
            path for path in paths
            if path.stem == args.character
        ]

    if not paths:

        raise RuntimeError("No matching characters")

    passed = 0
    failed = 0

    for path in paths:

        print("\n" + "=" * 60)
        print("CHARACTER:", path.stem)
        print("=" * 60)

        try:

            process_character(path, args)

            passed += 1

        except Exception as error:

            failed += 1

            print("FAILED:", error)

    print("\n" + "=" * 60)
    print("TOONFORGE MOUTH SHAPE SUMMARY")
    print("=" * 60)

    print("TOTAL CHARACTERS:", len(paths))
    print("PASSED:", passed)
    print("FAILED:", failed)

    if failed:

        raise RuntimeError(
            "Mouth shape compatibility failed"
        )

    print("TOTAL SHAPES TESTED:", passed * 9)
    print("TOTAL TRANSITIONS TESTED:", passed * 81)

    print("TOONFORGE MOUTH SHAPE SUCCESS")


if __name__ == "__main__":

    main()
