import re
import time

from unified_hinglish_engine import generate_hinglish

cases = [
    ("Programming", "मुझे Python और Java सीखना है।"),
    ("Brand names", "मैंने ASUS और NVIDIA का laptop देखा।"),
    ("Hardware", "मेरा RTX 3050 GPU काम कर रहा है।"),
    ("Technical terms", "आज Machine Learning की class है।"),
    ("Abbreviations", "मुझे AI और IoT पसंद हैं।"),
    ("Case sensitivity", "OpenAI और GitHub अच्छे हैं।"),
    ("Hyphenated words", "मेरा Wi-Fi काम नहीं कर रहा है।"),
    ("Programming symbols", "मुझे C++ और C# सीखना है।"),
    ("Version numbers", "मैं Python 3.12.6 इस्तेमाल करता हूं।"),
    ("Currency", "इसकी कीमत Rs. 500 है।"),
    ("Percentage", "मेरा score 95% है।"),
    ("Time", "आज meeting 10:30 AM पर है।"),
    ("Resolution", "वीडियो 720x1280 में बनाओ।"),
    ("Email", "मेरा email student@example.com है।"),
    ("URL", "तुम https://example.com खोलो।"),
    ("File name", "मुझे final_video.mp4 भेजो।"),
    ("File path", r"फाइल C:\Users\Asus\video.mp4 में है।"),
    ("Social media", "मुझे @ToonForge और #Shorts पसंद हैं।"),
    ("Repeated English", "Python Python बहुत अच्छा है।"),
    ("Mixed numbers", "मेरे पास 16GB RAM और 512GB SSD है।"),
    ("Decimal numbers", "मेरा CGPA 7.60 है।"),
    ("English only", "Sir, I completed my assignment."),
    ("Parentheses", "मुझे Artificial Intelligence (AI) पसंद है।"),
    ("Product names", "मैंने ChatGPT Plus इस्तेमाल किया।"),
    ("Underscore", "मुझे character_01.blend फाइल चाहिए।"),
    ("Slash", "मुझे input/output समझना है।"),
    ("Technical symbols", "मुझे HTML/CSS और Node.js सीखना है।"),
    ("Ampersand", "आज Research & Development की meeting है।"),
    ("Unicode currency", "इसकी कीमत ₹500 है।"),
    ("Unicode punctuation", "आज “Python” की class है।"),
]

TOKEN_PATTERN = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9_@.+#:/\\%-]*"
)

started = time.perf_counter()

passed = 0
failed = 0

for index, (category, source) in enumerate(cases, 1):

    print("=" * 65)
    print("TEST:", index)
    print("CATEGORY:", category)
    print("SOURCE:", source)

    try:

        result = generate_hinglish(
            source,
            use_ai=False
        )

        output = result["text"]

        original_tokens = TOKEN_PATTERN.findall(source)
        output_tokens = TOKEN_PATTERN.findall(output)

        position = 0
        missing = []

        for token in original_tokens:

            try:
                position = output_tokens.index(
                    token,
                    position
                ) + 1

            except ValueError:
                missing.append(token)

        print("OUTPUT:", output)
        print("ORIGINAL TOKENS:", original_tokens)
        print("MISSING TOKENS:", missing)

        assert not missing, "English token corruption"
        assert output.isascii()
        assert output.strip()

        passed += 1

        print("STATUS: PASSED")

    except Exception as error:

        failed += 1

        print("STATUS: FAILED")
        print("ERROR:", error)

print("=" * 65)
print("ENGLISH PRESERVATION BASELINE SUMMARY")
print("=" * 65)
print("TOTAL CASES:", len(cases))
print("PASSED:", passed)
print("FAILED:", failed)
print("PRESERVATION RATE:", round(
    passed * 100 / len(cases), 2
))
print("EXECUTION TIME:", round(
    time.perf_counter() - started, 4
))
print("=" * 65)
