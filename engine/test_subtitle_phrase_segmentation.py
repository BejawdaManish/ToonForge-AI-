import unittest

from subtitle_phrase_segmentation_engine import (
    segment_subtitle_phrases,
    boundary_score
)


class SubtitlePhraseSegmentationTests(unittest.TestCase):

    def test_short_dialogue(self):

        result = segment_subtitle_phrases(
            "sir mere paapa ka gussa."
        )

        self.assertEqual(result["total_segments"], 1)
        self.assertTrue(result["segmentation_valid"])

    def test_long_dialogue(self):

        result = segment_subtitle_phrases(
            "This is a very long subtitle containing many "
            "words that must be divided into readable phrases."
        )

        self.assertGreater(result["total_segments"], 1)

    def test_text_preservation(self):

        text = (
            "Mera project complete hai, lekin "
            "abhi testing karna baaki hai."
        )

        result = segment_subtitle_phrases(
            text,
            max_chars_per_line=15
        )

        reconstructed = " ".join(
            item["text"]
            for item in result["segments"]
        )

        self.assertEqual(reconstructed, text)

    def test_english_preservation(self):

        text = "Python 3.12 OpenAI API GPT-4"

        result = segment_subtitle_phrases(
            text,
            max_chars_per_line=12
        )

        self.assertEqual(
            " ".join(
                item["text"]
                for item in result["segments"]
            ),
            text
        )

    def test_word_sequence(self):

        result = segment_subtitle_phrases(
            "one two three four five six seven",
            max_chars_per_line=8
        )

        position = 0

        for segment in result["segments"]:

            self.assertEqual(
                segment["start_word"],
                position
            )

            position = segment["end_word_exclusive"]

        self.assertEqual(position, 7)

    def test_word_count(self):

        result = segment_subtitle_phrases(
            "one two three four five",
            max_chars_per_line=6
        )

        self.assertEqual(
            sum(
                item["word_count"]
                for item in result["segments"]
            ),
            5
        )

    def test_sentence_boundary(self):

        words = ["Hello.", "How", "are", "you?"]

        self.assertGreater(
            boundary_score(words, 1),
            boundary_score(words, 2)
        )

    def test_comma_boundary(self):

        words = ["Hello,", "how", "are", "you?"]

        self.assertGreater(
            boundary_score(words, 1),
            boundary_score(words, 2)
        )

    def test_connector_boundary(self):

        words = ["ready", "lekin", "testing", "pending"]

        self.assertGreater(
            boundary_score(words, 1),
            boundary_score(words, 2)
        )

    def test_dependent_word_boundary(self):

        words = ["mera", "project", "ka", "result"]

        self.assertLess(
            boundary_score(words, 2),
            boundary_score(words, 1)
        )

    def test_maximum_line_width(self):

        result = segment_subtitle_phrases(
            "This subtitle needs several readable segments "
            "for comfortable viewing.",
            max_chars_per_line=15
        )

        for segment in result["segments"]:

            for line in segment["estimated_lines"]:

                self.assertLessEqual(len(line), 15)

    def test_maximum_lines(self):

        result = segment_subtitle_phrases(
            "one two three four five six seven eight nine",
            max_chars_per_line=10,
            max_lines=2
        )

        for segment in result["segments"]:

            self.assertLessEqual(
                len(segment["estimated_lines"]),
                2
            )

    def test_single_line_mode(self):

        result = segment_subtitle_phrases(
            "one two three four five",
            max_chars_per_line=8,
            max_lines=1
        )

        for segment in result["segments"]:

            self.assertEqual(
                len(segment["estimated_lines"]),
                1
            )

    def test_oversized_word(self):

        result = segment_subtitle_phrases(
            "Extraordinary",
            max_chars_per_line=5
        )

        self.assertFalse(result["segmentation_valid"])
        self.assertTrue(result["review_required"])

    def test_oversized_word_preserved(self):

        result = segment_subtitle_phrases(
            "Hello Extraordinary world",
            max_chars_per_line=6
        )

        self.assertEqual(
            " ".join(
                item["text"]
                for item in result["segments"]
            ),
            "Hello Extraordinary world"
        )

    def test_repeated_words(self):

        result = segment_subtitle_phrases(
            "nahi nahi nahi nahi",
            max_chars_per_line=5
        )

        self.assertEqual(result["total_words"], 4)

    def test_whitespace_normalization(self):

        result = segment_subtitle_phrases(
            "Hello    world"
        )

        self.assertEqual(
            result["normalized_text"],
            "Hello world"
        )

    def test_empty_input(self):

        with self.assertRaises(ValueError):
            segment_subtitle_phrases("")

    def test_invalid_input(self):

        with self.assertRaises(ValueError):
            segment_subtitle_phrases(None)

    def test_invalid_width(self):

        with self.assertRaises(ValueError):
            segment_subtitle_phrases(
                "Hello",
                max_chars_per_line=0
            )

    def test_invalid_line_count(self):

        with self.assertRaises(ValueError):
            segment_subtitle_phrases(
                "Hello",
                max_lines=0
            )

    def test_no_fabricated_timing(self):

        result = segment_subtitle_phrases(
            "Mera project complete hai."
        )

        self.assertFalse(result["timing_assigned"])

        for segment in result["segments"]:

            self.assertNotIn("start", segment)
            self.assertNotIn("end", segment)

    def test_production_safety(self):

        result = segment_subtitle_phrases(
            "Hello world"
        )

        self.assertFalse(result["production_ready"])

    def test_deterministic_output(self):

        text = "Mera project complete hai, lekin testing baaki hai."

        self.assertEqual(
            segment_subtitle_phrases(text),
            segment_subtitle_phrases(text)
        )

    def test_stress(self):

        text = (
            "Mera project complete hai lekin "
            "testing karna baaki hai. "
        ) * 100

        result = segment_subtitle_phrases(text)

        self.assertTrue(result["text_preserved"])
        self.assertTrue(result["segmentation_valid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
