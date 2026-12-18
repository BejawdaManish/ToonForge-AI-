import sys
import json
import time
import subprocess

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "outputs/body_language"
OUTPUT.mkdir(parents=True, exist_ok=True)

BLENDER = Path(
    r"C:\Program Files\Blender Foundation"
    r"\Blender 4.5\blender.exe"
)

if not BLENDER.is_file():
    raise FileNotFoundError(BLENDER)

SUITES = [
    (
        "Personality Architecture",
        "test_personality_body_language.py",
        "python",
        "personality_body_language_report.json",
        "TOONFORGE PERSONALITY BODY LANGUAGE SUCCESS",
        1709
    ),
    (
        "Personality Gesture Styles",
        "test_personality_gesture_style.py",
        "python",
        "personality_gesture_style_report.json",
        "TOONFORGE PERSONALITY GESTURE STYLE SUCCESS",
        250144
    ),
    (
        "Personality Posture",
        "test_personality_posture.py",
        "blender",
        "personality_posture_report.json",
        "TOONFORGE PERSONALITY POSTURE SUCCESS",
        774108
    ),
    (
        "Personality Movement Timing",
        "test_personality_movement_timing.py",
        "python",
        "personality_movement_timing_report.json",
        "TOONFORGE PERSONALITY MOVEMENT TIMING SUCCESS",
        419692
    ),
    (
        "Conversational Body Language",
        "test_conversational_body_language.py",
        "python",
        "conversational_body_language_report.json",
        "TOONFORGE CONVERSATIONAL BODY LANGUAGE SUCCESS",
        1573614
    ),
    (
        "Unified Personality Body Language",
        "test_unified_personality_body_language.py",
        "blender",
        "unified_personality_body_language_report.json",
        "TOONFORGE UNIFIED PERSONALITY BODY LANGUAGE SUCCESS",
        1870797
    )
]

start = time.perf_counter()

results = []

for index, suite in enumerate(SUITES, 1):

    (
        name,
        script,
        runtime,
        report_name,
        marker,
        expected_checks
    ) = suite

    print("\n" + "=" * 60)
    print(f"[{index}/{len(SUITES)}] {name}")
    print("=" * 60, flush=True)

    script_path = ROOT / "engine" / script
    report_path = OUTPUT / report_name

    if runtime == "blender":

        command = [
            str(BLENDER),
            "-b",
            "--python-exit-code",
            "1",
            "--python",
            str(script_path)
        ]

    else:

        command = [
            sys.executable,
            str(script_path)
        ]

    suite_start = time.perf_counter()

    previous_mtime = (
        report_path.stat().st_mtime_ns
        if report_path.exists()
        else None
    )

    process = subprocess.run(
        command,
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    elapsed = round(
        time.perf_counter() - suite_start,
        3
    )

    log_path = (
        OUTPUT / f"{Path(script).stem}_regression.log"
    )

    log_path.write_text(
        process.stdout,
        encoding="utf-8"
    )

    errors = []
    summary = {}

    if process.returncode != 0:
        errors.append("Nonzero process exit code")

    if marker not in process.stdout:
        errors.append("Success marker missing")

    if not report_path.exists():

        errors.append("Report missing")

    else:

        if (
            previous_mtime is not None
            and report_path.stat().st_mtime_ns
            == previous_mtime
        ):
            errors.append("Report was not refreshed")

        try:

            data = json.loads(
                report_path.read_text(
                    encoding="utf-8-sig"
                )
            )

            summary = data["summary"]

            if summary.get("characters") != 11:
                errors.append("Character count mismatch")

            if summary.get("passed") != 11:
                errors.append("Character pass count mismatch")

            if summary.get("failed") != 0:
                errors.append("Reported test failures")

            if (
                summary.get("total_counted_checks")
                != expected_checks
            ):
                errors.append("Validation count changed")

        except (ValueError, KeyError, OSError) as error:

            errors.append(str(error))

    passed = not errors

    result = {
        "suite": name,
        "script": script,
        "status": "passed" if passed else "failed",
        "return_code": process.returncode,
        "expected_checks": expected_checks,
        "actual_checks": summary.get(
            "total_counted_checks", 0
        ),
        "execution_time": elapsed,
        "errors": errors,
        "log": str(log_path)
    }

    results.append(result)

    print("STATUS:", result["status"].upper())
    print("CHECKS:", result["actual_checks"])
    print("TIME:", elapsed, "seconds")

    if errors:

        print("ERRORS:", errors)
        print(process.stdout[-4000:])

    print("LOG:", log_path)


passed_suites = sum(
    result["status"] == "passed"
    for result in results
)

failed_suites = len(results) - passed_suites

total_checks = sum(
    result["actual_checks"]
    for result in results
    if result["status"] == "passed"
)

summary = {
    "total_suites": len(SUITES),
    "passed_suites": passed_suites,
    "failed_suites": failed_suites,
    "characters_per_suite": 11,
    "expected_checks": sum(
        suite[5] for suite in SUITES
    ),
    "total_verified_checks": total_checks,
    "execution_time": round(
        time.perf_counter() - start,
        3
    )
}

path = (
    OUTPUT
    / "personality_body_language_regression_report.json"
)

path.write_text(
    json.dumps({
        "summary": summary,
        "results": results
    }, indent=4),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("PERSONALITY BODY LANGUAGE REGRESSION SUMMARY")
print("=" * 60)

for key, value in summary.items():
    print(key.upper(), ":", value)

print("REPORT:", path)

if failed_suites == 0:

    print(
        "TOONFORGE PERSONALITY BODY LANGUAGE REGRESSION SUCCESS"
    )

else:

    print(
        "TOONFORGE PERSONALITY BODY LANGUAGE REGRESSION FAILED"
    )

    sys.exit(1)
