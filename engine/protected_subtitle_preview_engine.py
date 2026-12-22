import shutil
import subprocess

from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory

from subtitle_execution_guard import (
    guard_subtitle_execution
)

from unified_ass_adapter_engine import (
    build_unified_ass_document
)

from subtitle_audio_provenance_engine import (
    audio_sha256
)

from subtitle_configuration_binding_engine import (
    build_engine_fingerprints
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


def render_protected_subtitle_preview(
    episode_directory,
    synchronization_report,
    subtitle_report,
    binding,
    output_directory,
    language,
    mode="auto",
    style="karaoke",
    width=720,
    height=1280
):

    episode = Path(episode_directory).resolve()
    destination = Path(output_directory).resolve()

    if destination == episode or episode in destination.parents:
        raise ValueError(
            "Preview output cannot be inside production episode"
        )

    if style not in (
        "classic",
        "karaoke",
        "speaker",
        "viral",
        "cinematic"
    ):
        raise ValueError("Unsupported subtitle style")

    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise RuntimeError("FFmpeg missing")

    source = episode / "renders/raw_video.mp4"

    if not source.is_file():
        raise FileNotFoundError(source)

    before = snapshot_episode(episode)

    original_sync = deepcopy(synchronization_report)
    original_report = deepcopy(subtitle_report)
    original_binding = deepcopy(binding)

    engines_before = build_engine_fingerprints()

    source_hash = audio_sha256(source)

    configuration = {
        "language": language,
        "mode": mode,
        "style": style,
        "width": width,
        "height": height
    }

    try:

        guard = guard_subtitle_execution(
            episode,
            synchronization_report,
            subtitle_report,
            binding,
            **configuration
        )

        if guard["preview_render_allowed"] is not True:
            raise RuntimeError("Preview execution denied")

        if guard["production_execution_allowed"] is not False:
            raise RuntimeError("Unexpected production approval")

        conversion = build_unified_ass_document(
            subtitle_report
        )

        destination.mkdir(
            parents=True,
            exist_ok=True
        )

        with TemporaryDirectory(
            prefix="subtitle_render_",
            dir=destination
        ) as workspace:

            workspace = Path(workspace)

            ass_file = workspace / "preview.ass"
            video_file = workspace / "preview.mp4"

            ass_file.write_text(
                conversion["document"],
                encoding="utf-8-sig",
                newline="\n"
            )

            ass_hash = audio_sha256(ass_file)

            command = [
                ffmpeg,
                "-nostdin",
                "-hide_banner",
                "-v", "error",
                "-xerror",
                "-y",
                "-i", str(source),
                "-map", "0:v:0",
                "-map", "0:a:0",
                "-vf", "ass=preview.ass",
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "18",
                "-pix_fmt", "yuv420p",
                "-c:a", "copy",
                "-movflags", "+faststart",
                str(video_file)
            ]

            print("RENDERING STYLE:", style)

            subprocess.run(
                command,
                cwd=workspace,
                check=True
            )

            if not video_file.is_file():
                raise RuntimeError("Preview video missing")

            if video_file.stat().st_size <= 0:
                raise RuntimeError("Empty preview video")

            if audio_sha256(ass_file) != ass_hash:
                raise RuntimeError(
                    "ASS document changed during rendering"
                )

            if audio_sha256(source) != source_hash:
                raise RuntimeError(
                    "Source video changed during rendering"
                )

            final_guard = guard_subtitle_execution(
                episode,
                synchronization_report,
                subtitle_report,
                binding,
                **configuration
            )

            if final_guard != guard:
                raise RuntimeError(
                    "Execution guard changed during rendering"
                )

            if build_engine_fingerprints() != engines_before:
                raise RuntimeError(
                    "Engine implementation changed"
                )

            if snapshot_episode(episode) != before:
                raise RuntimeError(
                    "Protected production files changed"
                )

            if synchronization_report != original_sync:
                raise RuntimeError("Synchronization modified")

            if subtitle_report != original_report:
                raise RuntimeError("Subtitle report modified")

            if binding != original_binding:
                raise RuntimeError("Binding modified")

            output_ass = destination / f"{style}.ass"
            output_video = destination / f"{style}.mp4"

            if any(
                path.is_symlink()
                for path in (output_ass, output_video)
            ):
                raise RuntimeError("Unsafe output path")

            video_hash = audio_sha256(video_file)

            video_size = video_file.stat().st_size

            ass_file.replace(output_ass)
            video_file.replace(output_video)

        return {
            "schema_version": "1.0",
            "episode": episode.name,
            "style": style,
            "source_video": str(source),
            "source_video_sha256": source_hash,
            "ass_file": str(output_ass),
            "ass_file_sha256": ass_hash,
            "preview_video": str(output_video),
            "preview_video_sha256": video_hash,
            "preview_video_bytes": video_size,
            "guard_sha256": guard["guard_sha256"],
            "total_dialogues": conversion["total_dialogues"],
            "total_segments": conversion["total_segments"],
            "ass_events": conversion["events"],
            "subtitle_frames": conversion["subtitle_frames"],
            "highlighted_frames": conversion[
                "highlighted_frames"
            ],
            "audio_stream_copy_requested": True,
            "guard_revalidated": True,
            "protected_files": len(before),
            "production_files_modified": False,
            "input_reports_preserved": True,
            "preview_rendered": True,
            "stream_validation_completed": False,
            "pixel_validation_completed": False,
            "render_verified": False,
            "production_ready": False,
            "status": "PASSED"
        }

    finally:

        if snapshot_episode(episode) != before:
            raise RuntimeError(
                "Protected production files changed"
            )
