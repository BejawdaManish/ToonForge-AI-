import json
import math
import shutil
import subprocess

from pathlib import Path
from fractions import Fraction

from subtitle_audio_provenance_engine import (
    audio_sha256
)


def require(condition, message):

    if not condition:
        raise ValueError(message)


def run_command(command):

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True
    )

    return result.stdout


def probe_video(path):

    ffprobe = shutil.which("ffprobe")

    require(ffprobe is not None, "FFprobe missing")

    metadata = json.loads(
        run_command([
            ffprobe,
            "-v", "error",
            "-count_frames",
            "-show_streams",
            "-show_format",
            "-of", "json",
            str(path)
        ])
    )

    streams = metadata["streams"]

    videos = [
        stream for stream in streams
        if stream["codec_type"] == "video"
    ]

    audios = [
        stream for stream in streams
        if stream["codec_type"] == "audio"
    ]

    require(
        len(streams) == 2,
        "Unexpected additional streams"
    )

    require(
        len(videos) == 1 and len(audios) == 1,
        "Invalid video or audio stream count"
    )

    video = videos[0]
    audio = audios[0]

    return {
        "video_codec": video["codec_name"],
        "audio_codec": audio["codec_name"],
        "width": int(video["width"]),
        "height": int(video["height"]),
        "fps": float(Fraction(video["avg_frame_rate"])),
        "nominal_fps": float(
            Fraction(video["r_frame_rate"])
        ),
        "frames": int(video["nb_read_frames"]),
        "pixel_format": video["pix_fmt"],
        "video_duration": float(video["duration"]),
        "audio_duration": float(audio["duration"]),
        "container_duration": float(
            metadata["format"]["duration"]
        ),
        "video_start": float(video["start_time"]),
        "audio_start": float(audio["start_time"]),
        "sample_rate": int(audio["sample_rate"]),
        "channels": int(audio["channels"]),
        "channel_layout": audio.get("channel_layout"),
        "audio_profile": audio.get("profile")
    }


def validate_metadata(
    metadata,
    width,
    height,
    fps,
    total_frames,
    sample_rate
):

    expected_duration = total_frames / fps

    require(
        metadata["video_codec"] == "h264",
        "Invalid video codec"
    )

    require(
        metadata["audio_codec"] == "aac",
        "Invalid audio codec"
    )

    require(
        metadata["pixel_format"] == "yuv420p",
        "Invalid pixel format"
    )

    require(
        (metadata["width"], metadata["height"])
        == (width, height),
        "Resolution mismatch"
    )

    require(
        abs(metadata["fps"] - fps) <= 0.001,
        "Average FPS mismatch"
    )

    require(
        abs(metadata["nominal_fps"] - fps) <= 0.001,
        "Nominal FPS mismatch"
    )

    require(
        metadata["frames"] == total_frames,
        "Frame count mismatch"
    )

    require(
        metadata["sample_rate"] == sample_rate,
        "Audio sample rate mismatch"
    )

    require(
        metadata["channels"] == 1,
        "Audio must be mono"
    )

    for key in (
        "video_duration",
        "audio_duration",
        "container_duration"
    ):

        value = metadata[key]

        require(
            math.isfinite(value),
            f"Invalid duration: {key}"
        )

        require(
            abs(value - expected_duration) <= 0.05,
            f"Duration mismatch: {key}"
        )

    for key in ("video_start", "audio_start"):

        require(
            math.isfinite(metadata[key])
            and abs(metadata[key]) <= 0.001,
            f"Invalid stream start: {key}"
        )

    return True


def audio_packet_identity(path):

    ffprobe = shutil.which("ffprobe")

    require(ffprobe is not None, "FFprobe missing")

    result = json.loads(
        run_command([
            ffprobe,
            "-v", "error",
            "-select_streams", "a:0",
            "-show_packets",
            "-show_data_hash", "sha256",
            "-of", "json",
            str(path)
        ])
    )

    packets = result["packets"]

    require(bool(packets), "Missing audio packets")

    return [
        {
            "pts_time": packet["pts_time"],
            "dts_time": packet["dts_time"],
            "duration_time": packet["duration_time"],
            "size": packet["size"],
            "data_hash": packet["data_hash"],
            "side_data_list": packet.get(
                "side_data_list", []
            )
        }
        for packet in packets
    ]


def decoded_audio_identity(path):

    ffmpeg = shutil.which("ffmpeg")

    require(ffmpeg is not None, "FFmpeg missing")

    return run_command([
        ffmpeg,
        "-nostdin",
        "-v", "error",
        "-xerror",
        "-i", str(path),
        "-map", "0:a:0",
        "-c:a", "pcm_s16le",
        "-f", "hash",
        "-hash", "sha256",
        "-"
    ]).strip()


