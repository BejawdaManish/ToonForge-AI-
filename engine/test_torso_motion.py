import math
import json
import time

from pathlib import Path
from torso_motion_engine import TorsoMotionEngine

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

start = time.perf_counter()

engine = TorsoMotionEngine

samples = 0
rotation_checks = 0
neutral_checks = 0
transition_tests = 0
transition_checks = 0

maximum = [0.0, 0.0, 0.0]

for motion in engine.MOTIONS:

    for frame in range(120):

        t = frame / 30.0

        for strength in (0.0, 0.25, 0.5, 0.75, 1.0):

            for speed in (0.7, 1.0, 1.2):

                pose = engine.evaluate(
                    motion,
                    t,
                    strength,
                    speed
                )

                samples += 1

                for axis, value in enumerate(pose):

                    assert math.isfinite(value)

                    degrees = abs(math.degrees(value))

                    assert degrees <= (
                        engine.LIMITS[axis] + 1e-9
                    )

                    maximum[axis] = max(
                        maximum[axis],
                        degrees
                    )

                    rotation_checks += 1

                if strength == 0:

                    assert pose == (0.0, 0.0, 0.0)

                    neutral_checks += 1

    print("MOTION PASSED:", motion)


for outgoing in engine.MOTIONS:

    for incoming in engine.MOTIONS:

        if outgoing == incoming:
            continue

        a = engine.evaluate(outgoing, 1.0)
        b = engine.evaluate(incoming, 1.0)

        for sample in range(101):

            p = sample / 100

            pose = engine.blend(a, b, p)

            for axis, value in enumerate(pose):

                assert math.isfinite(value)

                assert (
                    min(a[axis], b[axis]) - 1e-9
                    <= value
                    <= max(a[axis], b[axis]) + 1e-9
                )

                transition_checks += 1

            if sample == 0:

                assert all(
                    abs(x - y) <= 1e-9
                    for x, y in zip(pose, a)
                )

            if sample == 100:

                assert all(
                    abs(x - y) <= 1e-9
                    for x, y in zip(pose, b)
                )

        transition_tests += 1


summary = {
    "motions": len(engine.MOTIONS),
    "pose_samples": samples,
    "rotation_checks": rotation_checks,
    "neutral_checks": neutral_checks,
    "transition_tests": transition_tests,
    "transition_checks": transition_checks,
    "maximum_rotation_degrees": maximum,
    "failed": 0,
    "execution_time": round(
        time.perf_counter() - start, 3
    )
}

path = OUTPUT / "torso_motion_report.json"

path.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("TORSO MOTION ENGINE SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

print("TOONFORGE TORSO MOTION SUCCESS")
