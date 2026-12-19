import json
import shutil
from pathlib import Path

import soundfile as sf
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

ORIGINAL = ROOT / "outputs/indic_parler_story"
RETRIES = ROOT / "outputs/indic_parler_retries"
OUTPUT = ROOT / "outputs/indic_parler_optimized"
REFINED = ROOT / "outputs/indic_parler_student_refined"

OUTPUT.mkdir(parents=True, exist_ok=True)

story = json.loads(
    (ROOT / "outputs/stories/story_hi.json")
    .read_text(encoding="utf-8-sig")
)

selected = {
    1: RETRIES / "dialogue_01_version_3.wav",
    2: RETRIES / "dialogue_02_version_3.wav",
    3: ORIGINAL / "03_A_Rohit_surprised.wav",
    4: REFINED / "dialogue_04_version_1.wav",
    5: ORIGINAL / "05_A_Rohit_angry.wav",
    6: REFINED / "dialogue_06_version_1.wav"
}

SAMPLE_RATE = 44100
DIALOGUE_GAPS = {
    1: 0.18,
    2: 0.30,
    3: 0.18,
    4: 0.40,
    5: 0.25,
    6: 0.00
}

combined = []
timeline = []
position = 0

for index, source in selected.items():

    assert source.exists(), f"Missing: {source}"

    audio, sr = sf.read(
        str(source),
        dtype="float32"
    )

    assert sr == SAMPLE_RATE
    assert audio.ndim == 1
    assert audio.size > 0
    assert np.isfinite(audio).all()

    peak = float(np.max(np.abs(audio)))
    assert peak > 0.0001

    # Consistent peak level.
    audio = audio * (0.85 / peak)

    line = story["dialogue"][index - 1]

    speaker = line["speaker"]
    filename = f"line_{index:02d}_{speaker}.wav"

    sf.write(
        str(OUTPUT / filename),
        audio,
        SAMPLE_RATE,
        subtype="PCM_16"
    )

    start = position / SAMPLE_RATE

    combined.append(audio)
    position += len(audio)

    end = position / SAMPLE_RATE

    timeline.append({
        "index": index,
        "speaker": speaker,
        "text": line["text"],
        "emotion": line["emotion"],
        "start": start,
        "end": end,
        "duration": end - start,
        "audio": filename,
        "source": source.name
    })

    if index < len(selected):

        silence = np.zeros(
         round(DIALOGUE_GAPS[index] * SAMPLE_RATE),
            dtype=np.float32
        )

        combined.append(silence)
        position += len(silence)

    print(
        f"LINE {index:02d} | "
        f"SPEAKER {speaker} | "
        f"DURATION {end-start:.2f}s | PASSED"
    )

conversation = np.concatenate(combined)

sf.write(
    str(OUTPUT / "conversation.wav"),
    conversation,
    SAMPLE_RATE,
    subtype="PCM_16"
)

(OUTPUT / "timeline.json").write_text(
    json.dumps(
        timeline,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("FINAL VOICE ASSEMBLY SUMMARY")
print("=" * 60)

print("TOTAL DIALOGUES:", len(timeline))
print("TOTAL SPEAKERS:", 2)
print("SAMPLE RATE:", SAMPLE_RATE)
print("DURATION:", round(
    len(conversation) / SAMPLE_RATE, 2
))
print("OUTPUT:", OUTPUT)
print("TOONFORGE FINAL VOICE ASSEMBLY SUCCESS")