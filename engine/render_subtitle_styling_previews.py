import json
import hashlib
import subprocess
import time

from pathlib import Path


ROOT = Path(
    "outputs/subtitle_verification/styling_previews"
).resolve()

EPISODE = Path(
    "outputs/episodes/009_repaired"
).resolve()

SOURCE = EPISODE / "renders/raw_video.mp4"

STYLES = (
    "classic",
    "karaoke",
    "speaker",
    "viral",
    "cinematic"
)


def snapshot_episode():

    return {
        str(path.relative_to(EPISODE)):
        hashlib.sha256(path.read_bytes()).hexdigest()

        for path in EPISODE.rglob("*")
        if path.is_file()
    }


def probe_video(path):

    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_streams",
            "-of", "json",
            str(path)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    streams = json.loads(result.stdout)["streams"]

    video = next(
        s for s in streams
        if s["codec_type"] == "video"
    )

    audio = next(
        s for s in streams
        if s["codec_type"] == "audio"
    )

    return {
        "width": video["width"],
        "height": video["height"],
        "fps": video["avg_frame_rate"],
        "frames": int(video["nb_frames"]),
        "video_duration": float(video["duration"]),
        "video_start": float(video["start_time"]),
        "audio_duration": float(audio["duration"]),
        "audio_start": float(audio["start_time"]),
        "audio_codec": audio["codec_name"],
        "sample_rate": audio["sample_rate"],
        "channels": audio["channels"]
    }


def audio_fingerprint(path):

    result = subprocess.run(
        [
            "ffmpeg",
            "-v", "error",
            "-i", str(path),
            "-map", "0:a:0",
            "-c:a", "pcm_s16le",
            "-f", "s16le",
            "-"
        ],
        capture_output=True,
        check=True
    )

    return hashlib.sha256(
        result.stdout
    ).hexdigest()


def render_preview(name):

    subtitle = ROOT / f"{name}.ass"

    if not subtitle.is_file():
        raise FileNotFoundError(subtitle)

    destination = ROOT / f"{name}.mp4"
    temporary = ROOT / f"{name}_temporary.mp4"

    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "warning",
        "-y",
        "-i", str(SOURCE),
        "-map", "0:v:0",
        "-map", "0:a:0",
        "-vf", f"ass={name}.ass",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-threads", "8",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(temporary)
    ]

    started = time.perf_counter()

    subprocess.run(
        command,
        cwd=ROOT,
        check=True
    )

    properties = probe_video(temporary)

    if properties != source_properties:
        raise RuntimeError(
            f"Video properties changed: {properties}"
        )

    if audio_fingerprint(temporary) != source_audio:
        raise RuntimeError("Audio fingerprint mismatch")

    temporary.replace(destination)

    return {
        "style": name,
        "file": str(destination),
        "properties": properties,
        "audio_preserved": True,
        "file_size": destination.stat().st_size,
        "render_time": round(
            time.perf_counter() - started, 3
        ),
        "visual_validation_pending": True,
        "production_ready": False,
        "status": "PASSED"
    }


if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

before = snapshot_episode()

source_properties = probe_video(SOURCE)
source_audio = audio_fingerprint(SOURCE)

print("=" * 65)
print("TOONFORGE SUBTITLE PREVIEW RENDERING")
print("=" * 65)

print("SOURCE:", SOURCE)
print("SOURCE_PROPERTIES:", source_properties)
print("SOURCE_AUDIO_SHA256:", source_audio)

reports = []

try:

    for name in STYLES:

        print("=" * 65)
        print("RENDERING:", name)

        report = render_preview(name)

        reports.append(report)

        for key, value in report.items():
            print(key.upper() + ":", value)

finally:

    if before != snapshot_episode():
        raise RuntimeError("Production files modified")

summary = {
    "total_styles": len(STYLES),
    "rendered_styles": len(reports),
    "protected_production_files": len(before),
    "production_files_modified": False,
    "audio_preserved": True,
    "visual_validation_pending": True,
    "production_ready": False,
    "reports": reports,
    "status": "PASSED"
}

report_path = ROOT / "preview_render_report.json"

report_path.write_text(
    json.dumps(summary, indent=4),
    encoding="utf-8"
)

print("=" * 65)
print("TOTAL_STYLES:", len(STYLES))
print("RENDERED_STYLES:", len(reports))
print("PROTECTED_PRODUCTION_FILES:", len(before))
print("PRODUCTION_FILES_MODIFIED: False")
print("AUDIO_PRESERVED: True")
print("VISUAL_VALIDATION_PENDING: True")
print("REPORT:", report_path)
print("TOONFORGE PREVIEW RENDERING SUCCESS")
