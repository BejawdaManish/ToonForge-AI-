import json
import time
from pathlib import Path

import torch
import numpy as np
import soundfile as sf
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
MODEL = "ai4bharat/indic-parler-tts"

STORY = ROOT / "outputs/stories/story_hi.json"
OUTPUT = ROOT / "outputs/indic_parler_story"
OUTPUT.mkdir(parents=True, exist_ok=True)

story = json.loads(STORY.read_text(encoding="utf-8-sig"))

SPEAKERS = {
    "A": {
        "name": "Rohit",
        "style": "a mature, authoritative voice with a moderate pitch"
    },
    "B": {
        "name": "Aman",
        "style": "a youthful, playful voice with a slightly higher pitch"
    }
}

EMOTIONS = {
    "neutral": "calm and conversational",
    "happy": "cheerful, energetic and expressive",
    "angry": "angry, frustrated and expressive",
    "surprised": "surprised and questioning",
    "sad": "sad and soft-spoken",
    "confused": "confused and hesitant"
}

device = "cuda"
torch.manual_seed(42)

print("LOADING MODEL...")

model = ParlerTTSForConditionalGeneration.from_pretrained(
    MODEL,
    torch_dtype=torch.float16,
    attn_implementation="eager",
    local_files_only=True
).to(device).eval()

tokenizer = AutoTokenizer.from_pretrained(
    MODEL,
    local_files_only=True
)

description_tokenizer = AutoTokenizer.from_pretrained(
    model.config.text_encoder._name_or_path,
    local_files_only=True
)

print("MODEL LOADED")
print("STORY:", story["title"])

report = []
total_start = time.time()

for index, line in enumerate(story["dialogue"], 1):

    start = time.time()

    speaker = line["speaker"]
    profile = SPEAKERS[speaker]
    emotion = line.get("emotion", "neutral")

    emotional_style = EMOTIONS.get(
        emotion, EMOTIONS["neutral"]
    )

    description = (
        f"{profile['name']} speaks with "
        f"{profile['style']}. "
        f"The delivery is {emotional_style}, "
        "with a natural speaking pace. "
        "The recording has very clear audio, "
        "with no background noise."
    )

    desc = description_tokenizer(
        description,
        return_tensors="pt"
    ).to(device)

    prompt = tokenizer(
        line["text"],
        return_tensors="pt"
    ).to(device)

    print("\nDIALOGUE:", index)
    print("SPEAKER:", profile["name"])
    print("EMOTION:", emotion)

    with torch.inference_mode():
        generation = model.generate(
            input_ids=desc.input_ids,
            attention_mask=desc.attention_mask,
            prompt_input_ids=prompt.input_ids,
            prompt_attention_mask=prompt.attention_mask,
            max_new_tokens=512
        )

    audio = generation.float().cpu().numpy().squeeze()

    assert audio.size > 0
    assert np.isfinite(audio).all()

    peak = float(np.max(np.abs(audio)))
    assert peak > 0.0001, "Silent audio"

    filename = (
        f"{index:02d}_{speaker}_"
        f"{profile['name']}_{emotion}.wav"
    )

    output = OUTPUT / filename

    sf.write(
        str(output),
        audio,
        model.config.sampling_rate
    )

    duration = len(audio) / model.config.sampling_rate
    elapsed = time.time() - start

    report.append({
        "index": index,
        "speaker": speaker,
        "voice": profile["name"],
        "emotion": emotion,
        "text": line["text"],
        "audio": filename,
        "duration": duration,
        "generation_time": elapsed,
        "peak_amplitude": peak
    })

    print("DURATION:", round(duration, 2))
    print("GENERATION TIME:", round(elapsed, 2))
    print("OUTPUT:", output)
    print("PASSED")

    del generation, desc, prompt

report_path = OUTPUT / "voice_report.json"

report_path.write_text(
    json.dumps(report, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("INDIC PARLER STORY SUMMARY")
print("=" * 60)

print("TOTAL DIALOGUES:", len(report))
print("TOTAL SPEAKERS:", len(SPEAKERS))
print("TOTAL AUDIO DURATION:", round(
    sum(r["duration"] for r in report), 2
))
print("TOTAL GENERATION TIME:", round(
    time.time() - total_start, 2
))
print("PEAK VRAM MB:", round(
    torch.cuda.max_memory_allocated() / 1024**2, 2
))
print("REPORT:", report_path)

print("TOONFORGE INDIC PARLER STORY SUCCESS")