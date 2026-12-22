import hashlib
from pathlib import Path
from copy import deepcopy

from verified_dialogue_extraction_engine import (
    extract_verified_dialogue
)


def audio_sha256(path):

    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(path)

    if path.stat().st_size == 0:
        raise ValueError("Empty audio file")

    digest = hashlib.sha256()

    with path.open("rb") as stream:

        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def verify_bound_dialogue(
    verifier,
    audio_path,
    dialogue,
    language="hi"
):

    audio_path = Path(audio_path).resolve()

    before = audio_sha256(audio_path)

    record = verifier.verify_dialogue(
        audio_path,
        dialogue["text"],
        language=language
    )

    after = audio_sha256(audio_path)

    if before != after:
        raise ValueError(
            "Audio changed during verification"
        )

    record = deepcopy(record)

    record["audio"] = str(audio_path)

    extracted = extract_verified_dialogue(
        record,
        dialogue
    )

    return {
        **extracted,
        "audio_sha256": before,
        "audio_identity_verified": True,
        "verification_source": "fresh_audio_verification",
        "language": language,
        "production_ready": False,
    }


def validate_bound_audio(record, audio_path):

    expected = record.get("audio_sha256")

    if not isinstance(expected, str):
        raise ValueError("Missing audio fingerprint")

    if len(expected) != 64:
        raise ValueError("Invalid audio fingerprint")

    actual = audio_sha256(audio_path)

    if actual != expected.lower():
        raise ValueError("Stale audio verification")

    return True


def verify_bound_episode(
    verifier,
    audio_directory,
    timeline,
    language="hi"
):

    audio_directory = Path(audio_directory)

    results = []
    seen = set()

    for dialogue in timeline:

        index = dialogue["index"]

        if (
            type(index) is not int
            or index < 0
            or index in seen
        ):
            raise ValueError("Invalid dialogue index")

        seen.add(index)

        audio_path = (
            audio_directory / f"line_{index}.wav"
        )

        result = verify_bound_dialogue(
            verifier,
            audio_path,
            dialogue,
            language
        )

        results.append(result)

    for result in results:

        validate_bound_audio(
            result,
            audio_directory /
            f"line_{result['index']}.wav"
        )

    return {
        "total_dialogues": len(results),
        "audio_identity_verified": sum(
            item["audio_identity_verified"]
            for item in results
        ),
        "exact_matches": sum(
            item["exact_match"]
            for item in results
        ),
        "review_required": sum(
            item["review_required"]
            for item in results
        ),
        "dialogues": results,
        "production_ready": False,
    }
