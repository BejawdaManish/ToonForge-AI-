import json
import hashlib
import subprocess
import re

from pathlib import Path

from speech_verification_engine import (
    SpeechVerificationEngine
)


ROOT = Path(__file__).resolve().parents[1]

WORKER = ROOT / "engine/indic_parler_speech_worker.py"


def sha256(path):

    with Path(path).open("rb") as stream:
        return hashlib.file_digest(
            stream, "sha256"
        ).hexdigest()


def read_json(path):

    return json.loads(
        Path(path).read_text(encoding="utf-8-sig")
    )


def write_json(path, data):

    path = Path(path)

    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    temporary.replace(path)


def snapshot(folder):

    return {
        str(path.relative_to(folder)): sha256(path)
        for path in folder.rglob("*")
        if path.is_file()
    }


class DialogueRegenerationManager:

    def __init__(
        self,
        parler_python,
        verifier=None,
        runner=None
    ):

        self.parler_python = Path(parler_python)

        if not self.parler_python.is_file():
            raise FileNotFoundError(self.parler_python)

        self.verifier = (
            verifier
            if verifier is not None
            else SpeechVerificationEngine(cpu_threads=4)
        )

        self.runner = (
            runner
            if runner is not None
            else subprocess.run
        )

    def generate_candidates(
        self,
        episode,
        workspace,
        line_index,
        max_candidates=3,
        seed_start=10000
    ):

        episode = Path(episode).resolve()
        workspace = Path(workspace).resolve()

        if not episode.is_dir():
            raise FileNotFoundError(episode)

        if (
            workspace == episode
            or episode in workspace.parents
            or workspace in episode.parents
        ):
            raise ValueError(
                "Workspace must be separate from episode"
            )

        if workspace.exists():
            raise FileExistsError(workspace)

        if type(max_candidates) is not int:
            raise ValueError("Invalid candidate count")

        if not 1 <= max_candidates <= 5:
            raise ValueError(
                "Candidate count must be between 1 and 5"
            )

        if type(seed_start) is not int:
            raise ValueError("Invalid seed offset")

        if not 0 <= seed_start <= 960000:
            raise ValueError("Invalid seed offset")

        story_path = episode / "story.json"

        story = read_json(story_path)

        manifest = read_json(
            episode / "audio/audio_manifest.json"
        )

        if manifest["voice_backend"] != "indic-parler":
            raise ValueError(
                "Only Indic Parler is supported currently"
            )

        import os

        speech_config = manifest.get(
            "hindi_hinglish_speech",
            {
                "enabled": False,
                "profile_version": 1,
                "language": "hi",
                "backend": "indic-parler"
            }
        )

        if not isinstance(speech_config, dict):
            raise ValueError("Invalid speech configuration")

        if type(speech_config.get("enabled")) is not bool:
            raise ValueError("Invalid speech preparation flag")

        if speech_config.get("profile_version") != 1:
            raise ValueError("Unsupported speech profile version")

        if speech_config.get("language") != "hi":
            raise ValueError("Invalid speech preparation language")

        if speech_config.get("backend") != "indic-parler":
            raise ValueError("Speech preparation backend mismatch")

        worker_environment = os.environ.copy()

        worker_environment[
            "TOONFORGE_HINDI_HINGLISH_SPEECH"
        ] = "1" if speech_config["enabled"] else "0"

        dialogue = story["dialogue"]

        if (
            type(line_index) is not int
            or not 0 <= line_index < len(dialogue)
        ):
            raise ValueError("Invalid dialogue index")

        line = dialogue[line_index]

        speaker = line["speaker"]

        expected = line["text"]

        voice = manifest["selected_voices"][speaker]

        emotion = line.get("emotion", "neutral")

        protected = snapshot(episode)

        workspace.mkdir(parents=True, exist_ok=False)

        report = {
            "episode": episode.name,
            "source_episode": str(episode),
            "dialogue_index": line_index,
            "speaker": speaker,
            "voice": voice,
            "emotion": emotion,
            "expected": expected,
            "hindi_hinglish_speech": speech_config,
            "max_candidates": max_candidates,
            "seed_start": seed_start,
            "source_story_sha256": sha256(story_path),
            "source_audio_sha256": sha256(
                episode / "audio" / f"line_{line_index}.wav"
            ),
            "candidates": [],
            "approved": False,
            "replacement_applied": False,
            "status": "RUNNING"
        }

        report_path = workspace / "regeneration_report.json"

        write_json(report_path, report)

        try:

            for attempt in range(max_candidates):

                candidate_name = (
                    f"candidate_{attempt + 1:03d}"
                )

                candidate = workspace / candidate_name

                seed_offset = (
                    seed_start + attempt * 10000
                )

                record = {
                    "candidate": candidate_name,
                    "seed_offset": seed_offset,
                    "approved": False,
                    "manual_review": "PENDING"
                }

                print("=" * 60)
                print("CANDIDATE:", candidate_name)
                print("SEED OFFSET:", seed_offset)

                try:

                    command = [
                        str(self.parler_python),
                        "-u",
                        str(WORKER),
                        "--story",
                        str(story_path),
                        "--output",
                        str(candidate),
                        "--line-index",
                        str(line_index),
                        "--seed-offset",
                        str(seed_offset)
                    ]

                    self.runner(
                        command,
                        cwd=str(ROOT),
                        check=True,
                        timeout=600,
                        env=worker_environment.copy()
                    )

                    worker_report = read_json(
                        candidate / "voice_report.json"
                    )

                    if len(worker_report["lines"]) != 1:
                        raise ValueError(
                            "Expected one generated dialogue"
                        )

                    generated = worker_report["lines"][0]

                    for key, value in {
                        "index": line_index,
                        "speaker": speaker,
                        "voice": voice,
                        "text": expected,
                        "emotion": emotion
                    }.items():

                        if generated[key] != value:
                            raise ValueError(
                                f"Generated {key} mismatch"
                            )

                    if speech_config["enabled"]:

                        from mixed_language_speech_delivery_engine import (
                            MixedLanguageSpeechDeliveryEngine
                        )

                        preparation = (
                            MixedLanguageSpeechDeliveryEngine.prepare(
                                expected,
                                language="hi",
                                backend="indic-parler"
                            )
                        )

                        if generated.get("speech_text") != preparation["speech_text"]:
                            raise ValueError(
                                "Regenerated speech preparation mismatch"
                            )

                        record["speech_text"] = generated["speech_text"]

                    elif "speech_preparation" in generated:

                        raise ValueError(
                            "Unexpected speech preparation"
                        )

                    audio = (
                        candidate
                        / f"line_{line_index}_raw.wav"
                    )

                    verification = (
                        self.verifier.verify_dialogue(
                            audio,
                            expected,
                            language="hi"
                        )
                    )

                    record.update({
                        "audio": str(audio.resolve()),
                        "audio_sha256": sha256(audio),
                        "seed": generated["seed"],
                        "verification": verification,
                        "status": verification["status"]
                    })

                except Exception as error:

                    record.update({
                        "status": "FAILED",
                        "error": str(error)
                    })

                report["candidates"].append(record)

                write_json(report_path, report)

                if snapshot(episode) != protected:
                    raise RuntimeError(
                        "Original episode integrity changed"
                    )

                print("STATUS:", record["status"])

                if record["status"] == "EXACT_MATCH":
                    break

            valid = [
                item
                for item in report["candidates"]
                if item["status"] in (
                    "EXACT_MATCH",
                    "REVIEW_REQUIRED"
                )
            ]

            report["status"] = (
                "AWAITING_MANUAL_APPROVAL"
                if valid
                else "NO_USABLE_CANDIDATE"
            )

            report["generated_candidates"] = len(
                report["candidates"]
            )

            report["usable_candidates"] = len(valid)

            report["original_episode_preserved"] = True

            report["protected_files"] = len(protected)

            write_json(report_path, report)

            return report

        except BaseException:

            report["status"] = "INTERRUPTED_OR_FAILED"

            report["original_episode_preserved"] = (
                snapshot(episode) == protected
            )

            write_json(report_path, report)

            raise


