"""Acceptance for the repository-scoped ShiftTrace synthetic handover Skill."""

import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
from unittest import TestCase

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / ".agents/skills/shifttrace-handover"
RUNNER = SKILL / "scripts/replay.py"
MANIFEST = json.loads((SKILL / "references/fixtures.json").read_text(encoding="utf-8"))
EXPECTED = {
    "lost-context": (3, 2, 2, 3),
    "ownership-gap": (3, 2, 2, 1),
    "verified-close": (0, 0, 0, 2),
    "review-intake": (0, 0, 0, 0),
}


class HandoverSkill(TestCase):
    def test_packaging_and_references(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        metadata = text.split("---", 2)[1]
        self.assertIn("name: shifttrace-handover", metadata)
        self.assertRegex(metadata, r"description: [^\n]+")
        self.assertTrue(RUNNER.is_file())
        for file in (SKILL / "SKILL.md", SKILL / "references/handover.md"):
            for ref in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
                path = (file.parent / ref.split("#")[0]).resolve()
                self.assertTrue(path.is_relative_to(ROOT) and path.is_file(), ref)
        self.assertEqual(len(MANIFEST), 4)
        self.assertEqual(
            {x["file"] for x in MANIFEST.values()},
            {p.name for p in (ROOT / "examples").glob("*.json")},
        )
        for spec in MANIFEST.values():
            p = ROOT / "examples" / spec["file"]
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), spec["sha256"])

    def test_exact_cli_parity_and_handover_semantics(self):
        for key, info in MANIFEST.items():
            with self.subTest(fixture=key):
                reference = subprocess.check_output(
                    [sys.executable, "app.py", "examples/" + info["file"]],
                    cwd=ROOT,
                    timeout=20,
                )
                output = subprocess.check_output(
                    [sys.executable, str(RUNNER), key], cwd=ROOT, timeout=20
                )
                self.assertLess(len(output), 128 * 1024)
                actual = json.loads(output)
                self.assertEqual(actual, json.loads(reference))
                self.assertEqual(actual["tool"], "ShiftTrace")
                self.assertEqual(actual["release"], "1.0.0")
                self.assertEqual(
                    tuple(
                        actual["metrics"][k]
                        for k in ("Open", "Missing now", "Overdue", "Transfers")
                    ),
                    EXPECTED[key],
                )
                latest = actual["timeline"][-1]
                draft = actual["draft"]
                self.assertFalse(draft["acknowledged"])
                self.assertEqual(draft["owner_to_confirm"], latest["owner"])
                self.assertEqual(draft["as_of"], actual["as_of"])
                self.assertEqual(draft["shift"], latest["id"])
                self.assertEqual(draft["severity_to_review"], latest["minimum_level"])
                if key in ("lost-context", "ownership-gap"):
                    self.assertEqual(actual["open"], ["A1", "H1", "A3"])
                    self.assertEqual(actual["settled"], {"A2": "S2"})
                    self.assertEqual(set(latest["omitted"]), set(latest["overdue"]))
                    self.assertEqual(set(latest["overdue"]), {"A1", "H1"})
                    self.assertEqual(latest["lost_refs"], ["E1"])
                    self.assertEqual(latest["rejected"], ["A3"])
                    self.assertTrue(actual["hold"])
                    self.assertEqual(draft["severity_to_review"], "high")
                    self.assertEqual(
                        [
                            (w["id"], w["due"], w["refs"], w["overdue"])
                            for w in draft["work"]
                        ],
                        [
                            ("A1", "2026-12-01T22:00:00+00:00", ["E1"], True),
                            ("H1", "2026-12-02T04:00:00+00:00", ["E1"], True),
                            ("A3", "2026-12-02T16:00:00+00:00", ["E4"], False),
                        ],
                    )
                    if key == "lost-context":
                        self.assertEqual(latest["state"], "closed")
                        self.assertFalse(latest["decision_supported"])
                        self.assertEqual(draft["owner_to_confirm"], "Mint")
                        self.assertTrue(
                            {"OPEN_AT_CLOSE", "NO_CLOSURE_BASIS", "UNPROVEN"}
                            <= {i["code"] for i in draft["verify"]}
                        )
                    else:
                        self.assertIsNone(draft["owner_to_confirm"])
                        self.assertTrue(
                            {"OWNER_GAP", "UNKNOWN_REF", "NOT_AVAILABLE"}
                            <= {i["code"] for i in draft["verify"]}
                        )
                        self.assertNotIn("E5", latest["usable"])
                elif key == "verified-close":
                    self.assertEqual(latest["state"], "closed")
                    self.assertTrue(latest["decision_supported"])
                    self.assertFalse(actual["hold"])
                    self.assertEqual(
                        actual["settled"],
                        {"A2": "S2", "H1": "S3", "A1": "S3", "A3": "S3"},
                    )
                    self.assertEqual(draft["work"], [])
                    self.assertEqual(draft["verify"], [])
                else:
                    # Same zero open and false hold as verified-close does not imply closure.
                    self.assertEqual(latest["state"], "investigating")
                    self.assertFalse(latest["decision_supported"])
                    self.assertEqual(actual["settled"], {})
                    self.assertFalse(actual["hold"])
                    self.assertEqual(actual["as_of"], "2026-12-01T12:00:00+00:00")
                    self.assertEqual(draft["owner_to_confirm"], "Blue")

    def test_reject_arbitrary_paths_and_tampered_fixture(self):
        for name in (
            "../../private.json",
            "https://example.invalid",
            "examples/01 Lost context.json",
            "unknown",
        ):
            result = subprocess.run(
                [sys.executable, str(RUNNER), name],
                cwd=ROOT,
                capture_output=True,
                timeout=10,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")
        check = runpy.run_path(str(RUNNER))["fixture_file"]
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp).resolve()
            (repo / "examples").mkdir()
            p = repo / "examples" / MANIFEST["lost-context"]["file"]
            p.write_bytes((ROOT / "examples" / p.name).read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "integrity"):
                check(repo, "lost-context")
