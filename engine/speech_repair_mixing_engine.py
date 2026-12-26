import shutil
import tempfile

from pathlib import Path

from audio_mixing_engine import mix_audio

from dialogue_regeneration_manager import (
    sha256,
    snapshot,
    read_json,
    write_json
)


def mix_reconstructed_audio(episode, workspace):

    episode = Path(episode).resolve()
    workspace = Path(workspace).resolve()

    if (
        episode == workspace
        or episode in workspace.parents
        or workspace in episode.parents
    ):
        raise ValueError("Unsafe mixing workspace")

    reconstruction = workspace / "reconstruction"

    source = reconstruction / "reconstructed_audio"

    integration = read_json(
        reconstruction / "integration_report.json"
    )

    if integration["status"] != "PASSED":
        raise ValueError("Reconstruction not validated")

    if integration["episode"] != episode.name:
        raise ValueError("Episode mismatch")

    if integration["manual_approval"] is not True:
        raise ValueError("Manual approval required")

    if integration["processed_verification"] != "EXACT_MATCH":
        raise ValueError("Processed speech not verified")

    manifest = read_json(
        source / "audio_manifest.json"
    )

    if manifest["audio_mixing"]:
        raise ValueError("Audio already mixed")

    destination = workspace / "mixed_reconstruction"

    if destination.exists():
        raise FileExistsError(destination)

    original_before = snapshot(episode)
    workspace_before = snapshot(workspace)

    temporary = Path(tempfile.mkdtemp(
        prefix=".mixing_",
        dir=workspace
    ))

    try:

        audio = temporary / "audio"

        shutil.copytree(source, audio)

        speech_before = sha256(
            audio / "conversation.wav"
        )

        audio_before = snapshot(audio)

        mixed = audio / "conversation_mixed.wav"

        mix_audio(audio, mixed)

        mix_report = read_json(
            audio / "mix_report.json"
        )

        if mix_report["status"] != "PASSED":
            raise RuntimeError("Audio mixing failed")

        if not mixed.is_file():
            raise FileNotFoundError(mixed)

        if mixed.stat().st_size <= 44:
            raise ValueError("Mixed audio is empty")

        for filename, digest in audio_before.items():

            if sha256(audio / filename) != digest:
                raise RuntimeError(
                    f"Reconstructed file changed: {filename}"
                )

        import wave

        with wave.open(
            str(audio / "conversation.wav"), "rb"
        ) as speech:

            with wave.open(str(mixed), "rb") as output:

                for getter in (
                    "getnframes",
                    "getframerate",
                    "getnchannels",
                    "getsampwidth"
                ):

                    if (
                        getattr(speech, getter)()
                        != getattr(output, getter)()
                    ):
                        raise ValueError(
                            f"Mixed audio mismatch: {getter}"
                        )

        effects = mix_report["effects"]

        manifest.update({
            "audio_mastering": mix_report.get(
                "audio_mastering",
                {"enabled": False, "processed": False}
            ),
            "audio_mixing": True,
            "mixed_audio": mixed.name,
            "mix_report": "mix_report.json",
            "sound_effects": len(effects),
            "mixed_audio_sha256": sha256(mixed)
        })

        write_json(
            audio / "audio_manifest.json",
            manifest
        )

        if snapshot(episode) != original_before:
            raise RuntimeError("Original episode changed")

        for filename, digest in workspace_before.items():

            if sha256(workspace / filename) != digest:
                raise RuntimeError(
                    f"Protected workspace file changed: {filename}"
                )

        report = {
            "status": "PASSED",
            "episode": episode.name,
            "candidate": integration["candidate"],
            "dialogue_index": integration["dialogue_index"],
            "duration": manifest["duration"],
            "frames": manifest["total_frames"],
            "mouth_cues": manifest["total_cues"],
            "dialogues": manifest["total_lines"],
            "sample_rate": manifest["sample_rate"],
            "sound_effects": len(effects),
            "speech_sha256": speech_before,
            "mixed_audio_sha256": sha256(mixed),
            "speech_preserved": True,
            "original_episode_preserved": True,
            "reconstruction_preserved": True,
            "audio_mixing_pending": False,
            "replacement_applied_to_original": False,
            "failed": 0
        }

        write_json(
            temporary / "mixing_integration_report.json",
            report
        )

        if destination.exists():
            raise FileExistsError(destination)

        temporary.rename(destination)

        return report

    finally:

        if temporary.exists():
            shutil.rmtree(temporary)
