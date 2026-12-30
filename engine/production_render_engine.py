import bpy
import sys
import json
import time
import shutil
import argparse
import subprocess

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "engine"))

from production_config import ProductionConfig


def render_episode(config, reuse_frames=None):

    started = time.perf_counter()

    config.prepare()

    report_path = config.reports / "render_report.json"

    report_path.unlink(missing_ok=True)

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")

    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg or FFprobe missing")

    story = json.loads(
        config.story.read_text(encoding="utf-8-sig")
    )

    manifest = json.loads(
        (config.audio / "audio_manifest.json").read_text(
            encoding="utf-8-sig"
        )
    )

    environment_report = json.loads(
        (config.reports / "environment_report.json").read_text(
            encoding="utf-8-sig"
        )
    )

    if environment_report["summary"]["failed"] != 0:
        raise RuntimeError("Environment validation failed")

    source = config.scenes / (
        story["environment"] + ".blend"
    )

    from production_audio_validator import resolve_production_audio

    audio = resolve_production_audio(config, manifest)

    print("RENDER AUDIO SOURCE:", audio.name)

    destination = config.renders / "raw_video.mp4"

    temporary_video = config.renders / "raw_video.tmp.mp4"

    for path in (source, audio):

        if not path.is_file():
            raise FileNotFoundError(path)

    print("=" * 60)
    print("TOONFORGE PRODUCTION RENDER ENGINE")
    print("=" * 60)

    print("EPISODE:", config.episode_id)
    print("TITLE:", story["title"])
    print("ENVIRONMENT:", story["environment"])

    # Stage 1: Load production scene

    bpy.ops.wm.open_mainfile(
        filepath=str(source)
    )

    scene = bpy.context.scene

    if scene.get("toonforge_episode") != config.episode_id:
        raise RuntimeError("Episode mismatch")

    total_frames = (
        scene.frame_end - scene.frame_start + 1
    )

    fps = scene.render.fps / scene.render.fps_base

    if total_frames != manifest["total_frames"]:
        raise RuntimeError("Frame count mismatch")

    if fps != manifest["fps"]:
        raise RuntimeError("FPS mismatch")

    if scene.camera is None:
        raise RuntimeError("Missing production camera")

    # Stage 2: Configure rendering

    scene.render.engine = "BLENDER_EEVEE_NEXT"

    lighting_report = environment_report.get(
        "cinematic_lighting", {}
    )

    render_profile = "BALANCED"

    if lighting_report.get("enabled", False):

        from lighting_production_config import (
            LightingProductionConfig
        )

        from gpu_lighting_optimization_engine import (
            GPULightingOptimizationEngine
        )

        settings = LightingProductionConfig.validate(
            lighting_report["settings"]
        )

        if not settings["enabled"]:

            raise RuntimeError(
                "Inconsistent cinematic lighting report"
            )

        gpu = GPULightingOptimizationEngine.apply(
            scene,
            settings["gpu_profile"]
        )

        if gpu != lighting_report["gpu"]:

            raise RuntimeError(
                "Lighting render configuration mismatch"
            )

        render_profile = settings["gpu_profile"].upper()

    else:

        scene.eevee.taa_render_samples = 32

    # Optional fast compositor-based cartoon outlines.
    import os

    outline_mode = os.environ.get(
        "TOONFORGE_OUTLINE_MODE", "freestyle"
    ).lower()

    if outline_mode == "fast":

        scene.render.use_freestyle = False
        scene.render.use_compositing = True
        scene.use_nodes = True

        tree = scene.node_tree
        tree.nodes.clear()

        nodes = tree.nodes
        links = tree.links

        layers = nodes.new("CompositorNodeRLayers")
        layers.location = (-600, 100)

        edge = nodes.new("CompositorNodeFilter")
        edge.filter_type = "SOBEL"
        edge.location = (-350, -100)

        links.new(
            layers.outputs["Image"],
            edge.inputs["Image"]
        )

        grayscale = nodes.new("CompositorNodeRGBToBW")
        grayscale.location = (-150, -100)

        links.new(
            edge.outputs["Image"],
            grayscale.inputs[0]
        )

        strength = nodes.new("CompositorNodeMath")
        strength.operation = "MULTIPLY"
        strength.inputs[1].default_value = 1.8
        strength.use_clamp = True
        strength.location = (50, -100)

        links.new(
            grayscale.outputs[0],
            strength.inputs[0]
        )

        mix = nodes.new("CompositorNodeMixRGB")
        mix.blend_type = "MIX"
        mix.inputs[2].default_value = (
            .015, .012, .012, 1.0
        )
        mix.location = (250, 100)

        links.new(
            strength.outputs[0],
            mix.inputs[0]
        )

        links.new(
            layers.outputs["Image"],
            mix.inputs[1]
        )

        output = nodes.new("CompositorNodeComposite")
        output.location = (500, 100)

        links.new(
            mix.outputs[0],
            output.inputs["Image"]
        )

        scene.eevee.taa_render_samples = 32

        print("FAST CARTOON OUTLINES ENABLED")

    elif outline_mode == "smooth":

        scene.render.use_freestyle = False
        scene.render.use_compositing = False

        print("SMOOTH 3D RENDERING ENABLED")

    elif outline_mode != "freestyle":

        raise ValueError(
            f"Unsupported outline mode: {outline_mode}"
        )

    print("OUTLINE MODE:", outline_mode)

    render_samples = scene.eevee.taa_render_samples

    print("RENDER PROFILE:", render_profile)
    print("RENDER SAMPLES:", render_samples)

    scene.render.resolution_x = config.resolution[0]
    scene.render.resolution_y = config.resolution[1]
    scene.render.resolution_percentage = 100

    scene.render.threads_mode = "FIXED"
    scene.render.threads = config.threads

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15

    scene.render.use_sequencer = False
    scene.render.film_transparent = False

    if reuse_frames is not None:

        frame_folder = Path(reuse_frames).resolve()

        if not frame_folder.is_dir():
            raise FileNotFoundError(frame_folder)

        if frame_folder.parent != config.frames.resolve():
            raise RuntimeError("Frame folder outside episode")

        expected = {
            f"frame_{frame:04d}.png"
            for frame in range(
                scene.frame_start,
                scene.frame_end + 1
            )
        }

        actual = {
            path.name
            for path in frame_folder.glob("*.png")
        }

        if actual != expected:
            raise RuntimeError("Frame sequence mismatch")

        render_time = 0.0

        print("FRAME RECOVERY MODE: ENABLED")
        print("REUSING FRAMES:", len(actual))
        print("RENDERING SKIPPED")
        print("FRAME FOLDER:", frame_folder)

    else:

        # Create an isolated folder for this render.

        frame_folder = config.frames / (
            "render_" + str(time.time_ns())
        )

        frame_folder.mkdir(
            parents=True,
            exist_ok=False
        )

        scene.render.filepath = str(
            frame_folder / "frame_"
        )

        scene.frame_set(scene.frame_start)

        print("TOTAL FRAMES:", total_frames)
        print("FPS:", fps)
        print("RESOLUTION:", config.resolution)
        print("FRAME FOLDER:", frame_folder)

        # Stage 3: Render animation

        print("\nSTAGE 3: RENDERING ANIMATION")

        render_started = time.perf_counter()

        bpy.ops.render.render(animation=True)

        render_time = round(
            time.perf_counter() - render_started, 3
        )

    # Stage 4: Verify every rendered frame

    print("\nSTAGE 4: FRAME VALIDATION")

    verified_frames = 0

    for frame in range(
        scene.frame_start,
        scene.frame_end + 1
    ):

        path = frame_folder / f"frame_{frame:04d}.png"

        if not path.is_file():
            raise RuntimeError(
                f"Missing rendered frame: {frame}"
            )

        if path.stat().st_size <= 0:
            raise RuntimeError(
                f"Empty rendered frame: {frame}"
            )

        verified_frames += 1

    print("VERIFIED FRAMES:", verified_frames)

    # Stage 5: Encode video and attach audio

    print("\nSTAGE 5: FFMPEG VIDEO ENCODING")

    command = [
        ffmpeg,
        "-nostdin",
        "-y",
        "-framerate", str(fps),
        "-start_number", str(scene.frame_start),
        "-i", str(frame_folder / "frame_%04d.png"),
        "-i", str(audio),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-frames:v", str(total_frames),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(temporary_video)
    ]

    # Optional NVIDIA hardware encoding with CPU fallback.
    encoder = "libx264"

    use_nvenc = os.environ.get(
        "TOONFORGE_NVENC", "0"
    ) == "1"

    if use_nvenc:

        gpu_command = command.copy()

        codec_index = gpu_command.index("-c:v")
        gpu_command[codec_index + 1] = "h264_nvenc"

        preset_index = gpu_command.index("-preset")
        gpu_command[preset_index + 1] = "p5"

        quality_index = gpu_command.index("-crf")

        gpu_command[quality_index:quality_index + 2] = [
            "-rc", "vbr",
            "-cq", "19",
            "-b:v", "0"
        ]

        try:

            print("NVIDIA HARDWARE ENCODING STARTED")

            subprocess.run(
                gpu_command,
                check=True
            )

            encoder = "h264_nvenc"

        except subprocess.CalledProcessError:

            print("NVENC FAILED: USING CPU FALLBACK")

            temporary_video.unlink(missing_ok=True)

            subprocess.run(
                command,
                check=True
            )

    else:

        subprocess.run(
            command,
            check=True
        )

    print("VIDEO ENCODER:", encoder)

    # Stage 6: Verify encoded video

    print("\nSTAGE 6: VIDEO QUALITY VALIDATION")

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

    video_streams = [
        stream for stream in metadata["streams"]
        if stream["codec_type"] == "video"
    ]

    audio_streams = [
        stream for stream in metadata["streams"]
        if stream["codec_type"] == "audio"
    ]

    if len(video_streams) != 1:
        raise RuntimeError("Invalid video stream count")

    if len(audio_streams) != 1:
        raise RuntimeError("Invalid audio stream count")

    video = video_streams[0]
    audio_stream = audio_streams[0]

    if video["codec_name"] != "h264":
        raise RuntimeError("Invalid video codec")

    if audio_stream["codec_name"] != "aac":
        raise RuntimeError("Invalid audio codec")

    if video["pix_fmt"] != "yuv420p":
        raise RuntimeError("Invalid pixel format")

    if (
        video["width"],
        video["height"]
    ) != config.resolution:
        raise RuntimeError("Resolution mismatch")

    numerator, denominator = map(
        int,
        video["avg_frame_rate"].split("/")
    )

    actual_fps = numerator / denominator

    if abs(actual_fps - fps) > 0.001:
        raise RuntimeError("Encoded FPS mismatch")

    actual_frames = int(video["nb_read_frames"])

    if actual_frames != total_frames:
        raise RuntimeError("Encoded frame count mismatch")

    duration = float(metadata["format"]["duration"])

    expected_duration = total_frames / fps

    if abs(duration - expected_duration) > 0.1:
        raise RuntimeError("Video duration mismatch")

    audio_duration = float(audio_stream["duration"])

    if abs(audio_duration - expected_duration) > 0.1:
        raise RuntimeError("Encoded audio duration mismatch")

    # Decode both streams to detect corruption.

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

    temporary_video.replace(destination)

    # Stage 7: Save production report

    report = {
        "episode": config.episode_id,
        "title": story["title"],
        "outline_mode": outline_mode,
        "video_encoder": encoder,
        "environment": story["environment"],
        "summary": {
            "rendered_frames": verified_frames,
            "encoded_frames": actual_frames,
            "fps": actual_fps,
            "resolution": list(config.resolution),
            "duration": duration,
            "audio_duration": audio_duration,
            "audio_source": audio.name,
            "video_codec": video["codec_name"],
            "audio_codec": audio_stream["codec_name"],
            "video_streams": len(video_streams),
            "audio_streams": len(audio_streams),
            "file_size_mb": round(
                destination.stat().st_size / (1024 * 1024),
                2
            ),
            "render_profile": render_profile if reuse_frames is None else "REUSED",
            "render_samples": render_samples if reuse_frames is None else None,
            "render_time": render_time,
            "execution_time": round(
                time.perf_counter() - started, 3
            ),
            "failed": 0
        },
        "frame_folder": str(frame_folder),
        "video": str(destination)
    }

    temporary_report = report_path.with_suffix(".tmp")

    temporary_report.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary_report.replace(report_path)

    print("\n" + "=" * 60)
    print("PRODUCTION RENDER SUMMARY")
    print("=" * 60)

    for key, value in report["summary"].items():

        print(key.upper(), ":", value)

    print("VIDEO:", destination)
    print("REPORT:", report_path)
    print("TOONFORGE PRODUCTION RENDER SUCCESS")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--episode",
        required=True
    )

    parser.add_argument(
        "--threads",
        type=int,
        default=8
    )

    parser.add_argument(
        "--language",
        choices=["en", "hi"],
        default="en"
    )

    parser.add_argument(
        "--reuse-frames",
        default=None
    )

    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1:]
        if "--" in sys.argv else []
    )

    config = ProductionConfig(
        episode_id=args.episode,
        language=args.language,
        threads=args.threads
    )

    render_episode(config, args.reuse_frames)


if __name__ == "__main__":
    main()