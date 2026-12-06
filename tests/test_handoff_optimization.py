"""Offline controls for guidance and handoff token optimization."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("orchflows_cli", ROOT / "scripts/orchflows.py")
orchflows = importlib.util.module_from_spec(spec)
spec.loader.exec_module(orchflows)


def result_bundle(*, result="Done.", gaps=None):
    return {
        "result": result,
        "artifacts": ["diff://scripts/orchflows.py"],
        "changed_paths": ["scripts/orchflows.py"],
        "state": {"sha256": "0" * 64},
        "checks": [{
            "name": "focused-tests",
            "outcome": "pass",
            "evidence": "7 tests passed",
        }],
        "gaps": [] if gaps is None else gaps,
        "follow_up": [],
    }


def review_envelope(*, criterion="Keep binding context explicit.", allowed_effects=None):
    return {
        "intended_result": "Review the handoff implementation.",
        "acceptance_criteria": [criterion],
        "candidate": {"state": "sha256:test"},
        "sources": ["diff://handoffs"],
        "evidence": [{"check": "focused-tests", "outcome": "pass"}],
        "guidance": [{"path": "guidance/orchflows.md"}],
        "bounds": {"repair_passes": 0},
        "allowed_effects": ["report-findings"] if allowed_effects is None else allowed_effects,
    }


class HandoffOptimizationTests(unittest.TestCase):
    def test_result_comparison_promotes_shorter_quality_preserving_handoff(self):
        baseline = result_bundle(result="Implemented the complete handoff contract with detailed context.")
        optimized = result_bundle()
        comparison = orchflows.compare_handoff("result", baseline, optimized)
        self.assertTrue(comparison["quality_preserved"])
        self.assertEqual(comparison["promotion"], "promote")
        self.assertGreater(comparison["reduction"]["utf8_bytes"], 0)
        self.assertGreater(comparison["reduction"]["approx_tokens"], 0)

    def test_result_comparison_blocks_changed_artifacts_checks_gaps_or_follow_up(self):
        baseline = result_bundle()
        changes = (
            {"artifacts": ["diff://other.py"]},
            {"changed_paths": ["other.py"]},
            {"checks": []},
            {"gaps": ["Evidence omitted."]},
            {"follow_up": ["Run another check."]},
        )
        for change in changes:
            with self.subTest(change=change):
                degraded = {**baseline, **change}
                comparison = orchflows.compare_handoff("result", baseline, degraded)
                self.assertFalse(comparison["quality_preserved"])
                self.assertEqual(comparison["promotion"], "block")

    def test_result_comparison_allows_narrative_result_text_to_be_shortened(self):
        baseline = result_bundle(result="This is a detailed narrative.")
        optimized = result_bundle(result="Done.")
        comparison = orchflows.compare_handoff("result", baseline, optimized)
        self.assertTrue(comparison["quality_preserved"])
        self.assertEqual(comparison["promotion"], "promote")

    def test_review_comparison_requires_every_binding_field_to_match(self):
        baseline = review_envelope()
        optimized = review_envelope()
        comparison = orchflows.compare_handoff("review", baseline, optimized)
        self.assertTrue(comparison["quality_preserved"])
        self.assertEqual(comparison["promotion"], "block")

        degraded = review_envelope(criterion="A weaker criterion.")
        comparison = orchflows.compare_handoff("review", baseline, degraded)
        self.assertFalse(comparison["quality_preserved"])
        self.assertEqual(comparison["promotion"], "block")

    def test_malformed_handoffs_fail_loudly(self):
        with self.assertRaisesRegex(ValueError, "Missing result bundle fields"):
            orchflows.validate_result_bundle({"result": "Incomplete"})
        with self.assertRaisesRegex(ValueError, "Missing review envelope fields"):
            orchflows.validate_review_envelope({"intended_result": "Incomplete"})
        with self.assertRaisesRegex(ValueError, "Handoff kind must be result or review"):
            orchflows.compare_handoff("unknown", {}, {})

    def test_metrics_are_deterministic_and_reported_in_bytes_and_approx_tokens(self):
        value = result_bundle(result="Deterministic value.")
        comparison = orchflows.compare_handoff("result", value, result_bundle(result="Done."))
        metrics = orchflows._handoff_metrics(value)
        self.assertEqual(metrics, orchflows._handoff_metrics(json.loads(json.dumps(value))))
        self.assertEqual(comparison["baseline"]["utf8_bytes"], len(json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")))
        self.assertGreater(comparison["baseline"]["approx_tokens"], 0)

    def test_cli_compare_handoff_reports_promotion_and_blocked_quality(self):
        with tempfile.TemporaryDirectory(prefix="orchflows-handoff-") as folder:
            root = Path(folder)
            baseline = root / "baseline.json"
            optimized = root / "optimized.json"
            baseline.write_text(json.dumps(result_bundle(result="Detailed baseline context.")), encoding="utf-8")
            optimized.write_text(json.dumps(result_bundle()), encoding="utf-8")

            import subprocess
            import sys
            promoted = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/orchflows.py"),
                 "compare-handoff", "--kind", "result",
                 "--baseline", str(baseline), "--optimized", str(optimized)],
                capture_output=True, text=True, check=True,
            )
            output = json.loads(promoted.stdout)
            self.assertEqual(output["promotion"], "promote")

            degraded = result_bundle(gaps=["Evidence omitted."])
            optimized.write_text(json.dumps(degraded), encoding="utf-8")
            blocked = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/orchflows.py"),
                 "compare-handoff", "--kind", "result",
                 "--baseline", str(baseline), "--optimized", str(optimized)],
                capture_output=True, text=True, check=True,
            )
            output = json.loads(blocked.stdout)
            self.assertEqual(output["promotion"], "block")
            self.assertFalse(output["quality_preserved"])


if __name__ == "__main__":
    unittest.main()
