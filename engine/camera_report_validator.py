def validate_camera_report(report):

    version = report.get("camera_version", "V1")

    summary = report["summary"]

    if version in ("V1", "V2", "V3"):

        assert summary["cameras"] == 3, (
            "Legacy camera count mismatch"
        )

        assert summary["total_markers"] == (
            summary["dialogue_cuts"] + 1
        ), "Legacy marker mismatch"

    elif version in ("V4", "V5"):

        assert summary["cameras"] == (13 if version == "V5" else 7), (
            "Cinematic camera count mismatch"
        )

        plan = report["shot_plan"]
        movements = report["motion_plan"]

        assert plan, "Empty cinematic shot plan"

        assert summary["total_markers"] == len(plan)

        assert summary["total_shots"] == len(plan)

        assert summary["dynamic_shots"] == len(movements)

        assert summary["static_shots"] == (
            len(plan) - len(movements)
        )

        assert len(report["cuts"]) == len(plan)

        assert len(report["cameras"]) == (13 if version == "V5" else 7)

        assert plan[0]["shot_type"] == "wide"

        frames = 0

        for index, shot in enumerate(plan):

            duration = (
                shot["end_frame"] - shot["frame"] + 1
            )

            assert duration > 0

            assert duration == shot["duration_frames"]

            if index > 0:

                assert shot["frame"] == (
                    plan[index - 1]["end_frame"] + 1
                )

            assert report["cuts"][index]["frame"] == (
                shot["frame"]
            )

            frames += duration

        assert frames == summary["frame_checks"]

    else:

        raise ValueError(
            f"Unsupported camera version: {version}"
        )

    assert summary["failed"] == 0

    return True
