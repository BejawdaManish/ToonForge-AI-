import re
import unicodedata


class HinglishLanguageDetectionEngine:

    HINDI_WORDS = frozenset("""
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
        ji aaya aaye aayi
        launga laaunga laungi laaungi
        jaunga jaaunga jaungi jaaungi
        karunga karungi karenge
        mila mili mile
        lekar leke
        dena lena diya liya
        lana laana laya laaye
        jaana jaakar
        aakar aake
        padhna padhai padho
        likhna likho likha
        bolna bolo bola
        kehna kaha kahi
        samajhna samjha samjhi
        poochna puchna poocha
        ruko rukna ruk
        dekha dekhna
        suna sunna
        khana peena
        ghar dost dosti
        sach jhooth
        galti galat sahi
        zaroor bilkul
        thoda thodi zyada
        pehle baad dobara
        ab tab jab
        yahan yahaan wahan wahaan
        andar bahar upar neeche
        apna apni apne
        sab sabhi kuch
        koi koyi
        kyunki isliye
        chalo chale chali
        hoga hogi honge
        sakta sakti sakte
        paunga paungi
        chuka chuki chuke
    """.split())

    AMBIGUOUS_WORDS = frozenset({
        "main", "me", "is", "to", "the",
        "or", "may", "he", "ho", "hi",
        "no", "so", "ya", "se", "ka",
        "ki", "ke", "ko", "tu", "mai",
        "han", "hun"
    })

    ENGLISH_WORDS = frozenset("""
        i you your we our they their
        am are was were have has
        this that these those
        what why when where how
        please thanks thank sorry
        hello good morning evening
        can could would should
        will must do does did
        not never always
        go come help tell know
        today tomorrow yesterday
        very really want need
        college school teacher student
        homework exam class office
        doctor hospital computer
        phone laptop project meeting
        game gaming video internet
        time late traffic bus
        interview result marks
        yes okay fine great
        sir madam maam
        principal classroom
        lesson question answer
        book notebook pen pencil
        assignment attendance
        exam test teacher
        breakfast lunch dinner
        friend family
        manager employee
        work task deadline
        train station ticket
    """.split())

    TOKEN_PATTERN = re.compile(
        r"[\u0900-\u0963\u0971-\u097F]+"
        r"|[A-Za-z]+(?:'[A-Za-z]+)?"
        r"|[0-9\u0966-\u096F]+"
    )

    @classmethod
    def classify_token(cls, token):

        if re.search(
            r"[\u0904-\u0939\u0958-\u0961]",
            token
        ):
            return "devanagari"

        if token.isdecimal():
            return "number"

        word = token.lower()

        if word in cls.AMBIGUOUS_WORDS:
            return "ambiguous"

        if word in cls.HINDI_WORDS:
            return "roman_hindi"

        if word in cls.ENGLISH_WORDS:
            return "english"

        return "unknown"

    @classmethod
    def detect(cls, text, enabled=True):

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty dialogue")

        if not enabled:
            return {
                "source": text,
                "enabled": False,
                "language": "undetermined",
                "tokens": []
            }

        normalized = unicodedata.normalize("NFC", text)

        tokens = [
            {
                "text": match.group(),
                "start": match.start(),
                "end": match.end(),
                "language": cls.classify_token(
                    match.group()
                )
            }
            for match in cls.TOKEN_PATTERN.finditer(
                normalized
            )
        ]

        counts = {
            category: 0
            for category in (
                "devanagari",
                "roman_hindi",
                "english",
                "ambiguous",
                "unknown",
                "number"
            )
        }

        for token in tokens:
            counts[token["language"]] += 1

        devanagari = counts["devanagari"]
        roman = counts["roman_hindi"]
        english = counts["english"]

        if devanagari:

            if roman or english:
                language = "mixed_hinglish"
            elif counts["unknown"] or counts["ambiguous"]:
                language = "mixed_uncertain"
            else:
                language = "hindi"

        elif roman and english:
            language = "roman_hinglish"

        elif roman >= 2:
            language = "roman_hindi"

        elif roman == 1 and len(tokens) == 1:
            language = "roman_hindi"

        elif roman:
            language = "uncertain"

        elif english:
            language = "english"

        else:
            language = "undetermined"

        return {
            "source": text,
            "normalized_text": normalized,
            "enabled": True,
            "language": language,
            "tokens": tokens,
            "counts": counts,
            "review_required": (
                counts["unknown"] > 0
                or counts["ambiguous"] > 0
                or language in {
                    "uncertain",
                    "mixed_uncertain",
                    "undetermined"
                }
            )
        }
