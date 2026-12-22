import json
import time
from pathlib import Path

from speech_verification_engine import (
    SpeechVerificationEngine
)

from subtitle_audio_provenance_engine import (
    verify_bound_episode,
    validate_bound_audio,
    audio_sha256,
)

from verified_subtitle_alignment_engine import (
    align_episode_dialogues
)


def main():

    started = time.perf_counter()

    episode = Path(
        "outputs/episodes/009_repaired"
    )

    audio = episode / "audio"

    timeline_path = audio / "timeline.json"
    manifest_path = audio / "audio_manifest.json"

    timeline = json.loads(
        timeline_path.read_text(encoding="utf-8-sig")
    )

    manifest = json.loads(
        manifest_path.read_text(encoding="utf-8-sig")
    )

    protected = {
        path: audio_sha256(path)
        for path in episode.rglob("*")
        if path.is_file()
    }

    verifier = SpeechVerificationEngine(
        cpu_threads=4
    )

    print("=" * 60)
    print("LIVE EPISODE SUBTITLE SYNCHRONIZATION")
    print("=" * 60)

    verified = verify_bound_episode(
        verifier,
        audio,
        timeline,
        language="hi"
    )

    aligned = align_episode_dialogues(
        verified,
        timeline,
        manifest["duration"]
    )

    for dialogue in aligned["dialogues"]:

        validate_bound_audio(
            dialogue,
            audio / f"line_{dialogue['index']}.wav"
        )

        print("-" * 60)
        print("DIALOGUE:", dialogue["index"])
        print("EXPECTED:", dialogue["expected"])
        print("DETECTED:", dialogue["transcribed"])
        print("STATUS:", dialogue["status"])
        print("AUDIO VERIFIED:", dialogue["audio_identity_verified"])
        print("SPEECH START:", dialogue["speech_start"])
        print("SPEECH END:", dialogue["speech_end"])
        print("WORDS:", dialogue["word_count"])
        print("WER:", dialogue["metrics"]["wer_percent"])
        print("REVIEW REQUIRED:", dialogue["review_required"])

    current = {
        path: audio_sha256(path)
        for path in episode.rglob("*")
        if path.is_file()
    }

    if current != protected:
        raise RuntimeError("Production files changed")

    output = Path("outputs/subtitle_verification")
    output.mkdir(parents=True, exist_ok=True)

    report_path = (
        output / "episode_009_repaired_alignment.json"
    )

    aligned["protected_files"] = len(protected)
    aligned["production_integrity"] = True

    aligned["execution_time"] = round(
        time.perf_counter() - started, 3
    )

    report_path.write_text(
        json.dumps(
            aligned,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    print("=" * 60)
    print("TOTAL DIALOGUES:", aligned["total_dialogues"])
    print("ALIGNED DIALOGUES:", aligned["aligned_dialogues"])
    print("ALIGNED WORDS:", aligned["aligned_words"])
    print("AUDIO IDENTITIES:", verified["audio_identity_verified"])
    print("EXACT MATCHES:", aligned["exact_matches"])
    print("REVIEW REQUIRED:", aligned["review_required"])
    print("PROTECTED FILES:", len(protected))
    print("PRODUCTION INTEGRITY: PASSED")
    print("EXECUTION TIME:", aligned["execution_time"])
    print("REPORT:", report_path)
    print("LIVE SYNCHRONIZATION SUCCESS")


if __name__ == "__main__":
    main()
