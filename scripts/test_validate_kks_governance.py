#!/usr/bin/env python3
"""Regression tests for KKS governance validation."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).with_name("validate_kks_governance.py")
SPEC = importlib.util.spec_from_file_location("validate_kks_governance", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


class GovernanceValidatorTests(unittest.TestCase):
    def test_iter_files_deduplicates_overlapping_roots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "nested").mkdir()
            (root / "nested" / "config.json").write_text("{}", encoding="utf-8")
            with patch.object(validator, "REPO_ROOT", root):
                files = validator.iter_files([".", "nested"], {".json"})
            self.assertEqual([p.relative_to(root).as_posix() for p in files], ["nested/config.json"])

    def test_unrelated_test_word_does_not_hide_numeric_candidate(self) -> None:
        text = "test instructions\n" + ("q" * 200) + "\naccount=5555444433331111"
        match = validator.PAN_RE.search(text)
        self.assertIsNotNone(match)
        assert match is not None
        self.assertFalse(validator.is_placeholder_match(text, match.start(), match.end()))

    def test_nearby_placeholder_still_suppresses_example(self) -> None:
        text = "sample PAN 5555444433331111"
        match = validator.PAN_RE.search(text)
        self.assertIsNotNone(match)
        assert match is not None
        self.assertTrue(validator.is_placeholder_match(text, match.start(), match.end()))

    def test_root_python_file_is_syntax_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "broken.py").write_text("def broken(:\n    pass\n", encoding="utf-8")
            violations: list[str] = []
            findings: list[str] = []
            with patch.object(validator, "REPO_ROOT", root):
                validator.check_python_syntax(violations, findings)
            self.assertTrue(any("broken.py: Python syntax error" in item for item in violations))

    def test_placeholder_enter_skill_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / ".github" / "skills" / "enter" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(
                "---\nname: enter\ndescription: Describe what this skill does\n---\n"
                "Define the functionality provided by this skill",
                encoding="utf-8",
            )
            violations: list[str] = []
            findings: list[str] = []
            with patch.object(validator, "REPO_ROOT", root):
                validator.check_enter_skill(violations, findings)
            self.assertTrue(any("template placeholder remains" in item for item in violations))

    def test_download_stamp_is_date_like(self) -> None:
        stamps = (
            "20260915-220103",
            "20260915_220103",
            "2026-09-15T22:01:03",
            "2026-09-15 22:01:03",
            "2026-09-15",
            "2026-09-15\u20132026-09-16",
        )
        for stamp in stamps:
            self.assertTrue(validator.looks_like_date_sequence(stamp), stamp)

    def test_implausible_stamps_stay_pan_candidates(self) -> None:
        # Fixtures are assembled from fragments so this file, which the validator
        # also scans, does not itself contain a 13-19 digit run.
        implausible = (
            "2026" "1315-220103",  # month 13
            "2026" "0231-220103",  # 31 February
            "2026" "0915-250103",  # hour 25
            "2026" "0915-220160",  # second 60
            "2026" "0106" "2026" "0915",  # two dates, no time separator
        )
        for stamp in implausible:
            self.assertFalse(validator.looks_like_date_sequence(stamp), stamp)

    def test_card_like_runs_are_still_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vendor = root / "vendor" / "sunmi"
            vendor.mkdir(parents=True)
            (vendor / "archive.md").write_text(
                "Archived PaySDK file `SUNMI PAY SDK V2 Development Document_v3.3.20_20260106"
                "(20260915-220103).docx`\n"
                "Reference account " "5555" "4444" "3333" "1111" "\n"
                "Reference account " "4444" "3333" "2222" "1111" "\n",
                encoding="utf-8",
            )
            violations: list[str] = []
            findings: list[str] = []
            with patch.object(validator, "REPO_ROOT", root):
                validator.check_public_boundary(violations, findings)
            flagged = [item for item in violations if "PAN-length" in item]
            self.assertEqual(len(flagged), 2, violations)
            self.assertTrue(any("date-like sequence ignored" in item for item in findings))

    def test_merge_policy_accepts_compliant_project_rule(self) -> None:
        path = "docs/governance/K_KNOWLEDGE_SUPPORTING_PROJECT_INHERITANCE_R1.md"
        text = (
            "Every merge requires fresh, action-specific user approval immediately before the merge. "
            "Do not use auto-merge as a substitute."
        )
        self.assertEqual(validator.merge_policy_text_violations(path, text), [])

    def test_merge_policy_rejects_noncritical_auto_merge_conflict(self) -> None:
        path = "docs/governance/K_KNOWLEDGE_SUPPORTING_PROJECT_INHERITANCE_R1.md"
        text = (
            "Every merge requires fresh, action-specific user approval immediately before the merge. "
            "Do not use auto-merge as a substitute. "
            "Auto-merge is allowed only for non-critical changes."
        )
        issues = validator.merge_policy_text_violations(path, text)
        self.assertTrue(any("contains conflicting phrase" in item for item in issues))

    def test_merge_policy_rejects_missing_fresh_approval_language(self) -> None:
        path = "docs/governance/K_KNOWLEDGE_SUPPORTING_PROJECT_INHERITANCE_R1.md"
        issues = validator.merge_policy_text_violations(
            path,
            "Do not use auto-merge as a substitute.",
        )
        self.assertTrue(any("missing required phrase" in item for item in issues))

    def test_merge_policy_rejects_disabled_human_approval(self) -> None:
        self.assertTrue(
            validator.merge_human_approval_violation(
                {"features": {"human_approval_required": False}}
            )
        )
        self.assertFalse(
            validator.merge_human_approval_violation(
                {"features": {"human_approval_required": True}}
            )
        )


if __name__ == "__main__":
    unittest.main()
