import unittest
import time

from unittest.mock import patch

from protected_hinglish_engine import (
    generate_protected_hinglish
)


class FinalEnglishPreservationTests(unittest.TestCase):

    def generate(self, source):

        return generate_protected_hinglish(
            source,
            use_ai=False
        )

    def test_original_baseline_cases(self):

        cases = [
            ("मुझे Python और Java सीखना है।", ["Python", "Java"]),
            ("मैंने ASUS और NVIDIA का laptop देखा।", ["ASUS", "NVIDIA", "laptop"]),
            ("मेरा RTX 3050 GPU काम कर रहा है।", ["RTX 3050 GPU"]),
            ("आज Machine Learning की class है।", ["Machine Learning", "class"]),
            ("मुझे AI और IoT पसंद हैं।", ["AI", "IoT"]),
            ("OpenAI और GitHub अच्छे हैं।", ["OpenAI", "GitHub"]),
            ("मेरा Wi-Fi काम नहीं कर रहा है।", ["Wi-Fi"]),
            ("मुझे C++ और C# सीखना है।", ["C++", "C#"]),
            ("मैं Python 3.12.6 इस्तेमाल करता हूं।", ["Python 3.12.6"]),
            ("इसकी कीमत Rs. 500 है।", ["Rs. 500"]),
            ("मेरा score 95% है।", ["score", "95%"]),
            ("आज meeting 10:30 AM पर है।", ["meeting", "10:30 AM"]),
            ("वीडियो 720x1280 में बनाओ।", ["720x1280"]),
            ("मेरा email student@example.com है।", ["student@example.com"]),
            ("तुम https://example.com खोलो।", ["https://example.com"]),
            ("मुझे final_video.mp4 भेजो।", ["final_video.mp4"]),
            (r"फाइल C:\Users\Asus\video.mp4 में है।", [r"C:\Users\Asus\video.mp4"]),
            ("मुझे @ToonForge और #Shorts पसंद हैं।", ["@ToonForge", "#Shorts"]),
            ("Python Python बहुत अच्छा है।", ["Python Python"]),
            ("मेरे पास 16GB RAM और 512GB SSD है।", ["16GB RAM", "512GB SSD"]),
            ("मेरा CGPA 7.60 है।", ["CGPA", "7.60"]),
            ("Sir, I completed my assignment.", ["Sir, I completed my assignment."]),
            ("मुझे Artificial Intelligence (AI) पसंद है।", ["Artificial Intelligence (AI)"]),
            ("मैंने ChatGPT Plus इस्तेमाल किया।", ["ChatGPT Plus"]),
            ("मुझे character_01.blend फाइल चाहिए।", ["character_01.blend"]),
            ("मुझे input/output समझना है।", ["input/output"]),
            ("मुझे HTML/CSS और Node.js सीखना है।", ["HTML/CSS", "Node.js"]),
            ("आज Research & Development की meeting है।", ["Research & Development"]),
            ("इसकी कीमत ₹500 है।", ["Rs. 500"]),
            ("आज “Python” की class है।", ['"Python"']),
        ]

        passed = 0

        for index, (source, expected) in enumerate(cases, 1):

            with self.subTest(index=index):

                result = self.generate(source)

                output = result["text"]

                position = 0

                for token in expected:

                    position = output.index(
                        token,
                        position
                    ) + len(token)

                self.assertTrue(output.isascii())

                self.assertTrue(
                    result["token_integrity"]["valid"]
                )

                self.assertEqual(
                    result["english_token_count"],
                    result["restored_tokens"]
                )

                passed += 1

                print("CASE:", index)
                print("SOURCE:", source)
                print("FINAL:", output)
                print("STATUS: PASSED")

        print("=" * 60)
        print("BASELINE CASES:", len(cases))
        print("BASELINE PASSED:", passed)

    def test_unseen_technical_content(self):

        cases = [
            "CUDA 12.8",
            "Blender 4.5 LTS",
            "FFmpeg",
            "PyTorch",
            "TensorFlow",
            "FastAPI",
            "Neo4j",
            "MongoDB",
            "REST API",
            "HTTP/2",
            "UTF-8",
            "SHA-256",
            "qwen2.5:7b",
            "192.168.1.1:8501",
            "git push origin v2.0-studio",
            "H.264 + AAC",
            "24kHz",
            "30 FPS",
            "9:16",
            "ToonForge-AI V2.0"
        ]

        for token in cases:

            with self.subTest(token=token):

                result = self.generate(
                    f"मुझे {token} इस्तेमाल करना है।"
                )

                self.assertIn(
                    token,
                    result["text"]
                )

                self.assertTrue(
                    result["token_integrity"]["valid"]
                )

    def test_unicode_normalization(self):

        cases = [
            ("कीमत ₹500 है।", "Rs. 500"),
            ("कीमत €100 है।", "EUR 100"),
            ("कीमत £50 है।", "GBP 50"),
            ("तापमान 30°C है।", "30 deg C"),
            ("वीडियो 720×1280 में है।", "720x1280"),
            ("मेरा score 90–100 है।", "90-100"),
            ("आज “Python” सीखना है।", '"Python"'),
            ("रुको…", "..."),
            ("मान 10±2 है।", "10+/-2"),
        ]

        for source, expected in cases:

            with self.subTest(source=source):

                result = self.generate(source)

                self.assertIn(
                    expected,
                    result["text"]
                )

                self.assertTrue(
                    result["text"].isascii()
                )

    def test_exact_english_token_restoration(self):

        source = (
            "मुझे C++ C# @ToonForge #Shorts "
            "और Python 3.12.6 पसंद हैं।"
        )

        result = self.generate(source)

        expected = [
            "C++",
            "C#",
            "@ToonForge",
            "#Shorts",
            "Python",
            "3.12.6"
        ]

        actual = [
            token["text"]
            for token in result["english_tokens"]
        ]

        self.assertEqual(actual, expected)

        self.assertEqual(
            result["restored_tokens"],
            len(expected)
        )

    def test_english_case_sensitivity(self):

        source = (
            "Python python PYTHON "
            "और GitHub github GITHUB"
        )

        result = self.generate(source)

        self.assertEqual(
            result["text"],
            "Python python PYTHON aur GitHub github GITHUB"
        )

    def test_ai_protected_vocabulary(self):

        with patch(
            "unified_hinglish_engine.request_refinements",
            return_value={"पानी": "water"}
        ) as mocked:

            result = generate_protected_hinglish(
                "Python पानी Java"
            )

            requested_words = mocked.call_args.args[0]

            self.assertEqual(
                requested_words,
                ["पानी"]
            )

            self.assertNotIn(
                "water",
                result["text"]
            )

            self.assertTrue(
                result["token_integrity"]["valid"]
            )

    def test_ai_failure_recovery(self):

        with patch(
            "unified_hinglish_engine.request_refinements",
            side_effect=TimeoutError("AI unavailable")
        ):

            result = generate_protected_hinglish(
                "Python पानी Java"
            )

            self.assertEqual(
                result["backend"],
                "deterministic_fallback"
            )

            self.assertTrue(
                result["token_integrity"]["valid"]
            )

            self.assertIn("Python", result["text"])
            self.assertIn("Java", result["text"])

    def test_unsupported_unicode_rejection(self):

        for source in [
            "Hello \U0001f600",
            "Python \u4e2d\u6587",
            "Java \u041f\u0440\u0438\u0432\u0435\u0442"
        ]:

            with self.assertRaises(ValueError):

                self.generate(source)

    def test_report_integrity(self):

        result = self.generate(
            "आज “Python” की कीमत ₹500 है।"
        )

        self.assertEqual(
            result["normalization_changes"],
            3
        )

        self.assertEqual(
            result["english_token_count"],
            result["restored_tokens"]
        )

        self.assertTrue(
            result["token_integrity"]["valid"]
        )

        self.assertNotIn(
            "TFPROTECTEDTOKEN",
            result["text"]
        )

        self.assertNotIn(
            "TFPROTECTEDTOKEN",
            result["baseline"]
        )

    def test_stress_consistency(self):

        source = (
            "आज Python 3.12.6 और C++ की "
            "class 10:30 AM पर है। "
            "इसकी कीमत ₹500 है।"
        )

        expected = self.generate(source)["text"]

        started = time.perf_counter()

        for _ in range(1000):

            result = self.generate(source)

            self.assertEqual(
                result["text"],
                expected
            )

            self.assertTrue(
                result["token_integrity"]["valid"]
            )

        elapsed = time.perf_counter() - started

        print("=" * 60)
        print("STRESS ITERATIONS: 1000")
        print("EXECUTION TIME:", round(elapsed, 4))
        print("AVERAGE MS:", round(elapsed, 4))
        print("CONSISTENCY: PASSED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