def video_frame_timestamps(path):

    ffprobe = shutil.which("ffprobe")

    require(ffprobe is not None, "FFprobe missing")

    result = json.loads(
        run_command([
            ffprobe,
            "-v", "error",
            "-select_streams", "v:0",
            "-show_frames",
            "-show_entries",
            "frame=best_effort_timestamp_time",
            "-of", "json",
            str(path)
        ])
    )

    return [
        float(frame["best_effort_timestamp_time"])
        for frame in result["frames"]
    ]


def validate_frame_timestamps(timestamps, fps, total_frames):

    require(
        len(timestamps) == total_frames,
        "Timestamp count mismatch"
    )

    maximum_error = 0.0

    for index, actual in enumerate(timestamps):

        expected = index / fps

        require(
            math.isfinite(actual),
            "Invalid frame timestamp"
        )

        error = abs(actual - expected)

        require(
            error <= 0.0001,
            f"Frame timestamp mismatch: {index}"
        )

        maximum_error = max(
            maximum_error,
            error
        )

    return maximum_error


def validate_full_decode(path):

    ffmpeg = shutil.which("ffmpeg")

    require(ffmpeg is not None, "FFmpeg missing")

    run_command([
        ffmpeg,
        "-nostdin",
        "-v", "error",
        "-xerror",
        "-i", str(path),
        "-map", "0:v:0",
        "-map", "0:a:0",
        "-f", "null",
        "-"
    ])

    return True


def validate_preview_streams(
    source_video,
    preview_video,
    expected_source_sha256,
    expected_preview_sha256,
    width,
    height,
    fps,
    total_frames,
    sample_rate=24000
):

    source = Path(source_video).resolve()
    preview = Path(preview_video).resolve()

    require(source.is_file(), "Source video missing")
    require(preview.is_file(), "Preview video missing")
    require(source != preview, "Source and preview identical path")

    source_hash = audio_sha256(source)
    preview_hash = audio_sha256(preview)

    require(
        source_hash == expected_source_sha256,
        "Source fingerprint mismatch"
    )

    require(
        preview_hash == expected_preview_sha256,
        "Preview fingerprint mismatch"
    )

    source_metadata = probe_video(source)
    preview_metadata = probe_video(preview)

    for metadata in (source_metadata, preview_metadata):

        validate_metadata(
            metadata,
            width,
            height,
            fps,
            total_frames,
            sample_rate
        )

    source_packets = audio_packet_identity(source)
    preview_packets = audio_packet_identity(preview)

    require(
        source_packets == preview_packets,
        "Encoded audio packet identity mismatch"
    )

    source_pcm = decoded_audio_identity(source)
    preview_pcm = decoded_audio_identity(preview)

    require(
        source_pcm.startswith("SHA256="),
        "Invalid decoded audio hash"
    )

    require(
        source_pcm == preview_pcm,
        "Decoded audio identity mismatch"
    )

    source_timestamps = video_frame_timestamps(source)
    preview_timestamps = video_frame_timestamps(preview)

    source_error = validate_frame_timestamps(
        source_timestamps,
        fps,
        total_frames
    )

    preview_error = validate_frame_timestamps(
        preview_timestamps,
        fps,
        total_frames
    )

    require(
        source_timestamps == preview_timestamps,
        "Video frame timing changed"
    )

    validate_full_decode(source)
    validate_full_decode(preview)

    require(
        audio_sha256(source) == source_hash,
        "Source changed during validation"
    )

    require(
        audio_sha256(preview) == preview_hash,
        "Preview changed during validation"
    )

    return {
        "schema_version": "1.0",
        "source_video": str(source),
        "preview_video": str(preview),
        "source_video_sha256": source_hash,
        "preview_video_sha256": preview_hash,
        "metadata": preview_metadata,
        "validated_frames": total_frames,
        "validated_audio_packets": len(preview_packets),
        "maximum_timestamp_error": max(
            source_error,
            preview_error
        ),
        "decoded_audio_sha256": preview_pcm.split(
            "=", 1
        )[1],
        "metadata_valid": True,
        "encoded_audio_preserved": True,
        "audio_packet_timing_preserved": True,
        "decoded_audio_preserved": True,
        "frame_timing_preserved": True,
        "full_decode_passed": True,
        "source_video_preserved": True,
        "preview_video_preserved": True,
        "stream_validation_completed": True,
        "pixel_validation_completed": False,
        "render_verified": False,
        "production_ready": False,
        "status": "PASSED"
    }
