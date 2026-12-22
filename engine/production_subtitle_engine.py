import json
import math
import time
import shutil
import argparse
from pathlib import Path
from subtitle_report_validator import validate_subtitle_report
from subtitle_text_engine import resolve_subtitle_text, format_subtitle
import subprocess

from production_config import ProductionConfig
from production_story_engine import validate_story


def timestamp(seconds):

    ms = round(seconds * 1000)

    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    seconds, ms = divmod(ms, 1000)

    return (
        f"{hours:02}:{minutes:02}:"
        f"{seconds:02},{ms:03}"
    )


def generate_subtitles(config):

    started = time.perf_counter()

    config.prepare()

    report_path = (
        config.reports / "subtitle_report.json"
    )

    report_path.unlink(missing_ok=True)

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")

    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg or FFprobe missing")

    story = json.loads(
        config.story.read_text(encoding="utf-8-sig")
    )

    validate_story(story, config.language)

    manifest = json.loads(
        (config.audio / "audio_manifest.json").read_text(
            encoding="utf-8-sig"
        )
    )

    timeline = json.loads(
        (config.audio / "timeline.json").read_text(
            encoding="utf-8-sig"
        )
    )

    cues = json.loads(
        (config.audio / "mouth_cues.json").read_text(
            encoding="utf-8-sig"
        )
    )["mouthCues"]

    render_report = json.loads(
        (config.reports / "render_report.json").read_text(
            encoding="utf-8-sig"
        )
    )

    if render_report["episode"] != config.episode_id:
        raise RuntimeError("Episode mismatch")

    if render_report["summary"]["failed"] != 0:
        raise RuntimeError("Render validation failed")

    if len(timeline) != len(story["dialogue"]):
        raise RuntimeError("Dialogue count mismatch")

    if len(timeline) != manifest["total_lines"]:
        raise RuntimeError("Audio dialogue count mismatch")

    source = config.renders / "raw_video.mp4"

    if not source.is_file():
        raise FileNotFoundError(source)

    print("=" * 60)
    print("TOONFORGE MULTILINGUAL SUBTITLE ENGINE")
    print("=" * 60)

    print("EPISODE:", config.episode_id)
    print("TITLE:", story["title"])

    # Stage 1: Generate synchronized subtitles

    subtitles = []
    entries = []

    previous_end = 0

    duration = manifest["duration"]

    for index, line in enumerate(timeline):

        expected = story["dialogue"][index]

        for key in ("speaker", "text", "emotion"):

            if line[key] != expected[key]:
                raise RuntimeError(
                    f"Dialogue mismatch: {index}, {key}"
                )

        active = sorted(
            [
                cue for cue in cues
                if cue["line_index"] == line["index"]
                and cue["speaker"] == line["speaker"]
                and cue["value"] != "X"
            ],
            key=lambda cue: cue["start"]
        )

        if not active:
            raise RuntimeError(
                f"No active mouth cues: {index}"
            )

        start = max(
            line["start"],
            active[0]["start"] - 0.05
        )

        end = min(
            line["end"],
            active[-1]["end"] + 0.10
        )

        if not (
            math.isfinite(start)
            and math.isfinite(end)
        ):
            raise RuntimeError("Invalid subtitle timing")

        if not 0 <= start < end <= duration:
            raise RuntimeError(
                f"Subtitle outside video: {index}"
            )

        start_ms = round(start * 1000)
        end_ms = round(end * 1000)

        if start_ms < previous_end:
            raise RuntimeError("Subtitle overlap")

        if end_ms <= start_ms:
            raise RuntimeError("Empty subtitle duration")

        previous_end = end_ms

        display_text = resolve_subtitle_text(expected, config.language)
        text = format_subtitle(display_text)

        if index == len(timeline) - 1:

            text = (
                '<font color="#FFD54F">'
                + text
                + '</font>'
            )

        subtitles.append(
            f"{index + 1}\n"
            f"{timestamp(start)} --> {timestamp(end)}\n"
            f"{text}\n"
        )

        entries.append({
            "index": index + 1,
            "speaker": line["speaker"],
            "text": line["text"],
            "subtitle_text": display_text,
            "start": start,
            "end": end,
            "duration": round(end - start, 3)
        })

        print(
            "SUBTITLE:", index + 1,
            timestamp(start),
            "-->",
            timestamp(end)
        )

        print("TEXT:", display_text)

    destination = (
        config.subtitles / "conversation.srt"
    )

    destination.write_text(
        "\n".join(subtitles),
        encoding="utf-8"
    )

    print("SUBTITLE GENERATION: PASSED")

    # Stage 2: Burn subtitles into video

    temporary_video = (
        config.renders / "subtitled_video.tmp.mp4"
    )

    output_video = (
        config.renders / "subtitled_video.mp4"
    )

    style = (
        (
            "FontName=Nirmala UI,"
            if config.language == "hi" and not all(
                entry["subtitle_text"].isascii() for entry in entries
            )
            else "FontName=Arial,"
        )
        +
        "FontSize=12,"
        "Bold=1,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,"
        "Outline=1.5,"
        "Shadow=0.8,"
        "Alignment=2,"
        "MarginV=48,"
        "MarginL=15,"
        "MarginR=25,"
        "WrapStyle=0"
    )

    subtitle_filter = (
        "subtitles=conversation.srt:"
        f"force_style='{style}'"
    )


    from production_ass_integration import (
        supports_production_ass,
        prepare_production_ass
    )

    from tempfile import TemporaryDirectory

    ass_used = False

    if supports_production_ass(config, story):

        print("SUBTITLE BACKEND: UNIFIED ASS")

        workspace_root = (
            config.root.parent.parent
            / "subtitle_workspaces"
        )

        workspace_root.mkdir(
            parents=True,
            exist_ok=True
        )

        with TemporaryDirectory(
            prefix="production_ass_",
            dir=workspace_root
        ) as workspace:

            result = prepare_production_ass(
                config,
                story,
                workspace
            )

            if result["validation"]["status"] != "PASSED":
                raise RuntimeError(
                    "ASS validation failed"
                )

            shutil.copy2(
                result["render"]["preview_video"],
                temporary_video
            )

            from subtitle_audio_provenance_engine import (
                audio_sha256
            )

            if audio_sha256(temporary_video) != result[
                "render"
            ]["preview_video_sha256"]:
                raise RuntimeError(
                    "ASS video fingerprint mismatch"
                )

            unified_report = result["report"]

            entries = [
                {
                    "index": entry["index"],
                    "speaker": entry["speaker"],
                    "text": entry["text"],
                    "subtitle_text": entry["subtitle_text"],
                    "start": entry["start"],
                    "end": entry["end"],
                    "duration": round(
                        entry["end"] - entry["start"], 3
                    )
                }
                for entry in unified_report["entries"]
            ]

            validate_subtitle_report(
                story,
                unified_report,
                config.language
            )

            ass_document = Path(
                result["render"]["ass_file"]
            ).read_bytes()

            style = unified_report["style_name"]

            ass_used = True

    else:

        print("SUBTITLE BACKEND: LEGACY SRT")

        print("\nSTAGE 2: BURNING SUBTITLES")

        subprocess.run(
            [
                ffmpeg,
                "-nostdin",
                "-y",
                "-i", str(source.resolve()),
                "-map", "0:v:0",
                "-map", "0:a:0",
                "-vf", subtitle_filter,
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "18",
                "-pix_fmt", "yuv420p",
                "-c:a", "copy",
                "-movflags", "+faststart",
                str(temporary_video.resolve())
            ],
            cwd=str(config.subtitles),
            check=True
        )

    # Stage 3: Validate final encoded video

    print("\nSTAGE 3: VIDEO VALIDATION")

    result = subprocess.run(
        [
            ffprobe,
            "-v", "error",
            "-count_frames",
            "-show_streams",
            "-show_format",
            "-of", "json",
            str(temporary_video)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    metadata = json.loads(result.stdout)

    videos = [
        stream for stream in metadata["streams"]
        if stream["codec_type"] == "video"
    ]

    audios = [
        stream for stream in metadata["streams"]
        if stream["codec_type"] == "audio"
    ]

    if len(videos) != 1 or len(audios) != 1:
        raise RuntimeError("Invalid stream count")

    video = videos[0]
    audio = audios[0]

    frames = int(video["nb_read_frames"])

    if frames != manifest["total_frames"]:
        raise RuntimeError("Frame count mismatch")

    if (
        video["width"],
        video["height"]
    ) != config.resolution:
        raise RuntimeError("Resolution mismatch")

    numerator, denominator = map(
        int,
        video["avg_frame_rate"].split("/")
    )

    fps = numerator / denominator

    if abs(fps - config.fps) > 0.001:
        raise RuntimeError("FPS mismatch")

    actual_duration = float(
        metadata["format"]["duration"]
    )

    audio_duration = float(audio["duration"])

    if abs(actual_duration - duration) > 0.1:
        raise RuntimeError("Video duration mismatch")

    if abs(audio_duration - duration) > 0.1:
        raise RuntimeError("Audio duration mismatch")

    if video["codec_name"] != "h264":
        raise RuntimeError("Invalid video codec")

    if audio["codec_name"] != "aac":
        raise RuntimeError("Invalid audio codec")

    subprocess.run(
        [
            ffmpeg,
            "-nostdin",
            "-v", "error",
            "-xerror",
            "-i", str(temporary_video),
            "-f", "null",
            "-"
        ],
        check=True
    )

    if ass_used:

        ass_destination = (
            config.subtitles / "conversation.ass"
        )

        ass_temporary = ass_destination.with_suffix(
            ".ass.tmp"
        )

        ass_temporary.write_bytes(ass_document)
        ass_temporary.replace(ass_destination)

        updated_subtitles = []

        for entry in entries:

            updated_subtitles.append(
                f'{entry["index"]}\n'
                f'{timestamp(entry["start"])} --> '
                f'{timestamp(entry["end"])}\n'
                f'{format_subtitle(entry["subtitle_text"])}\n'
            )

        srt_temporary = destination.with_suffix(".srt.tmp")

        srt_temporary.write_text(
            "\n".join(updated_subtitles),
            encoding="utf-8"
        )

        srt_temporary.replace(destination)

    temporary_video.replace(output_video)

    # Stage 4: Generate subtitle report

    report = {
        "episode": config.episode_id,
        "title": story["title"],
        "language": config.language,
        "summary": {
            "subtitles": len(entries),
            "timing_checks": len(entries),
            "overlapping_subtitles": 0,
            "frames": frames,
            "fps": fps,
            "resolution": list(config.resolution),
            "duration": actual_duration,
            "audio_duration": audio_duration,
            "video_codec": video["codec_name"],
            "audio_codec": audio["codec_name"],
            "file_size_mb": round(
                output_video.stat().st_size
                / (1024 * 1024),
                2
            ),
            "execution_time": round(
                time.perf_counter() - started,
                3
            ),
            "failed": 0
        },
        "entries": entries,
        "style": style,
        "style_version": "V4-ASS" if ass_used else "V3",
        "subtitle_backend": "ass" if ass_used else "srt",
        "subtitle_script": (
            "roman_hindi" if config.language == "hi" and all(
                entry["subtitle_text"].isascii() for entry in entries
            ) else "original"
        ),
        "punchline_highlight": True,
        "maximum_subtitle_lines": 2,
        "subtitle_file": str(destination),
        "ass_file": str(ass_destination) if ass_used else None,
        "video": str(output_video)
    }

    temporary_report = report_path.with_suffix(".tmp")

    temporary_report.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary_report.replace(report_path)

    print("\n" + "=" * 60)
    print("PRODUCTION SUBTITLE SUMMARY")
    print("=" * 60)

    for key, value in report["summary"].items():

        print(key.upper(), ":", value)

    print("SUBTITLES:", destination)
    print("VIDEO:", output_video)
    print("REPORT:", report_path)

    print("TOONFORGE PRODUCTION SUBTITLE SUCCESS")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    parser.add_argument(
        "--subtitle-style",
        choices=("classic", "karaoke", "speaker", "viral", "cinematic"),
        default="viral"
    )

    args = parser.parse_args()

    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language,
        subtitle_style=args.subtitle_style
    )

    generate_subtitles(config)


if __name__ == "__main__":
    main()