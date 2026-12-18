import sys
import json
import time
import subprocess
import re
import shutil

from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "engine"

BLENDER = Path(
    r"C:\Program Files\Blender Foundation"
    r"\Blender 4.5\blender.exe"
)

OUTPUT = ROOT / "outputs/master_regression"
OUTPUT.mkdir(parents=True, exist_ok=True)

SUITES = {
    "01_universal_compatibility": [
        ("test_unified_integration_regression.py", "python"),
        ("test_universal_multi_character.py", "blender"),
        ("test_facial_compatibility.py", "blender"),
        ("test_gesture_compatibility.py", "blender"),
    ],

    "02_personality_body_language": [
        ("test_universal_integrated_body_language.py", "blender"),
        ("test_universal_context_transitions.py", "blender"),
        ("test_personality_facial.py", "blender"),
        ("test_personality_head_motion.py", "blender"),
    ],

    "03_gaze_and_listener_reactions": [
        ("test_gaze_regression.py", "python"),
        ("test_listener_context.py", "python"),
        ("test_listener_coordination.py", "blender"),
        ("test_blender_listener_coordination.py", "blender"),
        ("test_multi_character_listeners.py", "blender"),
    ],

    "04_active_speaker_awareness": [
        ("test_active_speaker.py", "python"),
        ("test_speaker_attention.py", "python"),
        ("test_speaker_transitions.py", "python"),
        ("test_attention_stabilization.py", "blender"),
        ("test_multi_character_active_speaker.py", "blender"),
    ],

    "05_body_orientation": [
        ("test_orientation_solver.py", "python"),
        ("test_orientation_transitions.py", "python"),
        ("test_orientation_yaw_stabilization.py", "python"),
        ("test_orientation_overlay.py", "blender"),
        ("test_world_space_orientation.py", "blender"),
        ("test_personality_orientation.py", "blender"),
        ("test_rear_orientation.py", "blender"),
        ("test_universal_character_orientation.py", "blender"),
        ("test_multi_character_orientation.py", "blender"),
    ],

    "06_pelvis_and_weight_shifting": [
        ("test_pelvis_weight_shift.py", "python"),
        ("test_pelvis_calibration.py", "blender"),
        ("test_pelvis_overlay.py", "blender"),
        ("test_personality_pelvis.py", "blender"),
        ("test_multi_character_pelvis.py", "blender"),
    ],

    "07_natural_idle_movement": [
        ("test_idle_motion.py", "python"),
        ("test_idle_calibration.py", "blender"),
        ("test_personality_idle.py", "python"),
        ("test_idle_overlay.py", "blender"),
        ("test_idle_feature_flags.py", "python"),
        ("test_idle_orientation_compatibility.py", "blender"),
        ("test_multi_character_idle.py", "blender"),
        ("test_idle_final_preservation.py", "blender"),
    ],

    "08_full_body_coordination": [
        ("test_rotation_composition.py", "python"),
        ("test_quaternion_composition.py", "blender"),
        ("test_rotation_continuity.py", "blender"),
        ("test_idle_coordination_data.py", "blender"),
        ("test_full_body_coordination.py", "blender"),
        ("test_final_coordination_preservation.py", "blender"),
    ],
}


def run_test(group, filename, runtime):

    script = ENGINE / filename

    log = OUTPUT / f"{script.stem}.log"

    started = time.perf_counter()

    result = {
        "group": group,
        "test": filename,
        "runtime": runtime,
        "passed": False,
        "return_code": None,
        "errors": [],
        "log": str(log),
    }

    print("\n" + "=" * 60)
    print("RUNNING:", filename, flush=True)

    try:

        if not script.is_file():
            raise FileNotFoundError(script)

        if shutil.disk_usage(ROOT).free < 5 * 1024**3:
            raise RuntimeError("Less than 5 GB free storage")

        if runtime == "blender":

            expression = (
                "import sys, runpy; "
                f"sys.path.insert(0, {str(ENGINE)!r}); "
                f"runpy.run_path({str(script)!r}, "
                "run_name='__main__')"
            )

            command = [
                str(BLENDER),
                "--background",
                "--python-exit-code", "1",
                "--python-expr", expression,
            ]

        else:

            command = [
                sys.executable,
                str(script),
            ]

        with log.open("w", encoding="utf-8") as stream:

            process = subprocess.run(
                command,
                cwd=str(ROOT),
                stdout=stream,
                stderr=subprocess.STDOUT,
                timeout=1800,
            )

        result["return_code"] = process.returncode

        content = log.read_text(
            encoding="utf-8",
            errors="replace",
        )

        if process.returncode != 0:
            result["errors"].append("Nonzero exit code")

        if "Traceback (most recent call last)" in content:
            result["errors"].append("Python traceback detected")

        if re.search(
            r"^\s*(?:FAILED|FAILED_SUITES|FAILED_TESTS)"
            r"\s*:\s*[1-9]\d*",
            content,
            re.MULTILINE,
        ):
            result["errors"].append("Reported validation failures")

        result["passed"] = not result["errors"]

    except subprocess.TimeoutExpired:

        result["errors"].append("Execution timeout")

    except Exception as error:

        result["errors"].append(repr(error))

    result["execution_time"] = round(
        time.perf_counter() - started, 3
    )

    print(
        "STATUS:",
        "PASSED" if result["passed"] else "FAILED",
    )

    print("TIME:", result["execution_time"])
    print("LOG:", log)

    if result["errors"]:

        print("ERRORS:", result["errors"])

        if log.exists():
            print(
                log.read_text(
                    encoding="utf-8",
                    errors="replace",
                )[-3000:]
            )

    return result


def main():

    if not BLENDER.is_file():
        raise FileNotFoundError(BLENDER)

    started = time.perf_counter()

    results = []
    group_results = []

    for group, tests in SUITES.items():

        print("\n" + "#" * 60)
        print("SUITE:", group.upper())
        print("#" * 60, flush=True)

        current = []

        for filename, runtime in tests:

            result = run_test(
                group, filename, runtime
            )

            current.append(result)
            results.append(result)

        passed = sum(
            item["passed"] for item in current
        )

        group_results.append({
            "group": group,
            "total_tests": len(current),
            "passed_tests": passed,
            "failed_tests": len(current) - passed,
            "passed": passed == len(current),
        })

    passed_tests = sum(
        item["passed"] for item in results
    )

    passed_suites = sum(
        item["passed"] for item in group_results
    )

    summary = {
        "timestamp": datetime.now().isoformat(),
        "total_suites": len(SUITES),
        "passed_suites": passed_suites,
        "failed_suites": len(SUITES) - passed_suites,
        "total_tests": len(results),
        "passed_tests": passed_tests,
        "failed_tests": len(results) - passed_tests,
        "execution_time": round(
            time.perf_counter() - started, 3
        ),
    }

    report = OUTPUT / "master_animation_regression_report.json"

    report.write_text(
        json.dumps({
            "summary": summary,
            "groups": group_results,
            "results": results,
        }, indent=4),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("MASTER ANIMATION REGRESSION SUMMARY")
    print("=" * 60)

    for key, value in summary.items():
        print(key.upper(), ":", value)

    print("\nSUITE RESULTS")

    for group in group_results:

        print(
            group["group"],
            f'{group["passed_tests"]}/{group["total_tests"]}',
            "PASSED" if group["passed"] else "FAILED",
        )

    print("\nREPORT:", report)

    if summary["failed_tests"]:
        raise SystemExit(
            "TOONFORGE MASTER REGRESSION FAILED"
        )

    print("TOONFORGE MASTER REGRESSION SUCCESS")


if __name__ == "__main__":
    main()
