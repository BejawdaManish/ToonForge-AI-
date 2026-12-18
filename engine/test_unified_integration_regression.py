
import json
import subprocess
import time

from pathlib import Path
from datetime import datetime


ROOT = Path(__file__).resolve().parents[1]

BLENDER = Path(
    r"C:\Program Files\Blender Foundation"
    r"\Blender 4.5\blender.exe"
)

OUTPUT = ROOT / "outputs/body_language/integration_regression"

OUTPUT.mkdir(parents=True, exist_ok=True)

SUITES = [
    "test_unified_animation.py",
    "test_unified_personality.py",
    "test_unified_natural.py",
    "test_unified_smooth.py",
    "test_body_controllers.py",
    "test_unified_personality_body_language.py",
    "test_personality_body_language_regression.py",
    "test_integrated_body_language.py",
    "test_integrated_body_language_smoothed.py",
    "test_multi_character_smooth.py",
    "test_multi_character_body_language.py",
    "test_collision_stress.py"
]


def run_suite(filename):

    script = ROOT / "engine" / filename

    log = OUTPUT / f"{script.stem}.log"

    started = time.perf_counter()

    print("\n" + "=" * 60)
    print("RUNNING:", filename)
    print("=" * 60, flush=True)

    if not script.exists():

        return {
            "suite": filename,
            "passed": False,
            "error": "Missing test script"
        }

    command = [
        str(BLENDER),
        "--background",
        "--python-exit-code",
        "1",
        "--python",
        str(script)
    ]

    try:

        with log.open("w", encoding="utf-8") as stream:

            result = subprocess.run(
                command,
                cwd=str(ROOT),
                stdout=stream,
                stderr=subprocess.STDOUT,
                timeout=1800
            )

        duration = round(
            time.perf_counter() - started,
            3
        )

        passed = result.returncode == 0

        print("STATUS:", "PASSED" if passed else "FAILED")
        print("EXECUTION TIME:", duration)
        print("LOG:", log)

        if not passed:

            lines = log.read_text(
                encoding="utf-8",
                errors="replace"
            ).splitlines()

            print("\n".join(lines[-25:]))

        return {
            "suite": filename,
            "passed": passed,
            "return_code": result.returncode,
            "execution_time": duration,
            "log": str(log)
        }

    except subprocess.TimeoutExpired:

        return {
            "suite": filename,
            "passed": False,
            "error": "Execution timeout",
            "log": str(log)
        }


def main():

    if not BLENDER.exists():

        raise FileNotFoundError(BLENDER)

    started = time.perf_counter()

    results = []

    for suite in SUITES:

        results.append(run_suite(suite))

    passed = sum(
        result["passed"]
        for result in results
    )

    failed = len(results) - passed

    summary = {
        "timestamp": datetime.now().isoformat(),
        "total_suites": len(results),
        "passed_suites": passed,
        "failed_suites": failed,
        "execution_time": round(
            time.perf_counter() - started,
            3
        )
    }

    report = OUTPUT / "unified_integration_regression_report.json"

    report.write_text(
        json.dumps({
            "summary": summary,
            "results": results
        }, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("UNIFIED INTEGRATION REGRESSION SUMMARY")
    print("=" * 60)

    for key, value in summary.items():

        print(key.upper(), ":", value)

    print("\nSUITE RESULTS")

    for result in results:

        status = (
            "PASSED"
            if result["passed"]
            else "FAILED"
        )

        print(status, "|", result["suite"])

    print("REPORT:", report)

    if failed:

        raise SystemExit(
            "TOONFORGE INTEGRATION REGRESSION FAILED"
        )

    print("TOONFORGE INTEGRATION REGRESSION SUCCESS")


if __name__ == "__main__":

    main()
