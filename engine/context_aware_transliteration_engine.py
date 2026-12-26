from hinglish_language_detection_engine import (
    HinglishLanguageDetectionEngine
)


class ContextAwareTransliterationEngine:

    WORDS = dict(zip(
        """
        aap tum tu main mein mai hum
        mujhe tumhe tumhein humein
        mera meri mere tera teri tere
        tumhara tumhari hamara hamari
        kya kyun kyu kaise kaisa kaisi
        kab kahan kahaan kaun kitna
        hai hain ho hoon hun tha thi the
        nahi nahin haan han
        aaj kal abhi phir
        bahut bohot achha accha
        chahiye chalo karo karna
        raha rahi rahe gaya gayi gaye
        jana jaana aana
        bhai yaar namaste
        lekin agar isliye
        aur ya toh
        se ko ka ki ke
        wala wali wale
        batao dekho suno
        samajh madad dhanyavaad
        shukriya maaf
        """.split(),
        """
        आप तुम तू मैं में मैं हम
        मुझे तुम्हें तुम्हें हमें
        मेरा मेरी मेरे तेरा तेरी तेरे
        तुम्हारा तुम्हारी हमारा हमारी
        क्या क्यों क्यों कैसे कैसा कैसी
        कब कहाँ कहाँ कौन कितना
        है हैं हो हूँ हूँ था थी थे
        नहीं नहीं हाँ हाँ
        आज कल अभी फिर
        बहुत बहुत अच्छा अच्छा
        चाहिए चलो करो करना
        रहा रही रहे गया गई गए
        जाना जाना आना
        भाई यार नमस्ते
        लेकिन अगर इसलिए
        और या तो
        से को का की के
        वाला वाली वाले
        बताओ देखो सुनो
        समझ मदद धन्यवाद
        शुक्रिया माफ़
        """.split(),
        strict=True
    ))

    CONTEXTUAL_WORDS = frozenset({
        "main", "mai", "tu", "ho", "hun",
        "han", "ya", "se", "ko",
        "ka", "ki", "ke", "the"
    })

    @classmethod
    def transliterate(cls, text, enabled=True):

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty dialogue")

        if not enabled:
            return {
                "source": text,
                "text": text,
                "enabled": False,
                "modified": False,
                "converted_words": 0,
                "review_required": False,
                "word_reports": []
            }

        detection = HinglishLanguageDetectionEngine.detect(
            text
        )

        normalized = detection["normalized_text"]
        tokens = detection["tokens"]

        hindi_context = detection["language"] in {
            "hindi",
            "roman_hindi",
            "roman_hinglish",
            "mixed_hinglish",
            "mixed_uncertain"
        }

        parts = []
        reports = []
        cursor = 0
        converted = 0
        review = False

        for index, token in enumerate(tokens):

            original = token["text"]
            word = original.lower()
            category = token["language"]

            replacement = original
            reason = "preserved"

            neighbors = tokens[
                max(0, index - 2):index
            ] + tokens[index + 1:index + 3]

            nearby_hindi = any(
                item["language"] in {
                    "roman_hindi", "devanagari"
                }
                for item in neighbors
            )

            nearby_english = any(
                item["language"] == "english"
                for item in neighbors
            )

            if hindi_context and word in cls.WORDS:

                if word in cls.CONTEXTUAL_WORDS:

                    if nearby_hindi and not nearby_english:

                        replacement = cls.WORDS[word]
                        reason = "contextual_conversion"

                    else:

                        reason = "ambiguous_preserved"
                        review = True

                elif category == "roman_hindi":

                    replacement = cls.WORDS[word]
                    reason = "dictionary_conversion"

            elif category in {"unknown", "ambiguous"}:

                reason = "review_required"
                review = True

            if replacement != original:
                converted += 1

            parts.append(
                normalized[cursor:token["start"]]
            )

            parts.append(replacement)

            cursor = token["end"]

            reports.append({
                "source": original,
                "text": replacement,
                "language": category,
                "reason": reason
            })

        parts.append(normalized[cursor:])

        result = "".join(parts)

        return {
            "source": text,
            "text": result,
            "enabled": True,
            "modified": result != text,
            "language": detection["language"],
            "converted_words": converted,
            "review_required": (
                review or detection["language"] in {
                    "uncertain", "undetermined"
                }
            ),
            "word_reports": reports
        }
