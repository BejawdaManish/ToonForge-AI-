import json
import time
import shutil
import argparse
import tempfile

from pathlib import Path
from unittest.mock import patch

from production_config import ProductionConfig

from production_recovery_engine import (
    STAGES,
    verify_stage,
    inspect_production,
    fingerprint
)

from production_checkpoint_engine import (
    load_checkpoint,
    find_recovery_stage,
    stage_fingerprints,
    stage_outputs,
    save_checkpoint,
    run_pipeline
)


def run_regression(config):

    started = time.perf_counter()

    config.prepare()

    results = []

    def test(name, function):

        try:

            function()

            results.append({
                "name": name,
                "passed": True
            })

            print("PASS:", name)

        except Exception as error:

            results.append({
                "name": name,
                "passed": False,
                "error": str(error)
            })

            print("FAIL:", name)
            print("REASON:", error)

    def require(condition, message):

        if not condition:
            raise AssertionError(message)

    checkpoint = load_checkpoint(config)

    original_checkpoint = fingerprint(
        config.reports / "checkpoint.json"
    )

    original_artifacts = {
        stage: stage_fingerprints(config, stage)
        for stage in STAGES
    }

    print("=" * 60)
    print("TOONFORGE PRODUCTION REGRESSION")
    print("=" * 60)

    print("EPISODE:", config.episode_id)

    # SUITE 1: Production stage validation

    print("\nSUITE 1: PRODUCTION STAGES")

    for stage in STAGES:

        test(
            f"Stage validation: {stage}",
            lambda s=stage: verify_stage(config, s)
        )

    # SUITE 2: Failure detection

    print("\nSUITE 2: FAILURE DETECTION")

    def test_failure(stage):

        report = inspect_production(
            config,
            simulate_failure=stage
        )

        index = STAGES.index(stage)

        require(
            report["recovery_stage"] == stage,
            "Incorrect failure detection"
        )

        require(
            report["status"] == "RECOVERY_REQUIRED",
            "Incorrect recovery status"
        )

        require(
            report["summary"]["passed"] == index,
            "Incorrect passed stage count"
        )

        require(
            report["summary"]["failed"] == 1,
            "Incorrect failure count"
        )

        require(
            report["summary"]["blocked"]
            == len(STAGES) - index - 1,
            "Incorrect blocked stage count"
        )

        require(
            report["recovery_plan"]
            == list(STAGES[index:]),
            "Incorrect recovery plan"
        )

    for stage in STAGES:

        test(
            f"Failure detection: {stage}",
            lambda s=stage: test_failure(s)
        )

    # SUITE 3: Checkpoint verification

    print("\nSUITE 3: CHECKPOINT VERIFICATION")

    def test_checkpoint():

        require(
            checkpoint["status"] == "COMPLETED",
            "Checkpoint incomplete"
        )

        require(
            checkpoint["current_stage"] is None,
            "Unexpected active stage"
        )

        require(
            find_recovery_stage(config, checkpoint)
            is None,
            "Unexpected recovery requirement"
        )

    test(
        "Completed checkpoint validation",
        test_checkpoint
    )

    def test_stage_hashes(stage):

        record = checkpoint["stages"][stage]

        require(
            record["status"] == "COMPLETED",
            "Stage incomplete"
        )

        require(
            record["fingerprints"]
            == stage_fingerprints(config, stage),
            "Artifact fingerprint mismatch"
        )

    for stage in STAGES:

        test(
            f"Checkpoint fingerprints: {stage}",
            lambda s=stage: test_stage_hashes(s)
        )

    # SUITE 4: Interrupted execution simulation

    print("\nSUITE 4: INTERRUPTION RECOVERY")

    def test_interruption(stage):

        simulated = json.loads(
            json.dumps(checkpoint)
        )

        simulated["status"] = "RUNNING"
        simulated["current_stage"] = stage

        simulated["stages"][stage]["status"] = (
            "RUNNING"
        )

        detected = find_recovery_stage(
            config,
            simulated
        )

        require(
            detected == stage,
            "Incorrect interruption recovery stage"
        )

    for stage in STAGES:

        test(
            f"Interrupted stage: {stage}",
            lambda s=stage: test_interruption(s)
        )

    # SUITE 5: Artifact change detection

    print("\nSUITE 5: ARTIFACT CHANGE DETECTION")

    def test_artifact_change(stage):

        simulated = json.loads(
            json.dumps(checkpoint)
        )

        hashes = simulated["stages"][stage][
            "fingerprints"
        ]

        first_key = next(iter(hashes))

        hashes[first_key] = "INVALID_FINGERPRINT"

        detected = find_recovery_stage(
            config,
            simulated
        )

        require(
            detected == stage,
            "Artifact change not detected"
        )

    for stage in STAGES:

        test(
            f"Artifact change: {stage}",
            lambda s=stage: test_artifact_change(s)
        )

    # SUITE 6: Missing and empty artifact detection

    print("\nSUITE 6: ARTIFACT VALIDATION")

    def test_missing_artifact():

        from production_recovery_engine import (
            verify_file
        )

        with tempfile.TemporaryDirectory() as folder:

            missing = Path(folder) / "missing.mp4"

            try:
                verify_file(missing)

            except RuntimeError:
                return

            raise AssertionError(
                "Missing artifact accepted"
            )

    def test_empty_artifact():

        from production_recovery_engine import (
            verify_file
        )

        with tempfile.TemporaryDirectory() as folder:

            empty = Path(folder) / "empty.mp4"

            empty.touch()

            try:
                verify_file(empty)

            except RuntimeError:
                return

            raise AssertionError(
                "Empty artifact accepted"
            )

    test(
        "Missing artifact rejection",
        test_missing_artifact
    )

    test(
        "Empty artifact rejection",
        test_empty_artifact
    )

    # SUITE 7: Resume and dry-run safety

    print("\nSUITE 7: EXECUTION SAFETY")

    def test_resume():

        with patch(
            "production_checkpoint_engine.subprocess.run"
        ) as mocked:

            result = run_pipeline(config)

            require(
                not mocked.called,
                "Completed pipeline regenerated"
            )

            require(
                result["status"] == "COMPLETED",
                "Incorrect resume status"
            )

    test(
        "Healthy pipeline skips regeneration",
        test_resume
    )

    def test_dry_run(stage):

        with patch(
            "production_checkpoint_engine.subprocess.run"
        ) as mocked:

            run_pipeline(
                config,
                from_stage=stage,
                dry_run=True
            )

            require(
                not mocked.called,
                "Dry run executed a subprocess"
            )

    for stage in STAGES:

        test(
            f"Dry-run safety: {stage}",
            lambda s=stage: test_dry_run(s)
        )

    # SUITE 8: Final production integrity

    print("\nSUITE 8: PRODUCTION INTEGRITY")

    def test_original_artifacts():

        for stage in STAGES:

            require(
                stage_fingerprints(config, stage)
                == original_artifacts[stage],
                f"Production artifact changed: {stage}"
            )

    test(
        "Original production artifacts preserved",
        test_original_artifacts
    )

    def test_original_checkpoint():

        require(
            fingerprint(
                config.reports / "checkpoint.json"
            ) == original_checkpoint,
            "Original checkpoint changed"
        )

    test(
        "Original checkpoint preserved",
        test_original_checkpoint
    )

    def test_final_health():

        report = inspect_production(config)

        require(
            report["status"] == "HEALTHY",
            "Production unhealthy after regression"
        )

        require(
            report["summary"]["passed"] == len(STAGES),
            "Production stage validation failed"
        )

    test(
        "Final production health",
        test_final_health
    )

    # Final regression report

    failed = [
        item for item in results
        if not item["passed"]
    ]

    total = len(results)

    passed = total - len(failed)

    report = {
        "episode": config.episode_id,
        "status": (
            "PASSED"
            if not failed
            else "FAILED"
        ),
        "summary": {
            "total_suites": 8,
            "total_tests": total,
            "passed": passed,
            "failed": len(failed),
            "success_rate": round(
                passed / total * 100,
                2
            ),
            "execution_time": round(
                time.perf_counter() - started,
                3
            )
        },
        "results": results,
        "failed_tests": failed
    }

    destination = (
        config.reports /
        "production_regression_report.json"
    )

    temporary = destination.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(destination)

    print("\n" + "=" * 60)
    print("PRODUCTION REGRESSION SUMMARY")
    print("=" * 60)

    for key, value in report["summary"].items():

        print(key.upper(), ":", value)

    print("STATUS:", report["status"])
    print("REPORT:", destination)

    if failed:

        raise RuntimeError(
            "Production regression failed"
        )

    print("TOONFORGE PRODUCTION REGRESSION SUCCESS")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    args = parser.parse_args()

    config = ProductionConfig(
        episode_id=args.episode,
        language="en"
    )

    run_regression(config)


if __name__ == "__main__":
    main()