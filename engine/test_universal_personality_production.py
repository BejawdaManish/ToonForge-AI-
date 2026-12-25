
import sys
import json
import time
import os
import subprocess
import re

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

os.environ["TOONFORGE_ADVANCED_BODY"] = "1"

PAIRS = [
    ("teacher_01", "student_01"),
    ("athlete_01", "doctor_01"),
    ("businessman_01", "gamer_01"),
    ("developer_01", "traveller_01"),
    ("scientist_01", "college_student_01"),
    ("tall_student_01", "teacher_01")
]

source_path = (
    ROOT / "engine" /
    "test_personality_full_movement.py"
)

original = source_path.read_text(
    encoding="utf-8-sig"
)

output = (
    ROOT / "outputs" /
    "universal_personality_production"
)

output.mkdir(parents=True, exist_ok=True)

started = time.perf_counter()

reports = []
failures = []
verified = set()

for index, (first, second) in enumerate(PAIRS, 1):

    name = f"personality_pair_{index:02d}"

    print("=" * 60, flush=True)
    print(f"PAIR {index}/{len(PAIRS)}", flush=True)
    print("ACTOR A:", first, flush=True)
    print("ACTOR B:", second, flush=True)
    print("=" * 60, flush=True)

    replacement = (
        f'characters = [\n'
        f'    ("A", "{first}"),\n'
        f'    ("B", "{second}")\n'
        f']'
    )

    source, count = re.subn(
        r"^characters = \[.*?^\]",
        lambda match: replacement,
        original,
        flags=re.MULTILINE | re.DOTALL
    )

    assert count == 1

    source = source.replace(
        "personality_full_movement",
        name
    )

    temporary = (
        ROOT / "engine" /
        f"_temporary_{name}.py"
    )

    compile(source, str(temporary), "exec")

    temporary.write_text(
        source,
        encoding="utf-8"
    )

    report_path = (
        ROOT / "outputs" / name /
        f"{name}_report.json"
    )

    log_path = output / f"{name}.log"

    pair_started_wall = time.time()
    pair_started = time.perf_counter()

    try:

        with log_path.open(
            "w", encoding="utf-8"
        ) as log:

            result = subprocess.run(
                [
                    "blender",
                    "-b",
                    "--python-exit-code", "1",
                    "--python", str(temporary)
                ],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT
            )

        if result.returncode != 0:
            raise RuntimeError(
                f"Blender exit code: {result.returncode}"
            )

        assert report_path.exists()

        assert report_path.stat().st_mtime >= (
            pair_started_wall
        )

        report = json.loads(
            report_path.read_text(
                encoding="utf-8-sig"
            )
        )

        movement = report["locomotion"]
        spacing = report["final_spacing"]

        assert movement["failed"] == 0
        assert spacing["collision_frames"] == 0
        assert spacing["unsafe_pair_frames"] == 0
        assert movement["maximum_shape_key_error"] <= 0.0001
        assert movement["maximum_playback_error"] <= 0.0001
        assert movement["maximum_protected_error"] <= 0.0001
        assert report["gaze"]["failed"] == 0

        reports.append({
            "pair": index,
            "characters": [first, second],
            "movement": movement,
            "spacing": spacing,
            "execution_time":
                time.perf_counter() - pair_started
        })

        verified.update((first, second))

        print("RESULT: PASSED", flush=True)

    except Exception as exc:

        failures.append({
            "pair": index,
            "characters": [first, second],
            "error": str(exc),
            "log": str(log_path)
        })

        print("RESULT: FAILED", flush=True)
        print("ERROR:", exc, flush=True)
        print("LOG:", log_path, flush=True)

    finally:

        temporary.unlink(missing_ok=True)

summary = {
    "total_pairs": len(PAIRS),
    "passed_pairs": len(reports),
    "failed_pairs": len(failures),
    "unique_characters_verified": len(verified),
    "verified_characters": sorted(verified),
    "total_actor_frames": sum(
        r["movement"]["actor_frames"]
        for r in reports
    ),
    "total_dialogue_guard_checks": sum(
        r["movement"]["dialogue_guard_checks"]
        for r in reports
    ),
    "collision_frames": sum(
        r["spacing"]["collision_frames"]
        for r in reports
    ),
    "unsafe_pair_frames": sum(
        r["spacing"]["unsafe_pair_frames"]
        for r in reports
    ),
    "execution_time":
        time.perf_counter() - started
}

report_path = output / "compatibility_report.json"

report_path.write_text(
    json.dumps({
        "summary": summary,
        "reports": reports,
        "failures": failures
    }, indent=4),
    encoding="utf-8"
)

print("=" * 60)
print("UNIVERSAL PERSONALITY PRODUCTION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", report_path)

assert not failures, failures
assert len(verified) == 11

print("TOONFORGE UNIVERSAL PERSONALITY PRODUCTION SUCCESS")
