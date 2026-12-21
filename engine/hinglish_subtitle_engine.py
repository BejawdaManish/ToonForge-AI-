import json
import re
import unicodedata
import urllib.request

from subtitle_text_engine import (
    resolve_subtitle_text,
    format_subtitle
)


def normalize_hinglish(text):

    replacements = {
        "\u0902": "n",
        "\u0901": "n",
        "\u0964": ".",
        "\u0965": ".",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",
        "\u00a0": " ",
        "\u200b": "",
        "\ufeff": ""
    }

    for source, target in replacements.items():
        text = text.replace(source, target)

    text = unicodedata.normalize("NFKD", text)

    text = "".join(
        char for char in text
        if not (
            unicodedata.combining(char)
            and ord(char) in range(0x0300, 0x0370)
        )
    )

    return " ".join(text.split())


def convert_to_hinglish(
    text,
    model="qwen2.5:7b",
    max_attempts=3
):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty dialogue")

    last_error = None

    for attempt in range(1, max_attempts + 1):

        prompt = (
            "Convert Hindi dialogue into natural Hinglish.\n"
            "Use ASCII English letters and punctuation only.\n"
            "Do not use any Devanagari characters or marks.\n"
            "Preserve every spoken word.\n"
            "Do not translate into English.\n"
            "Example: Sir, isiliye toh darr raha hoon.\n"
            "Return only the converted dialogue.\n\n"
            f"Dialogue: {text}"
        )

        if last_error:
            prompt += (
                "\nPrevious response failed validation. "
                "Correct all non-ASCII characters."
            )

        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": 0,
            "options": {
                "temperature": 0 if attempt == 1 else 0.2,
                "seed": 1000 + attempt,
                "num_predict": 128
            }
        }

        request = urllib.request.Request(
            "http://127.0.0.1:11434/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )

        try:

            with urllib.request.urlopen(
                request, timeout=180
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

            raw = result["response"].strip()
            raw = raw.strip('"').strip("'")

            if "\n" in raw:
                raise ValueError("Multiline model response")

            converted = normalize_hinglish(raw)

            converted = resolve_subtitle_text(
                {
                    "text": text,
                    "subtitle_text": converted
                },
                "hi"
            )

            format_subtitle(converted)

            print(
                f"HINGLISH ATTEMPT {attempt}: PASSED"
            )

            return converted

        except Exception as error:

            last_error = str(error)

            print(
                f"HINGLISH ATTEMPT {attempt}: "
                f"FAILED - {last_error}"
            )

    raise RuntimeError(
        "Hinglish conversion failed after "
        f"{max_attempts} attempts. "
        f"Manual correction required: {last_error}"
    )
