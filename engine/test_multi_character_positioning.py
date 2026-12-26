import bpy
import sys
import json
import time

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from multi_character_loader import load_character

from multi_character_controller_engine import (
    build_actor_controllers
)

from multi_character_positioning_engine import (
    actor_bounds,
    position_actor,
    align_to_ground,
    arrange_line,
    detect_overlaps
)

OUTPUT = ROOT / "outputs/multi_character"

TOLERANCE = 0.0001

started = time.perf_counter()

bpy.ops.wm.read_factory_settings(use_empty=True)

scene = bpy.context.scene

specifications = [
    ("A", "gamer_01"),
    ("B", "doctor_01"),
    ("C", "student_01"),
    ("D", "gamer_01")
]

actors = []

for actor_id, character_id in specifications:

    actor = load_character(
        scene,
        actor_id,
        character_id
    )

    build_actor_controllers(scene, actor)

    actors.append(actor)

# Verify initial overlap detection.

initial_overlaps = detect_overlaps(actors)

assert len(initial_overlaps) == 6

print("INITIAL OVERLAPS:", initial_overlaps)

# Test automatic layouts with different spacing.

layout_tests = 0
spacing_checks = 0
ground_checks = 0
centering_checks = 0
collision_checks = 0

for gap in (0.3, 0.6, 1.0, 1.5):

    layout = arrange_line(
        actors,
        gap=gap
    )

    bounds = [
        actor_bounds(actor)
        for actor in actors
    ]

    for item in bounds:

        assert abs(
            item["minimum"].z
        ) < TOLERANCE

        ground_checks += 1

    for i in range(len(bounds) - 1):

        actual_gap = (
            bounds[i + 1]["minimum"].x
            - bounds[i]["maximum"].x
        )

        assert abs(
            actual_gap - gap
        ) < TOLERANCE

        spacing_checks += 1

    center = (
        bounds[0]["minimum"].x
        + bounds[-1]["maximum"].x
    ) / 2

    assert abs(center) < TOLERANCE

    centering_checks += 1

    assert not detect_overlaps(actors)

    collision_checks += 6

    layout_tests += 1

    print("LAYOUT PASSED: GAP", gap)

# Test independent custom positioning and rotation.

position_tests = 0
isolation_checks = 0

for actor in actors:

    root = actor["rig"]["root"]

    original_position = root.location.copy()

    original_rotation = root.rotation_euler.copy()

    protected = {
        obj.name: obj.matrix_world.copy()
        for other in actors
        if other != actor
        for obj in other["collection"].objects
    }

    position_actor(
        actor,
        (10, 2, 0),
        yaw=30
    )

    align_to_ground(actor)

    bounds = actor_bounds(actor)

    assert abs(
        bounds["minimum"].z
    ) < TOLERANCE

    ground_checks += 1

    assert abs(
        root.location.x - 10
    ) < TOLERANCE

    for name, matrix in protected.items():

        current = scene.objects[name].matrix_world

        error = max(
            abs(current[r][c] - matrix[r][c])
            for r in range(4)
            for c in range(4)
        )

        assert error < TOLERANCE

        isolation_checks += 1

    root.location = original_position

    root.rotation_euler = original_rotation

    bpy.context.view_layer.update()

    position_tests += 1

    print("CUSTOM POSITION PASSED:", actor["actor_id"])

# Verify conversational placement.

import math

conversational_tests = 0

for count in (2, 3, 4):

    selected = actors[:count]

    arrange_line(
        selected,
        gap=0.6,
        conversational=True,
        inward_yaw=35.0
    )

    center_index = (count - 1) / 2.0

    for index, actor in enumerate(selected):

        expected_yaw = (
            (center_index - index)
            / center_index
            * 35.0
        )

        actual_yaw = math.degrees(
            actor["rig"]["root"].rotation_euler.z
        )

        assert abs(actual_yaw - expected_yaw) < TOLERANCE

        bounds = actor_bounds(actor)

        assert abs(bounds["minimum"].z) < TOLERANCE

    bounds = [actor_bounds(actor) for actor in selected]

    for left, right in zip(bounds, bounds[1:]):

        gap = right["minimum"].x - left["maximum"].x

        assert abs(gap - 0.6) < TOLERANCE

    assert abs(
        (bounds[0]["minimum"].x + bounds[-1]["maximum"].x) / 2
    ) < TOLERANCE

    assert not detect_overlaps(selected)

    conversational_tests += 1

    print("CONVERSATIONAL PLACEMENT PASSED:", count, "ACTORS")

print("CONVERSATIONAL TESTS:", conversational_tests)

# Create final centered layout.

layout = arrange_line(
    actors,
    gap=0.6
)

assert not detect_overlaps(actors)

results = {
    "actors": len(actors),
    "initial_overlaps": len(initial_overlaps),
    "layout_tests": layout_tests,
    "spacing_checks": spacing_checks,
    "ground_checks": ground_checks,
    "centering_checks": centering_checks,
    "collision_checks": collision_checks,
    "custom_position_tests": position_tests,
    "isolation_checks": isolation_checks,
    "final_overlaps": len(detect_overlaps(actors)),
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - started,
        3
    ),
    "layout": layout
}

OUTPUT.mkdir(parents=True, exist_ok=True)

report = OUTPUT / "positioning_report.json"

report.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("MULTI CHARACTER POSITIONING SUMMARY")
print("=" * 60)

for key, value in results.items():

    if key != "layout":

        print(key.upper(), ":", value)

for item in layout:

    print(
        "ACTOR:",
        item["actor_id"],
        "POSITION:",
        item["position"]
    )

print("REPORT:", report)

print("TOONFORGE MULTI CHARACTER POSITIONING SUCCESS")
