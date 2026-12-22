import json
import unittest

from pathlib import Path
from copy import deepcopy
from unittest.mock import patch

from subtitle_configuration_binding_engine import (
    bind_subtitle_configuration,
    validate_configuration_binding,
    build_engine_fingerprints
)

from subtitle_dependency_fingerprint_engine import (
    canonical_sha256
)

from unified_subtitle_report_engine import (
    build_unified_subtitle_report
)

from unified_presentation_timing_engine import (
    snapshot_episode
)


ROOT = Path("outputs/subtitle_verification")
EPISODE = Path("outputs/episodes/009_repaired")


class ConfigurationBindingTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.sync = json.loads(
            (ROOT / "episode_009_unified_synchronization.json")
            .read_text(encoding="utf-8-sig")
        )

        cls.before = snapshot_episode(EPISODE)

        cls.report = build_unified_subtitle_report(
            EPISODE,
            cls.sync,
            language="hi"
        )

        cls.binding = bind_subtitle_configuration(
            EPISODE,
            cls.sync,
            cls.report,
            language="hi"
        )

    @classmethod
    def tearDownClass(cls):

        if snapshot_episode(EPISODE) != cls.before:
            raise AssertionError(
                "Original production files modified"
            )

    def validate(self, report=None, binding=None, sync=None, **kwargs):

        return validate_configuration_binding(
            EPISODE,
            self.sync if sync is None else sync,
            self.report if report is None else report,
            self.binding if binding is None else binding,
            language="hi",
            **kwargs
        )

    def test_valid_binding(self):

        result = self.validate()

        self.assertTrue(result["valid"])
        self.assertTrue(result["engine_integrity"])
        self.assertTrue(result["configuration_integrity"])
        self.assertTrue(result["dependency_integrity"])
        self.assertTrue(result["subtitle_report_integrity"])

    def test_deterministic_binding(self):

        second = bind_subtitle_configuration(
            EPISODE,
            self.sync,
            self.report,
            language="hi"
        )

        self.assertEqual(self.binding, second)

    def test_deterministic_engine_fingerprints(self):

        self.assertEqual(
            build_engine_fingerprints(),
            build_engine_fingerprints()
        )

    def test_engine_fingerprints_present(self):

        engines = self.binding["engine_fingerprints"]

        self.assertGreater(len(engines), 0)

        self.assertIn(
            "unified_subtitle_report_engine.py",
            engines
        )

        for digest in engines.values():

            self.assertEqual(len(digest), 64)

            int(digest, 16)

    def test_modified_subtitle_text(self):

        report = deepcopy(self.report)

        report["entries"][0]["subtitle_text"] = (
            "Modified subtitle"
        )

        with self.assertRaisesRegex(
            ValueError, "Subtitle report fingerprint mismatch"
        ):
            self.validate(report=report)

    def test_modified_segment(self):

        report = deepcopy(self.report)

        report["entries"][0]["segments"][0]["start_frame"] += 1

        with self.assertRaises(ValueError):
            self.validate(report=report)

    def test_modified_configuration(self):

        report = deepcopy(self.report)

        report["configuration"]["width"] = 1080

        with self.assertRaises(ValueError):
            self.validate(report=report)

    def test_modified_binding_hash(self):

        binding = deepcopy(self.binding)

        binding["binding_sha256"] = "0" * 64

        with self.assertRaises(ValueError):
            self.validate(binding=binding)

    def test_modified_configuration_hash(self):

        binding = deepcopy(self.binding)

        binding["configuration_sha256"] = "0" * 64

        with self.assertRaises(ValueError):
            self.validate(binding=binding)

    def test_modified_dependency_hash(self):

        binding = deepcopy(self.binding)

        binding["dependency_sha256"] = "0" * 64

        with self.assertRaises(ValueError):
            self.validate(binding=binding)

    def test_modified_engine_hash(self):

        binding = deepcopy(self.binding)

        binding["engine_sha256"] = "0" * 64

        with self.assertRaises(ValueError):
            self.validate(binding=binding)

    def test_engine_implementation_change(self):

        engines = build_engine_fingerprints()

        name = next(iter(engines))

        engines[name] = "0" * 64

        with patch(
            "subtitle_configuration_binding_engine.build_engine_fingerprints",
            return_value=engines
        ):

            with self.assertRaisesRegex(
                ValueError, "Subtitle engine implementation changed"
            ):
                self.validate()

    def test_removed_engine(self):

        engines = build_engine_fingerprints()

        engines.pop(next(iter(engines)))

        with patch(
            "subtitle_configuration_binding_engine.build_engine_fingerprints",
            return_value=engines
        ):

            with self.assertRaises(ValueError):
                self.validate()

    def test_added_engine(self):

        engines = build_engine_fingerprints()

        engines["new_subtitle_engine.py"] = "1" * 64

        with patch(
            "subtitle_configuration_binding_engine.build_engine_fingerprints",
            return_value=engines
        ):

            with self.assertRaises(ValueError):
                self.validate()

    def test_style_change(self):

        with self.assertRaises(ValueError):
            self.validate(style="viral")

    def test_mode_change(self):

        with self.assertRaises(ValueError):
            self.validate(mode="hinglish")

    def test_resolution_change(self):

        with self.assertRaises(ValueError):
            self.validate(width=1080, height=1920)

    def test_synchronization_change(self):

        sync = deepcopy(self.sync)

        sync["execution_time"] = (
            sync.get("execution_time", 0) + 1
        )

        with self.assertRaises(ValueError):
            self.validate(sync=sync)

    def test_binding_version_change(self):

        binding = deepcopy(self.binding)

        binding["schema_version"] = "999"

        with self.assertRaises(ValueError):
            self.validate(binding=binding)

    def test_invalid_binding_status(self):

        binding = deepcopy(self.binding)

        binding["status"] = "FAILED"

        with self.assertRaises(ValueError):
            self.validate(binding=binding)

    def test_binding_approval_tampering(self):

        binding = deepcopy(self.binding)

        binding["production_ready"] = True

        with self.assertRaises(ValueError):
            self.validate(binding=binding)

    def test_report_approval_tampering(self):

        report = deepcopy(self.report)

        report["production_ready"] = True

        with self.assertRaises(ValueError):

            bind_subtitle_configuration(
                EPISODE,
                self.sync,
                report,
                language="hi"
            )

    def test_render_approval_tampering(self):

        report = deepcopy(self.report)

        report["render_verified"] = True

        with self.assertRaises(ValueError):

            bind_subtitle_configuration(
                EPISODE,
                self.sync,
                report,
                language="hi"
            )

    def test_recomputed_binding_tampering(self):

        binding = deepcopy(self.binding)

        binding["configuration_sha256"] = "0" * 64

        payload = {
            key: value
            for key, value in binding.items()
            if key not in (
                "binding_sha256",
                "production_ready",
                "status"
            )
        }

        binding["binding_sha256"] = canonical_sha256(
            payload
        )

        with self.assertRaises(ValueError):
            self.validate(binding=binding)

    def test_input_preservation(self):

        original_report = deepcopy(self.report)
        original_sync = deepcopy(self.sync)
        original_binding = deepcopy(self.binding)

        self.validate()

        self.assertEqual(self.report, original_report)
        self.assertEqual(self.sync, original_sync)
        self.assertEqual(self.binding, original_binding)

    def test_production_safety(self):

        result = self.validate()

        self.assertFalse(result["production_ready"])

        self.assertEqual(
            snapshot_episode(EPISODE),
            self.before
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
