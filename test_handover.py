from copy import deepcopy
import json
from pathlib import Path
from unittest import TestCase

from fastapi.testclient import TestClient
from app import app, examples
from engine import analyze
from test_runtime import HEAD


class Continuity(TestCase):
    def setUp(self):
        self.case, self.gap, self.clean, self.intake = list(examples()["cases"].values())

    def test_multishift_silence_and_original_refs(self):
        r = analyze(self.case)
        self.assertEqual(r["metrics"], {"Open": 3, "Missing now": 2, "Overdue": 2, "Transfers": 3})
        self.assertEqual([s["omitted"] for s in r["timeline"]], [[], ["A1"], ["A1", "H1"], ["A1", "H1"]])
        self.assertEqual(r["settled"], {"A2": "S2"})
        self.assertEqual(r["timeline"][-1]["lost_refs"], ["E1"])
        self.assertEqual(r["draft"]["work"][0]["refs"], ["E1"])
        self.assertFalse(r["draft"]["acknowledged"])
        self.assertTrue(r["hold"])

    def test_resolutions_must_match_item_and_be_cited(self):
        s = self.case["shifts"][-1]
        for refs in [[], ["E2"], ["E3"], ["E4", "MISSING"], ["E1", "E4"]]:
            s["refs"] = ["E2", "E3", "E4"]
            s["resolutions"][0]["refs"] = refs
            self.assertIn("A3", analyze(self.case)["open"])
        s["resolutions"][0]["refs"] = ["E4"]
        self.assertNotIn("A3", analyze(self.case)["open"])

    def test_future_and_unknown_evidence(self):
        result = analyze(self.gap)
        self.assertEqual(result["flag_counts"]["NOT_AVAILABLE"], 1)
        self.assertEqual(result["flag_counts"]["UNKNOWN_REF"], 1)
        self.assertEqual(result["flag_counts"]["OWNER_GAP"], 2)
        self.assertEqual(result["metrics"]["Transfers"], 1)
        self.assertNotIn("E5", result["timeline"][-1]["usable"])

    def test_prior_downgrade_persists(self):
        s = self.case["shifts"][-1]
        s["severity"] = "medium"
        self.assertEqual(analyze(self.case)["timeline"][-1]["minimum_level"], "high")
        s.update(reason="Confirmed", decision_refs=["E1"])
        self.assertEqual(analyze(self.case)["timeline"][-1]["minimum_level"], "high")
        s["decision_refs"] = ["E4"]
        self.assertEqual(analyze(self.case)["timeline"][-1]["minimum_level"], "medium")

    def test_no_close_without_basis(self):
        self.assertFalse(analyze(self.clean)["hold"])
        self.clean["shifts"][-1]["reason"] = None
        r = analyze(self.clean)
        self.assertIn("NO_CLOSURE_BASIS", r["flag_counts"])
        self.assertTrue(r["hold"])

    def test_gap_cannot_erase_overdue(self):
        self.case["commitments"][0]["due"] = self.case["as_of"]
        self.assertNotIn("A1", analyze(self.case)["timeline"][-1]["overdue"])
        self.case["as_of"] = "2026-12-02T13:00:00.001Z"
        self.assertIn("A1", analyze(self.case)["timeline"][-1]["overdue"])

    def test_stale_references_and_wrong_ack(self):
        self.case["shifts"][-1]["mentions"].append("A2")
        self.case["shifts"][-1]["acknowledged_by"] = "Wrong"
        flags = analyze(self.case)["flag_counts"]
        self.assertEqual(flags["STALE_ITEM"], 1)
        self.assertEqual(flags["ACK_MISSING"], 2)

    def test_malformed_sequence_rejected(self):
        for mutate in (
            lambda c: c["shifts"].reverse(),
            lambda c: c["evidence"].append(c["evidence"][0]),
            lambda c: c["shifts"][0]["mentions"].append("A1"),
            lambda c: c["shifts"][0].update(time="2026-12-01T08:00:00"),
            lambda c: c["commitments"][0].update(opened="S2"),
            lambda c: c["commitments"][0].update(due="2026-11-01T08:00:00Z"),
            lambda c: c["shifts"][3]["resolutions"].append(c["shifts"][1]["resolutions"][0]),
            lambda c: c["evidence"][0].update(received="2026-11-01T12:00:00Z"),
        ):
            obj = deepcopy(self.case)
            mutate(obj)
            with self.assertRaises(ValueError):
                analyze(obj)

    def test_bilingual_notes_excluded_from_brief(self):
        with TestClient(app) as client:
            doc = client.post(
                "/reports/html", headers=HEAD, json={"case": self.case, "options": {"language": "zh-HK"}}
            ).text
        self.assertIn("交更歷程", doc)
        for marker in [
            "blue-lab",
            "Slate",
            "Alert owner",
            "核實裝置註冊紀錄",
            "Possible account compromise",
        ]:
            self.assertNotIn(marker, doc)

    def test_closure_handoff_gates_and_replay(self):
        f = json.loads(Path("handoffs/LAB-001.json").read_text(encoding="utf8"))
        data = dict(
            case=self.intake, findings=f, shift="S1", due="2026-12-03T08:00:00Z", tenant_verified=True
        )
        with TestClient(app) as client:

            def post(**overrides):
                return client.post("/from-closure", headers=HEAD, json={**data, **overrides})

            out = post().raise_for_status().json()
            self.assertEqual(len(out["added"]), 3)
            self.assertEqual(out["case"]["shifts"], self.intake["shifts"])
            self.assertEqual(out["review"]["metrics"]["Missing now"], 3)
            self.assertTrue(all(v["kind"] == "review" for v in out["case"]["commitments"]))
            for changes in [
                dict(tenant_verified=False),
                dict(shift="S2"),
                dict(case=out["case"]),
                dict(findings={**f, "case_id": "different"}),
                dict(findings={**f, "version": True}),
                dict(findings={**f, "gates": {}}),
                dict(findings={**f, "gates": dict.fromkeys(f["gates"], True)}),
                dict(due="2026-12-01T08:00:00Z"),
            ]:
                self.assertEqual(post(**changes).status_code, 422)
