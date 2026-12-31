
import json
import wave
import subprocess
import shutil
import argparse

from pathlib import Path

from production_config import ProductionConfig, ROOT

from subtitle_text_engine import (
    resolve_subtitle_text,
    format_subtitle
)

from production_subtitle_engine import timestamp

from multiscene_story_structure import (
    validate_multiscene_story
)


def assemble_multiscene_video(
    multiscene_story,
    episodes,
    output
):

    validate_multiscene_story(multiscene_story)

    episodes = list(episodes)

    if len(episodes) != len(multiscene_story["scenes"]):
        raise ValueError("Episode count mismatch")

    if len(set(episodes)) != len(episodes):
        raise ValueError("Duplicate episode IDs")

    for episode_id in episodes:
        ProductionConfig(
            episode_id=episode_id,
            language=multiscene_story["language"]
        )

    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")

    assert ffmpeg and ffprobe

    def read_json(path):
        return json.loads(
            path.read_text(encoding="utf-8-sig")
        )

    total_frames = 0
    subtitles = []
    entries = []
    scene_reports = []
    audio_chunks = []
    speech_chunks = []
    global_timeline = []
    silent_ranges = []
    total_cues = 0
    mixing_enabled = False
    video_inputs = []

    previous_end = 0

    for scene_index, episode_id in enumerate(episodes):

        episode = ROOT / "outputs/episodes" / episode_id

        story = read_json(episode / "story.json")

        expected_scene = multiscene_story["scenes"][scene_index]

        if story.get("scene_id") != expected_scene["id"]:
            raise ValueError("Scene identity mismatch")

        if story["environment"] != expected_scene["environment"]:
            raise ValueError("Scene environment mismatch")

        if story["language"] != multiscene_story["language"]:
            raise ValueError("Scene language mismatch")

        if story["dialogue"] != expected_scene["dialogue"]:
            raise ValueError("Scene dialogue mismatch")

        if story["title"] != multiscene_story["title"]:
            raise ValueError("Scene title mismatch")

        manifest = read_json(
            episode / "audio/audio_manifest.json"
        )

        report = read_json(
            episode / "reports/render_report.json"
        )

        timeline = read_json(
            episode / "audio/timeline.json"
        )

        cues = read_json(
            episode / "audio/mouth_cues.json"
        )["mouthCues"]

        summary = report["summary"]

        assert summary["failed"] == 0
        assert summary["fps"] == 30
        assert summary["resolution"] == [720, 1280]

        frames = manifest["total_frames"]

        assert summary["encoded_frames"] == frames
        assert len(timeline) == len(story["dialogue"])

        offset = total_frames / 30

        video = episode / "renders/raw_video.mp4"

        assert video.is_file()

        video_inputs.append(video)

        mixing_enabled = (
            mixing_enabled or manifest.get("audio_mixing", False)
        )

        total_cues += manifest["total_cues"]

        if not timeline:
            silent_ranges.append(
                (offset, offset + frames / 30)
            )

        for line in timeline:
            global_timeline.append({
                **line,
                "start": line["start"] + offset,
                "end": line["end"] + offset
            })

        with wave.open(
            str(episode / "audio/conversation.wav"), "rb"
        ) as speech:

            assert speech.getframerate() == 24000
            assert speech.getnchannels() == 1
            assert speech.getsampwidth() == 2
            assert speech.getnframes() == frames * 800

            speech_chunks.append(
                speech.readframes(speech.getnframes())
            )

        audio_name = summary["audio_source"]

        with wave.open(
            str(episode / "audio" / audio_name), "rb"
        ) as wav:

            assert wav.getframerate() == 24000
            assert wav.getnchannels() == 1
            assert wav.getsampwidth() == 2

            expected_samples = frames * 800

            assert wav.getnframes() == expected_samples

            audio_chunks.append(
                wav.readframes(expected_samples)
            )

        for index, line in enumerate(timeline):

            expected = story["dialogue"][index]

            for key in ("speaker", "text", "emotion"):
                assert line[key] == expected[key]

            active = sorted(
                [
                    cue for cue in cues
                    if cue["line_index"] == line["index"]
                    and cue["speaker"] == line["speaker"]
                    and cue["value"] != "X"
                ],
                key=lambda cue: cue["start"]
            )

            assert active

            start = max(
                line["start"],
                active[0]["start"] - 0.05
            )

            end = min(
                line["end"],
                active[-1]["end"] + 0.10
            )

            assert 0 <= start < end <= frames / 30

            start += offset
            end += offset

            assert round(start * 1000) >= previous_end

            previous_end = round(end * 1000)

            text = format_subtitle(
                resolve_subtitle_text(
                    expected, story["language"]
                )
            )

            if episode_id == episodes[-1] and index == len(timeline) - 1:
                text = '<font color="#FFD54F">' + text + '</font>'

            number = len(subtitles) + 1

            subtitles.append(
                f"{number}\n"
                f"{timestamp(start)} --> {timestamp(end)}\n"
                f"{text}\n"
            )

            entries.append({
                "index": number,
                "episode": episode_id,
                "speaker": line["speaker"],
                "text": line["text"],
                "start": start,
                "end": end
            })

        scene_reports.append({
            "episode": episode_id,
            "scene_id": expected_scene["id"],
            "environment": story["environment"],
            "frames": frames,
            "start": offset,
            "end": offset + frames / 30
        })

        total_frames += frames

        print(
            "SCENE:", story["environment"],
            "FRAMES:", frames,
            "OFFSET:", round(offset, 3)
        )

    assert total_frames > 0
    assert len(subtitles) == sum(
        len(scene["dialogue"])
        for scene in multiscene_story["scenes"]
    )

    # Assemble original audio without AAC padding between scenes.

    audio_path = output / "conversation.wav"

    with wave.open(str(audio_path), "wb") as wav:

        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"".join(audio_chunks))

    if mixing_enabled:

        from audio_mixing_engine import mix_audio

        mix_folder = output / "continuous_audio"
        mix_folder.mkdir(parents=True, exist_ok=True)

        with wave.open(
            str(mix_folder / "conversation.wav"), "wb"
        ) as wav:

            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(24000)
            wav.writeframes(b"".join(speech_chunks))

        (mix_folder / "timeline.json").write_text(
            json.dumps(global_timeline, indent=4),
            encoding="utf-8"
        )

        (mix_folder / "audio_manifest.json").write_text(
            json.dumps({
                "sample_rate": 24000,
                "fps": 30,
                "total_frames": total_frames,
                "total_cues": total_cues
            }, indent=4),
            encoding="utf-8"
        )

        mixed_path = mix_folder / "conversation_mixed.wav"

        mix_report = mix_audio(
            mix_folder,
            mixed_path,
            silent_ranges=silent_ranges
        )

        assert mix_report["status"] == "PASSED"
        assert mix_report["total_frames"] == total_frames
        assert mix_report["total_cues"] == total_cues

        shutil.copy2(mixed_path, audio_path)

        print("CONTINUOUS BACKGROUND MUSIC: ENABLED")

    subtitle_path = output / "conversation.srt"

    subtitle_path.write_text(
        "\n".join(subtitles),
        encoding="utf-8"
    )

    # Combine existing videos and burn global subtitles.

    style = (
        ("FontName=Nirmala UI," if multiscene_story["language"] == "hi" else "FontName=Arial,") +
        "FontSize=12,"
        "Bold=1,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,"
        "Outline=1.5,"
        "Shadow=0.8,"
        "Alignment=2,"
        "MarginV=48,"
        "MarginL=15,"
        "MarginR=25"
    )

    command = [ffmpeg, "-nostdin", "-y"]

    for video in video_inputs:
        command += ["-i", str(video)]

    command += ["-i", str(audio_path)]


    from multiscene_story_structure import (
        build_scene_transition_filters,
        plan_scene_transitions
    )

    transition_plan = plan_scene_transitions(
        multiscene_story
    )

    scene_frames = [
        scene["frames"] for scene in scene_reports
    ]

    filters = build_scene_transition_filters(
        multiscene_story,
        scene_frames,
        fps=30
    )

    filters += (
        ";[combined]subtitles=conversation.srt:"
        f"force_style='{style}'[final]"
    )

    print("TRANSITION PLAN:")
    print(json.dumps(transition_plan, indent=4))

    temporary = output / "final_cinematic.tmp.mp4"
    destination = output / "final_cinematic.mp4"

    command += [
        "-filter_complex", filters,
        "-map", "[final]",
        "-map", f"{len(video_inputs)}:a:0",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(temporary)
    ]

    subprocess.run(
        command,
        cwd=str(output),
        check=True
    )

    # Validate final video.

    result = subprocess.run(
        [
            ffprobe,
            "-v", "error",
            "-count_frames",
            "-show_streams",
            "-show_format",
            "-of", "json",
            str(temporary)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    metadata = json.loads(result.stdout)

    videos = [
        s for s in metadata["streams"]
        if s["codec_type"] == "video"
    ]

    audios = [
        s for s in metadata["streams"]
        if s["codec_type"] == "audio"
    ]

    assert len(videos) == 1
    assert len(audios) == 1

    video = videos[0]
    audio = audios[0]

    assert int(video["nb_read_frames"]) == total_frames
    assert video["width"] == 720
    assert video["height"] == 1280
    assert video["codec_name"] == "h264"
    assert audio["codec_name"] == "aac"

    numerator, denominator = map(
        int, video["avg_frame_rate"].split("/")
    )

    assert abs(numerator / denominator - 30) < 0.001

    duration = float(metadata["format"]["duration"])
    audio_duration = float(audio["duration"])

    assert abs(duration - total_frames / 30) < 0.1
    assert abs(audio_duration - total_frames / 30) < 0.1

    subprocess.run(
        [
            ffmpeg, "-nostdin",
            "-v", "error", "-xerror",
            "-i", str(temporary),
            "-f", "null", "-"
        ],
        check=True
    )

    temporary.replace(destination)

    report = {
        "title": multiscene_story["title"],
        "scenes": scene_reports,
        "transitions": transition_plan,
        "total_frames": total_frames,
        "fps": 30,
        "resolution": [720, 1280],
        "duration": duration,
        "audio_duration": audio_duration,
        "subtitles": len(subtitles),
        "subtitle_entries": entries,
        "failed": 0,
        "video": str(destination)
    }

    (output / "cinematic_assembly_report.json").write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("=" * 60)
    print("MULTI-SCENE PRODUCTION SUMMARY")
    print("=" * 60)
    print("SCENES:", len(scene_reports))
    print("TOTAL FRAMES:", total_frames)
    print("DURATION:", duration)
    print("AUDIO DURATION:", audio_duration)
    print("SUBTITLES:", len(subtitles))
    print("FAILED: 0")
    print("VIDEO:", destination)
    print("MULTI-SCENE VIDEO ASSEMBLY SUCCESS")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--story-file", required=True)

    parser.add_argument(
        "--episodes",
        nargs="+",
        required=True
    )

    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    story = json.loads(
        Path(args.story_file).read_text(
            encoding="utf-8-sig"
        )
    )

    assemble_multiscene_video(
        story,
        args.episodes,
        args.output
    )


if __name__ == "__main__":
    main()
