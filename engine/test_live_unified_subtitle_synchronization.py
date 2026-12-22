import json
import time
from pathlib import Path

from unified_subtitle_synchronization_engine import (
    synchronize_episode
)

from subtitle_audio_provenance_engine import (
    audio_sha256
)


def main():

    started = time.perf_counter()

    episode = Path(
        "outputs/episodes/009_repaired"
    )

    protected = {
        path: audio_sha256(path)
        for path in episode.rglob("*")
        if path.is_file()
    }

    print("=" * 60)
    print("TOONFORGE UNIFIED SUBTITLE SYNCHRONIZATION")
    print("=" * 60)

    result = synchronize_episode(
        episode,
        language="hi"
    )

    for dialogue in result["dialogues"]:

        print("-" * 60)
        print("DIALOGUE:", dialogue["index"])
        print("TEXT:", dialogue["expected"])
        print("STATUS:", dialogue["status"])
        print("AUDIO VERIFIED:", dialogue["audio_identity_verified"])
        print("WORDS:", dialogue["word_count"])
        print("TIMING MODE:", dialogue["subtitle_timing_mode"])
        print("WORD LEVEL ELIGIBLE:", dialogue["word_level_timing_eligible"])

    current = {
        path: audio_sha256(path)
        for path in episode.rglob("*")
        if path.is_file()
    }

    if current != protected:
        raise RuntimeError("Production files changed")

    if result["status"] != "PASSED":
        raise RuntimeError("Synchronization failed")

    if not result["validation"]["valid"]:
        raise RuntimeError("Integrity validation failed")

    if result["production_ready"]:
        raise RuntimeError("Unexpected production approval")

    result["protected_production_files"] = len(protected)
    result["production_integrity"] = True

    result["execution_time"] = round(
        time.perf_counter() - started, 3
    )

    output = Path("outputs/subtitle_verification")
    output.mkdir(parents=True, exist_ok=True)

    report = output / "episode_009_unified_synchronization.json"

    report.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )

    print("=" * 60)
    print("FINAL SYNCHRONIZATION SUMMARY")
    print("=" * 60)

    print("EPISODE:", result["episode"])
    print("TOTAL DIALOGUES:", result["total_dialogues"])
    print("ALIGNED WORDS:", result["aligned_words"])
    print("EXACT MATCHES:", result["exact_matches"])
    print("WORD LEVEL ELIGIBLE:", result["word_level_eligible_dialogues"])
    print("REVIEW REQUIRED:", result["review_required_dialogues"])
    print("VERIFIED AUDIO:", result["validation"]["verified_audio"])
    print("TIMING INTEGRITY:", result["validation"]["timing_integrity"])
    print("AUDIO INTEGRITY:", result["validation"]["audio_integrity"])
    print("TIMELINE SHA256:", result["timeline_sha256"])
    print("MANIFEST SHA256:", result["manifest_sha256"])
    print("PROTECTED FILES:", len(protected))
    print("PRODUCTION INTEGRITY: PASSED")
    print("PRODUCTION READY:", result["production_ready"])
    print("EXECUTION TIME:", result["execution_time"])
    print("REPORT:", report)

    print("TOONFORGE UNIFIED SYNCHRONIZATION SUCCESS")


if __name__ == "__main__":
    main()
