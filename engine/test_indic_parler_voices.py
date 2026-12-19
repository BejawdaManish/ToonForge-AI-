import time
from pathlib import Path

import torch
import soundfile as sf
import numpy as np
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

MODEL = "ai4bharat/indic-parler-tts"
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs" / "indic_parler_voices"
OUTPUT.mkdir(parents=True, exist_ok=True)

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
    MODEL, local_files_only=True
)

description_tokenizer = AutoTokenizer.from_pretrained(
    model.config.text_encoder._name_or_path,
    local_files_only=True
)

print("MODEL LOADED")

tests = [
    (
        "01_teacher_neutral",
        "बताओ, आज अपना होमवर्क किसने किया?",
        "A male speaker speaks in a calm, clear, authoritative voice at a moderate pace."
    ),
    (
        "02_student_happy",
        "सर, मेरा पूरा होमवर्क ए आई ने किया।",
        "A female speaker speaks with a cheerful, energetic and playful voice."
    ),
    (
        "03_teacher_surprised",
        "अच्छा! तो परीक्षा में क्या करोगे?",
        "A male speaker speaks with a surprised and questioning tone."
    ),
    (
        "04_teacher_angry",
        "और तुम्हारा क्या करूँ?",
        "A male speaker speaks with an angry, frustrated and expressive tone."
    )
]

total_start = time.time()

for name, prompt, description in tests:

    start = time.time()

    description += (
        " The recording is very clear, "
        "with no background noise."
    )

    desc = description_tokenizer(
        description,
        return_tensors="pt"
    ).to(device)

    text = tokenizer(
        prompt,
        return_tensors="pt"
    ).to(device)

    print("\nGENERATING:", name)

    with torch.inference_mode():
        generation = model.generate(
            input_ids=desc.input_ids,
            attention_mask=desc.attention_mask,
            prompt_input_ids=text.input_ids,
            prompt_attention_mask=text.attention_mask,
            max_new_tokens=512
        )

    audio = generation.float().cpu().numpy().squeeze()

    assert audio.size > 0, "Empty audio"
    assert np.isfinite(audio).all(), "Invalid audio samples"

    peak = float(np.max(np.abs(audio)))

    assert peak > 0.0001, "Silent audio"

    output = OUTPUT / f"{name}.wav"

    sf.write(
        str(output),
        audio,
        model.config.sampling_rate
    )

    print("DURATION:", round(
        len(audio) / model.config.sampling_rate, 2
    ))
    print("GENERATION TIME:", round(time.time() - start, 2))
    print("PEAK AMPLITUDE:", round(peak, 4))
    print("OUTPUT:", output)
    print("PASSED")

    del generation, desc, text

print("\n" + "=" * 60)
print("MULTI-VOICE TEST SUMMARY")
print("=" * 60)
print("TOTAL SAMPLES:", len(tests))
print("TOTAL TIME:", round(time.time() - total_start, 2))
print("PEAK VRAM MB:", round(
    torch.cuda.max_memory_allocated() / 1024**2, 2
))
print("TOONFORGE MULTI-VOICE TEST SUCCESS")