import time
from pathlib import Path

import torch
import soundfile as sf
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

MODEL = "ai4bharat/indic-parler-tts"

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs" / "indic_parler_test"
OUTPUT.mkdir(parents=True, exist_ok=True)

device = "cuda" if torch.cuda.is_available() else "cpu"
dtype = torch.float16 if device == "cuda" else torch.float32

print("DEVICE:", device)
print("DTYPE:", dtype)

start = time.time()

print("LOADING MODEL...")

model = ParlerTTSForConditionalGeneration.from_pretrained(
    MODEL,
    torch_dtype=dtype,
    attn_implementation="eager",
    local_files_only=True
).to(device).eval()

print("MODEL LOADED")

tokenizer = AutoTokenizer.from_pretrained(
    MODEL,
    local_files_only=True
)

description_tokenizer = AutoTokenizer.from_pretrained(
    model.config.text_encoder._name_or_path
)

prompt = "नमस्ते। आप कैसे हैं?"

description = (
    "A male speaker delivers Hindi speech "
    "with a clear, natural voice and moderate speed. "
    "The recording is clean with no background noise."
)

description_inputs = description_tokenizer(
    description,
    return_tensors="pt"
).to(device)

prompt_inputs = tokenizer(
    prompt,
    return_tensors="pt"
).to(device)

print("GENERATING HINDI AUDIO...")

with torch.inference_mode():
    generation = model.generate(
        input_ids=description_inputs.input_ids,
        attention_mask=description_inputs.attention_mask,
        prompt_input_ids=prompt_inputs.input_ids,
        prompt_attention_mask=prompt_inputs.attention_mask,
        max_new_tokens=256
    )

audio = generation.float().cpu().numpy().squeeze()

output_file = OUTPUT / "hindi_voice_01.wav"

sf.write(
    str(output_file),
    audio,
    model.config.sampling_rate
)

print("OUTPUT:", output_file)
print("SAMPLE RATE:", model.config.sampling_rate)
print("DURATION:", len(audio) / model.config.sampling_rate)
print("EXECUTION TIME:", round(time.time() - start, 2))

if device == "cuda":
    print(
        "PEAK VRAM MB:",
        round(torch.cuda.max_memory_allocated() / 1024**2, 2)
    )

print("TOONFORGE INDIC PARLER TTS SUCCESS")