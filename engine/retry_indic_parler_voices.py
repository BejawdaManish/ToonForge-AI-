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

OUTPUT = ROOT / "outputs/indic_parler_retries"
OUTPUT.mkdir(parents=True, exist_ok=True)

story = json.loads(
    (ROOT / "outputs/stories/story_hi.json")
    .read_text(encoding="utf-8-sig")
)

device = "cuda"

print("LOADING MODEL...")

model = ParlerTTSForConditionalGeneration.from_pretrained(
    MODEL,
    torch_dtype=torch.float16,
    attn_implementation="eager",
    local_files_only=True
).to(device).eval()

tokenizer = AutoTokenizer.from_pretrained(
    MODEL, local_files_only=True
)

description_tokenizer = AutoTokenizer.from_pretrained(
    model.config.text_encoder._name_or_path,
    local_files_only=True
)

print("MODEL LOADED")

descriptions = {
    "A": (
        "Rohit speaks in a clear, natural Hindi voice "
        "at a moderate pace and pitch. "
        "The recording has very clear audio "
        "with no background noise."
    ),
    "B": (
        "Aman speaks in a cheerful, natural Hindi voice "
        "at a moderate pace and pitch. "
        "The recording has very clear audio "
        "with no background noise."
    )
}

seeds = [42, 123, 456]
failed_lines = [1, 2, 6]

report = []
total_start = time.time()

for index in failed_lines:

    line = story["dialogue"][index - 1]
    speaker = line["speaker"]
    description = descriptions[speaker]

    desc = description_tokenizer(
        description,
        return_tensors="pt"
    ).to(device)

    prompt = tokenizer(
        line["text"],
        return_tensors="pt"
    ).to(device)

    for version, seed in enumerate(seeds, 1):

        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)

        start = time.time()

        print(
            f"\nDIALOGUE {index} | "
            f"VERSION {version} | SEED {seed}"
        )

        with torch.inference_mode():
            generation = model.generate(
                input_ids=desc.input_ids,
                attention_mask=desc.attention_mask,
                prompt_input_ids=prompt.input_ids,
                prompt_attention_mask=prompt.attention_mask,
                do_sample=True,
                temperature=0.7,
                max_new_tokens=512
            )

        audio = (
            generation.float()
            .cpu().numpy().squeeze()
        )

        assert audio.size > 0
        assert np.isfinite(audio).all()

        peak = float(np.max(np.abs(audio)))
        assert peak > 0.0001

        filename = (
            f"dialogue_{index:02d}_"
            f"version_{version}.wav"
        )

        sf.write(
            str(OUTPUT / filename),
            audio,
            model.config.sampling_rate
        )

        duration = (
            len(audio) / model.config.sampling_rate
        )

        report.append({
            "dialogue": index,
            "version": version,
            "seed": seed,
            "speaker": speaker,
            "filename": filename,
            "duration": duration
        })

        print("DURATION:", round(duration, 2))
        print("TIME:", round(time.time() - start, 2))
        print("PASSED")

        del generation

(OUTPUT / "retry_report.json").write_text(
    json.dumps(report, indent=2),
    encoding="utf-8"
)

print("\n" + "=" * 60)
print("VOICE RETRY SUMMARY")
print("=" * 60)
print("TOTAL ALTERNATIVES:", len(report))
print("TOTAL TIME:", round(time.time() - total_start, 2))
print("TOONFORGE VOICE RETRY SUCCESS")