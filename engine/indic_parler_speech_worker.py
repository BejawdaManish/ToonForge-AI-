import argparse
import os
import json
import time
import wave

from pathlib import Path

import numpy as np
import torch

from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer


MODEL = "ai4bharat/indic-parler-tts"

VOICES = {
    "A": "Aman",
    "B": "Rani"
}

EMOTIONS = {
    "neutral": "calm and conversational",
    "happy": "cheerful, playful and expressive",
    "sad": "soft and emotional",
    "angry": "strict, confident and expressive",
    "surprised": "surprised and energetic",
    "confused": "hesitant and confused"
}


def generate(
    story_path,
    output,
    line_index=None,
    seed_offset=0
):

    story = json.loads(
        story_path.read_text(encoding="utf-8-sig")
    )

    dialogue = story["dialogue"]

    if not dialogue:
        raise ValueError("Empty dialogue")

    if line_index is not None:
        if not 0 <= line_index < len(dialogue):
            raise ValueError("Invalid dialogue index")

    if not 0 <= seed_offset <= 1000000:
        raise ValueError("Invalid seed offset")

    selected = (
        list(enumerate(dialogue))
        if line_index is None
        else [(line_index, dialogue[line_index])]
    )

    voices = story.get("voices", VOICES)

    if not isinstance(voices, dict):
        raise ValueError("Invalid voice configuration")

    if set(voices) != {"A", "B"}:
        raise ValueError("Both speaker voices are required")

    allowed = {"Aman", "Rohit", "Rani", "Divya"}

    if any(
        not isinstance(voice, str) or voice not in allowed
        for voice in voices.values()
    ):
        raise ValueError("Unsupported Hindi voice")

    if voices["A"] == voices["B"]:
        raise ValueError("Speaker voices must be distinct")

    print("VOICE A:", voices["A"])
    print("VOICE B:", voices["B"])

    assert torch.cuda.is_available(), "CUDA unavailable"

    output.mkdir(parents=True, exist_ok=False)

    started = time.perf_counter()

    print("=" * 60)
    print("TOONFORGE INDIC PARLER SPEECH WORKER")
    print("=" * 60)

    print("TITLE:", story["title"])
    print("GPU:", torch.cuda.get_device_name(0))

    model = (
        ParlerTTSForConditionalGeneration
        .from_pretrained(
            MODEL,
            torch_dtype=torch.float16,
            attn_implementation="eager",
            local_files_only=True
        )
        .to("cuda")
        .eval()
    )

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL,
        local_files_only=True
    )

    description_tokenizer = AutoTokenizer.from_pretrained(
        model.config.text_encoder._name_or_path,
        local_files_only=True
    )

    rate = model.config.sampling_rate

    report = []

    for index, line in selected:

        speaker = line["speaker"]
        text = line["text"]

        speech_text = text

        speech_preparation_enabled = (
            os.getenv(
                "TOONFORGE_HINDI_HINGLISH_SPEECH", "0"
            ) == "1"
        )

        preparation = None

        if speech_preparation_enabled:

            from mixed_language_speech_delivery_engine import (
                MixedLanguageSpeechDeliveryEngine
            )

            preparation = (
                MixedLanguageSpeechDeliveryEngine.prepare(
                    text,
                    language="hi",
                    backend="indic-parler"
                )
            )

            speech_text = preparation["speech_text"]

            print(
                "HINDI HINGLISH PREPARATION:",
                preparation["modified"],
                "| REVIEW:",
                preparation["review_required"]
            )

            if preparation["review_required"]:

                print(
                    "UNRESOLVED WORDS:",
                    preparation["unresolved_words"]
                )
        emotion = line["emotion"]

        voice = voices[speaker]

        style = EMOTIONS.get(
            emotion,
            EMOTIONS["neutral"]
        )

        personalities = {
            "Aman": (
                "A young male voice with a natural, casual "
                "conversational speaking style. Curious and "
                "expressive, with changing pitch and natural "
                "questioning intonation."
            ),
            "Rohit": (
                "A young male voice with a playful, confident "
                "and mischievous conversational speaking style. "
                "Lively intonation and relaxed comedic delivery."
            )
        }

        delivery = {
            "neutral": "Relaxed speech with natural rhythm.",
            "happy": "Cheerful speech with lively pitch variation.",
            "confused": "Hesitant speech with questioning intonation.",
            "surprised": "Animated speech with expressive emphasis.",
            "angry": "Firm speech with strong emotional emphasis.",
            "sad": "Gentle speech with a slower emotional rhythm."
        }

        description = (
            f"{voice} speaks Hindi. "
            + personalities.get(voice, style)
            + " "
            + delivery.get(emotion, delivery["neutral"])
            + " Clear audio with no background noise."
        )

        print("VOICE DESCRIPTION:", description)

        desc = description_tokenizer(
            description,
            return_tensors="pt"
        ).to("cuda")

        prompt = tokenizer(
            speech_text,
            return_tensors="pt"
        ).to("cuda")

        line_started = time.perf_counter()

        accepted = False

        for attempt in range(1, 5):

            torch.manual_seed(
                1000 + index * 100 + attempt + seed_offset
            )

            with torch.inference_mode():

                generated = model.generate(
                    input_ids=desc.input_ids,
                    attention_mask=desc.attention_mask,
                    prompt_input_ids=prompt.input_ids,
                    prompt_attention_mask=prompt.attention_mask,
                    max_new_tokens=512,
                    do_sample=True,
                    temperature=1.0
                )

            audio = (
                generated.detach()
                .float()
                .cpu()
                .numpy()
                .squeeze()
            )

            if (
                audio.ndim != 1
                or audio.size == 0
                or not np.isfinite(audio).all()
            ):
                print("RETRY: Invalid audio")
                continue

            duration = len(audio) / rate

            peak = float(np.max(np.abs(audio)))

            rms = float(
                20 * np.log10(
                    max(
                        np.sqrt(np.mean(audio ** 2)),
                        1e-10
                    )
                )
            )

            minimum = max(
                0.8,
                len(speech_text.split()) * 0.16
            )

            if not (
                minimum <= duration <= 10
                and peak >= 0.25
                and rms >= -30
            ):

                print(
                    "RETRY:", index,
                    "| DURATION:", round(duration, 2),
                    "| PEAK:", round(peak, 3),
                    "| RMS:", round(rms, 2)
                )

                continue

            accepted = True
            break

        if not accepted:

            raise RuntimeError(
                f"Speech generation failed: line {index}"
            )

        destination = output / f"line_{index}_raw.wav"

        pcm = np.round(
            np.clip(audio, -1, 1) * 32767
        ).astype("<i2")

        with wave.open(str(destination), "wb") as wav:

            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(pcm.tobytes())

        elapsed = time.perf_counter() - line_started

        report.append({
            "index": index,
            "speaker": speaker,
            "voice": voice,
            "text": text,
            **(
                {
                    "speech_text": speech_text,
                    "speech_preparation": preparation
                }
                if preparation is not None
                else {}
            ),
            "emotion": emotion,
            "audio": destination.name,
            "duration": duration,
            "peak": peak,
            "rms_dbfs": rms,
            "attempts": attempt,
            "seed": 1000 + index * 100 + attempt + seed_offset,
            "seed_offset": seed_offset,
            "generation_time": elapsed
        })

        print(
            "LINE:", index,
            "| VOICE:", voice,
            "| EMOTION:", emotion,
            "| DURATION:", round(duration, 3),
            "| ATTEMPTS:", attempt,
            "| PASSED"
        )

    summary = {
        "voice_backend": "indic-parler-tts",
        "sample_rate": rate,
        "total_lines": len(report),
        "generation_mode": (
            "FULL" if line_index is None else "SINGLE"
        ),
        "selected_line_index": line_index,
        "seed_offset": seed_offset,
        "total_duration": sum(
            item["duration"] for item in report
        ),
        "generation_time": time.perf_counter() - started,
        "peak_gpu_memory_mb": (
            torch.cuda.max_memory_allocated() / 1024**2
        ),
        "lines": report
    }

    (output / "voice_report.json").write_text(
        json.dumps(
            summary,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("=" * 60)
    print("INDIC PARLER SPEECH SUMMARY")
    print("=" * 60)
    print("TOTAL LINES:", len(report))
    print("SAMPLE RATE:", rate)
    print("SPEECH DURATION:", round(
        summary["total_duration"], 3
    ))
    print("EXECUTION TIME:", round(
        summary["generation_time"], 3
    ))
    print("PEAK GPU ALLOCATION MB:", round(
        summary["peak_gpu_memory_mb"], 2
    ))
    print("FAILED: 0")
    print("TOONFORGE INDIC PARLER WORKER SUCCESS")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--story", required=True)
    parser.add_argument("--output", required=True)

    parser.add_argument(
        "--line-index",
        type=int,
        default=None
    )

    parser.add_argument(
        "--seed-offset",
        type=int,
        default=0
    )

    args = parser.parse_args()

    generate(
        Path(args.story),
        Path(args.output),
        line_index=args.line_index,
        seed_offset=args.seed_offset
    )
