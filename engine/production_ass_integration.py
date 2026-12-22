from pathlib import Path
from tempfile import TemporaryDirectory

from unified_subtitle_synchronization_engine import (
    synchronize_episode
)

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from subtitle_configuration_binding_engine import (
    bind_subtitle_configuration
)

from protected_subtitle_preview_engine import (
    render_protected_subtitle_preview
)

from subtitle_preview_stream_validator import (
    validate_preview_streams
)

from subtitle_report_validator import (
    validate_subtitle_report
)


def supports_production_ass(config, story):

    return (
        config.language == "hi"
        and config.vertical
        and config.fps == 30
        and all(
            line.get("subtitle_text")
            for line in story["dialogue"]
        )
    )


def prepare_production_ass(config, story, workspace):

    width, height = config.resolution

    print("UNIFIED SUBTITLE SYNCHRONIZATION")

    sync = synchronize_episode(
        config.root,
        language=config.language
    )

    report = build_unified_subtitle_report(
        config.root,
        sync,
        language=config.language,
        style=config.subtitle_style,
        width=width,
        height=height
    )

    validate_subtitle_report(
        story,
        report,
        config.language
    )

    binding = bind_subtitle_configuration(
        config.root,
        sync,
        report,
        language=config.language,
        style=config.subtitle_style,
        width=width,
        height=height
    )

    rendered = render_protected_subtitle_preview(
        config.root,
        sync,
        report,
        binding,
        workspace,
        language=config.language,
        style=config.subtitle_style,
        width=width,
        height=height
    )

    validation = validate_preview_streams(
        source_video=rendered["source_video"],
        preview_video=rendered["preview_video"],
        expected_source_sha256=rendered[
            "source_video_sha256"
        ],
        expected_preview_sha256=rendered[
            "preview_video_sha256"
        ],
        width=width,
        height=height,
        fps=config.fps,
        total_frames=report["summary"]["frames"],
        sample_rate=config.sample_rate
    )

    if validation["status"] != "PASSED":
        raise RuntimeError("ASS stream validation failed")

    return {
        "report": report,
        "render": rendered,
        "validation": validation
    }
