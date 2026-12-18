
import sys
import json
import time
import subprocess

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "engine"
OUTPUT = ROOT / "outputs/gaze/regression"

BLENDER = Path(
    r"C:\Program Files\Blender Foundation"
    r"\Blender 4.5\blender.exe"
)

SUITES = [
    ("test_gaze_controllers.py", "blender"),
    ("test_world_space_gaze.py", "blender"),
    ("test_adaptive_gaze_limits.py", "blender"),
    ("test_personality_gaze.py", "python"),
    ("test_gaze_transitions.py", "python"),
    ("test_multi_character_gaze.py", "blender")
]


def run_suite(filename, runtime):

    script = ENGINE / filename

    if not script.exists():
        raise FileNotFoundError(script)

    if runtime == "blender":

        command = [
            str(BLENDER),
            "--background",
            "--python-exit-code", "1",
            "--python", str(script)
        ]

    else:

        command = [
            sys.executable,
            str(script)
        ]

    print("\n" + "=" * 60)
    print("RUNNING:", filename)
    print("=" * 60)

    started = time.perf_counter()

    result = subprocess.run(
        command,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    elapsed = time.perf_counter() - started

    log = OUTPUT / f"{script.stem}.log"

    log.write_text(
        result.stdout + "\n" + result.stderr,
        encoding="utf-8"
    )

    passed = result.returncode == 0

    print("STATUS:", "PASSED" if passed else "FAILED")
    print("EXECUTION TIME:", round(elapsed, 3))
    print("LOG:", log)

    if not passed:
        print(result.stdout[-4000:])
        print(result.stderr[-4000:])

    return {
        "suite": filename,
        "runtime": runtime,
        "passed": passed,
        "return_code": result.returncode,
        "execution_time": round(elapsed, 3),
        "log": str(log)
    }


def main():

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    if not BLENDER.exists():
        raise FileNotFoundError(BLENDER)

    started = time.perf_counter()

    results = []

    for filename, runtime in SUITES:

        try:

            results.append(
                run_suite(filename, runtime)
            )

        except Exception as error:

            results.append({
                "suite": filename,
                "passed": False,
                "error": repr(error)
            })

            print("FAILED:", repr(error))

    passed = sum(
        result["passed"]
        for result in results
    )

    failed = len(results) - passed

    summary = {
        "total_suites": len(SUITES),
        "passed_suites": passed,
        "failed_suites": failed,
        "execution_time": round(
            time.perf_counter() - started, 3
        ),
        "results": results
    }

    report = (
        OUTPUT / "universal_gaze_regression_report.json"
    )

    report.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("UNIVERSAL GAZE REGRESSION SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        if key != "results":
            print(key.upper(), ":", value)

    print("REPORT:", report)

    if failed:
        raise RuntimeError(
            "Universal gaze regression failed"
        )

    print(
        "TOONFORGE UNIVERSAL GAZE REGRESSION SUCCESS"
    )


if __name__ == "__main__":
    main()
