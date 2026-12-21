from pathlib import Path
import math
import time

from speech_normalization_engine import (
    normalize_speech_text
)

from speech_metrics_engine import (
    calculate_speech_metrics
)

from speech_alignment_engine import align_speech


class SpeechVerificationEngine:

    SUPPORTED_LANGUAGES = {"en", "hi"}

    def __init__(
        self,
        model_path=None,
        cpu_threads=4,
        model=None
    ):
        if model is not None:
            self.model = model
            return

        from faster_whisper import WhisperModel

        if model_path is None:
            model_path = self.find_cached_model()

        model_path = Path(model_path)

        if not model_path.is_dir():
            raise FileNotFoundError(model_path)

        self.model = WhisperModel(
            str(model_path),
            device="cpu",
            compute_type="int8",
            cpu_threads=cpu_threads,
            local_files_only=True
        )

    @staticmethod
    def find_cached_model():

        cache = (
            Path.home()
            / ".cache/huggingface/hub"
            / "models--Systran--faster-whisper-small"
            / "snapshots"
        )

        required = (
            "model.bin",
            "config.json",
            "tokenizer.json",
            "vocabulary.txt"
        )

        if not cache.is_dir():
            raise FileNotFoundError(cache)

        for folder in sorted(cache.iterdir()):

            if all(
                (folder / name).is_file()
                and (folder / name).stat().st_size > 0
                for name in required
            ):
                return folder

        raise FileNotFoundError(
            "No complete Whisper model found"
        )

    def verify_dialogue(
        self,
        audio_path,
        expected,
        language="hi"
    ):
        if language not in self.SUPPORTED_LANGUAGES:
            raise ValueError("Unsupported language")

        if not normalize_speech_text(expected):
            raise ValueError("Expected speech is empty")

        audio_path = Path(audio_path)

        if not audio_path.is_file():
            raise FileNotFoundError(audio_path)

        if audio_path.stat().st_size == 0:
            raise ValueError("Audio file is empty")

        start = time.perf_counter()

        segments, info = self.model.transcribe(
            str(audio_path),
            language=language,
            task="transcribe",
            beam_size=5,
            temperature=0.0,
            vad_filter=False,
            condition_on_previous_text=False,
            word_timestamps=True
        )

        segments = list(segments)

        transcript = " ".join(
            segment.text.strip()
            for segment in segments
        ).strip()

        words = []

        for segment in segments:
            for word in segment.words or []:

                probability = float(word.probability)

                words.append({
                    "word": word.word.strip(),
                    "start": round(float(word.start), 4),
                    "end": round(float(word.end), 4),
                    "probability": (
                        round(probability, 6)
                        if math.isfinite(probability)
                        else None
                    )
                })

        probabilities = [
            word["probability"]
            for word in words
            if word["probability"] is not None
        ]

        confidence = (
            sum(probabilities) / len(probabilities)
            if probabilities else None
        )

        metrics = calculate_speech_metrics(
            expected,
            transcript
        )

        alignment = align_speech(
            expected,
            transcript
        )

        assert (
            metrics["word_errors"]
            == alignment["total_errors"]
        )

        reasons = []

        if not normalize_speech_text(transcript):
            status = "NO_SPEECH_DETECTED"
            reasons.append("Empty transcription")

        elif metrics["exact_match"]:
            status = "EXACT_MATCH"

        elif metrics["compact_match"]:
            status = "REVIEW_REQUIRED"
            reasons.append("Word boundary difference")

        else:
            status = "REVIEW_REQUIRED"

            if alignment["deletions"]:
                reasons.append(
                    "Possible missing words"
                )

            if alignment["substitutions"]:
                reasons.append(
                    "Possible incorrect words"
                )

            if alignment["insertions"]:
                reasons.append(
                    "Possible additional words"
                )

        return {
            "audio": str(audio_path.resolve()),
            "language": language,
            "expected": expected,
            "transcribed": transcript,
            "duration": round(float(info.duration), 4),
            "status": status,
            "review_reasons": reasons,
            "mean_word_probability": (
                round(confidence, 6)
                if confidence is not None
                else None
            ),
            "word_timestamps": words,
            "metrics": metrics,
            "alignment": alignment,
            "automatic_regeneration_allowed": False,
            "processing_time": round(
                time.perf_counter() - start, 4
            )
        }