def approve_candidate(
    workspace,
    candidate_name,
    manual_confirmation=False
):

    if manual_confirmation is not True:
        raise ValueError(
            "Explicit manual listening approval required"
        )

    if not re.fullmatch(
        r"candidate_[0-9]{3}", candidate_name
    ):
        raise ValueError("Invalid candidate name")

    workspace = Path(workspace).resolve()

    approval_path = workspace / "approved_candidate.json"

    if approval_path.exists():
        raise FileExistsError(approval_path)

    report = read_json(
        workspace / "regeneration_report.json"
    )

    if report["status"] != "AWAITING_MANUAL_APPROVAL":
        raise ValueError("Regeneration is not ready")

    candidates = [
        item
        for item in report["candidates"]
        if item["candidate"] == candidate_name
    ]

    if len(candidates) != 1:
        raise ValueError("Candidate not found")

    selected = candidates[0]

    if selected["status"] not in (
        "EXACT_MATCH",
        "REVIEW_REQUIRED"
    ):
        raise ValueError("Candidate is not usable")

    index = report["dialogue_index"]

    audio = (
        workspace / candidate_name
        / f"line_{index}_raw.wav"
    )

    if audio.resolve() != Path(selected["audio"]).resolve():
        raise ValueError("Candidate path mismatch")

    if sha256(audio) != selected["audio_sha256"]:
        raise ValueError("Candidate integrity mismatch")

    source = Path(report["source_episode"])

    if sha256(
        source / "story.json"
    ) != report["source_story_sha256"]:
        raise ValueError("Source story changed")

    if sha256(
        source / "audio" / f"line_{index}.wav"
    ) != report["source_audio_sha256"]:
        raise ValueError("Source audio changed")

    verification = selected["verification"]

    approval = {
        "episode": report["episode"],
        "dialogue_index": index,
        "candidate": candidate_name,
        "speaker": report["speaker"],
        "voice": report["voice"],
        "emotion": report["emotion"],
        "seed": selected["seed"],
        "expected": report["expected"],
        "transcribed": verification["transcribed"],
        "audio": str(audio.resolve()),
        "audio_sha256": selected["audio_sha256"],
        "wer_percent": verification["metrics"]["wer_percent"],
        "cer_percent": verification["metrics"]["cer_percent"],
        "manual_review": "APPROVED_BY_USER",
        "approved": True,
        "replacement_applied": False
    }

    write_json(approval_path, approval)

    return approval
