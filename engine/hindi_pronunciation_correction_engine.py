import re
import unicodedata


class HindiPronunciationCorrectionEngine:

    LOANWORDS = {
        "college": "कॉलेज",
        "school": "स्कूल",
        "teacher": "टीचर",
        "student": "स्टूडेंट",
        "homework": "होमवर्क",
        "exam": "एग्ज़ाम",
        "class": "क्लास",
        "office": "ऑफिस",
        "doctor": "डॉक्टर",
        "hospital": "हॉस्पिटल",
        "computer": "कंप्यूटर",
        "phone": "फ़ोन",
        "mobile": "मोबाइल",
        "laptop": "लैपटॉप",
        "project": "प्रोजेक्ट",
        "meeting": "मीटिंग",
        "game": "गेम",
        "gaming": "गेमिंग",
        "video": "वीडियो",
        "internet": "इंटरनेट",
        "time": "टाइम",
        "late": "लेट",
        "traffic": "ट्रैफ़िक",
        "bus": "बस",
        "interview": "इंटरव्यू",
        "result": "रिज़ल्ट",
        "marks": "मार्क्स",
        "sir": "सर",
        "madam": "मैडम",
        "sorry": "सॉरी",
        "please": "प्लीज़",
        "hello": "हेलो",
        "okay": "ओके",
        "password": "पासवर्ड",
        "message": "मैसेज",
        "camera": "कैमरा",
        "battery": "बैटरी",
        "charger": "चार्जर",
        "ticket": "टिकट",
        "lunch": "लंच",
        "party": "पार्टी",
        "train": "ट्रेन",
        "manager": "मैनेजर",
        "file": "फ़ाइल",
        "number": "नंबर",
        "test": "टेस्ट",
        "python": "पाइथन",
        "youtube": "यूट्यूब",
        "google": "गूगल",
        "whatsapp": "व्हाट्सऐप"
    }

    ABBREVIATIONS = {
        "AI": "ए आई",
        "API": "ए पी आई",
        "CPU": "सी पी यू",
        "GPU": "जी पी यू",
        "USB": "यू एस बी",
        "IT": "आई टी",
        "PDF": "पी डी एफ",
        "ATM": "ए टी एम",
        "OTP": "ओ टी पी",
        "GPS": "जी पी एस",
        "HTML": "एच टी एम एल",
        "CSS": "सी एस एस"
    }

    HINDI_VARIANTS = {
        "नम्बर": "नंबर",
        "कम्प्यूटर": "कंप्यूटर",
        "डाक्टर": "डॉक्टर",
        "स्कुल": "स्कूल",
        "कालेज": "कॉलेज",
        "मोबाईल": "मोबाइल"
    }

    TOKEN_PATTERN = re.compile(
        r"[\u0900-\u0963\u0971-\u097F]+"
        r"|[A-Za-z]+(?:'[A-Za-z]+)?"
    )

    @classmethod
    def correct(
        cls,
        text,
        language="hi",
        enabled=True,
        convert_loanwords=True
    ):

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty dialogue")

        if language not in {"hi", "en"}:
            raise ValueError("Unsupported language")

        if not enabled or language != "hi":

            return {
                "source": text,
                "text": text,
                "enabled": False,
                "modified": False,
                "corrections": 0,
                "word_reports": [],
                "review_required": False
            }

        normalized = unicodedata.normalize(
            "NFC", text
        )

        variants = {
            unicodedata.normalize("NFC", key):
            unicodedata.normalize("NFC", value)
            for key, value in cls.HINDI_VARIANTS.items()
        }

        reports = []
        unknown_words = []

        def replace(match):

            original = match.group()
            replacement = original
            reason = "preserved"

            if original in variants:

                replacement = variants[original]
                reason = "hindi_spelling_correction"

            elif (
                convert_loanwords
                and original in cls.ABBREVIATIONS
            ):

                replacement = cls.ABBREVIATIONS[
                    original
                ]

                reason = "abbreviation_pronunciation"

            elif (
                convert_loanwords
                and original.lower() in cls.LOANWORDS
            ):

                replacement = cls.LOANWORDS[
                    original.lower()
                ]

                reason = "loanword_pronunciation"

            elif (
                convert_loanwords
                and original.isascii()
                and original.isalpha()
            ):

                unknown_words.append(original)
                reason = "unknown_word_preserved"

            if replacement != original:

                reports.append({
                    "source": original,
                    "text": replacement,
                    "reason": reason
                })

            return replacement

        result = cls.TOKEN_PATTERN.sub(
            replace,
            normalized
        )

        result = unicodedata.normalize(
            "NFC", result
        )

        return {
            "source": text,
            "text": result,
            "enabled": True,
            "modified": result != text,
            "corrections": len(reports),
            "word_reports": reports,
            "unknown_words": list(
                dict.fromkeys(unknown_words)
            ),
            "review_required": bool(unknown_words)
        }
