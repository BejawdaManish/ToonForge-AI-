import json
import re
import urllib.request

from hinglish_pronunciation_engine import (
    natural_hinglish,
    refine_word
)


HINDI_WORD = re.compile(
    r"[\u0900-\u0963\u0971-\u097F]+"
)

ROMAN_WORD = re.compile(r"[A-Za-z]+")


def request_refinements(words, model="qwen2.5:7b"):

    candidates = {
        word: refine_word(word)
        for word in words
    }

    prompt = (
        "You are a Hindi-to-Hinglish transliteration engine.\n"
        "Correct the Roman spelling of each Hindi word.\n"
        "Do not translate Hindi words into English.\n"
        "Restore English spelling for English loanwords.\n"
        "Preserve pronunciation and lexical identity.\n"
        "Return exactly one Roman word per Hindi word.\n"
        "Use ASCII letters only.\n"
        "Return a JSON object with the same Hindi keys.\n"
        "Do not add or remove keys.\n"
        "Examples:\n"
        '{"उठना":"uthna","क्रिकेट":"cricket",'
        '"आपका":"aapka","आ":"aa"}\n'
        "Correct these candidates:\n"
        + json.dumps(candidates, ensure_ascii=False)
    )

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "keep_alive": "5m",
        "options": {
            "temperature": 0,
            "seed": 42,
            "num_predict": 2048
        }
    }

    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(
        request, timeout=180
    ) as response:

        result = json.loads(
            response.read().decode("utf-8")
        )

    refined = json.loads(result["response"])

    if not isinstance(refined, dict):
        raise ValueError("Invalid refinement response")

    if set(refined) != set(candidates):
        raise ValueError("Vocabulary key mismatch")

    for word, value in refined.items():

        if not isinstance(value, str):
            raise ValueError("Invalid word type")

        if not ROMAN_WORD.fullmatch(value):
            raise ValueError(
                f"Invalid Roman word: {word}"
            )

    return refined


def hybrid_hinglish(text, model="qwen2.5:7b"):

    baseline = natural_hinglish(text)

    words = list(dict.fromkeys(
        HINDI_WORD.findall(text)
    ))

    if not words:
        return {
            "text": baseline,
            "baseline": baseline,
            "backend": "deterministic",
            "review_required": False,
            "refinements": {}
        }

    try:

        refined = request_refinements(words, model)

        result = HINDI_WORD.sub(
            lambda match: refined[match.group()],
            text
        )

        result = result.replace("\u0964", ".")
        result = result.replace("\u0965", ".")

        for index in range(10):
            result = result.replace(
                chr(0x0966 + index),
                str(index)
            )

        result = " ".join(result.split())

        if not result.isascii():
            raise ValueError("Non-ASCII subtitle")

        return {
            "text": result,
            "baseline": baseline,
            "backend": "hybrid",
            "review_required": True,
            "refinements": refined
        }

    except Exception as error:

        return {
            "text": baseline,
            "baseline": baseline,
            "backend": "deterministic_fallback",
            "review_required": True,
            "refinements": {},
            "error": str(error)
        }
