"""Try to authorize incomplete reports through the public CLI and saved logs."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .test_review import ReviewCLI, finding, picture, report
else:
    from test_review import ReviewCLI, finding, picture, report


class ReviewContract(ReviewCLI):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.log = self.root / "private.json"
        picture(self.root / "a.png")
        picture(self.root / "b.png", seed=1)

    def rejects(self, response):
        saved = self.log.read_bytes()
        self.record("observer", response, code=2)
        self.assertEqual(saved, self.log.read_bytes())

    def test_each_region_can_veto_an_otherwise_confident_pass(self):
        self.cli("prepare", "--still", "a.png")
        for region in ("frame", "subject", "elsewhere"):
            for judgment in ("rendered", "inconclusive"):
                with self.subTest(region=region, judgment=judgment):
                    response = report("pass", confidence=100)
                    response["pictures"]["A"][region][0] = judgment
                    self.rejects(response)
        self.rejects(report("inconclusive", overall="inconclusive"))
        self.assertEqual(self.cli("status", code=1)["state"], "pending")
        failure = report("fail", confidence=99)
        failure["pictures"]["A"]["elsewhere"][0] = "inconclusive"
        self.assertEqual(self.record("observer", failure)["state"], "needs_changes")

    def test_empty_generic_or_repeated_evidence_cannot_pass(self):
        self.cli("prepare", "--still", "a.png")
        for key in ("first", "frame", "subject", "elsewhere", "verdict"):
            with self.subTest(missing=key):
                response = report("pass")
                response["pictures"]["A"].pop(key)
                self.rejects(response)
        for value in ("", "  ", "...", "Looks good.", "N/A", False, None, []):
            with self.subTest(evidence=value):
                response = report("pass")
                response["pictures"]["A"]["subject"][1] = value
                self.rejects(response)
        response = report("pass")
        view = response["pictures"]["A"]
        view["subject"][1] = "  " + view["elsewhere"][1].upper() + "!"
        self.rejects(response)
        for key in ("reason", "preserve", "reconsider"):
            self.rejects(report("pass", **{key: "Looks good."}))
        self.rejects(report("pass", confidence=True))
        self.rejects(
            report("pass", continuity=["consistent", "The curb hasn't moved."])
        )
        self.assertEqual(self.record("observer", report("pass"))["state"], "approved")

    def test_duplicate_votes_and_foreign_fields_are_rejected(self):
        packet = self.cli("prepare", "--still", "a.png")["packet"]
        initial = self.log.read_bytes()
        for key in ("human", "reviewer", "views", "pixels", "strict_from"):
            self.rejects(report("pass", **{key: {"decision": "accept"}}))
        for key in ("overall", "verdict"):
            path = self.root / "ambiguous.json"
            raw = json.dumps(report("pass"))
            path.write_text(raw.replace(f'"{key}":', f'"{key}": "fail", "{key}":'))
            self.cli(
                "record",
                "--report",
                path,
                "--reviewer",
                "observer",
                "--packet",
                packet,
                code=2,
            )
        self.assertEqual(self.log.read_bytes(), initial)

    def test_require_original_packet_and_per_picture_observations(self):
        self.cli("prepare", "--view", "1", "a.png", "--view", "2", "b.png")
        passed = report("pass", "pass")
        path = self.root / "report.json"
        path.write_text(json.dumps(passed))
        self.cli("record", "--reviewer", "observer", "--report", path, code=2)
        passed["pictures"]["B"] = passed["pictures"]["A"].copy()
        self.rejects(passed)
        self.assertEqual(self.cli("status", code=1)["state"], "pending")

    def test_ranked_issues_require_failed_pictures_or_a_continuity_break(self):
        self.cli("prepare", "--view", "1", "a.png", "--view", "2", "b.png")
        for other in ("pass", "inconclusive"):
            with self.subTest(other=other):
                response = report("fail", other)
                response["findings"].append(finding("B", "Bright gap below the tire."))
                self.rejects(response)
        self.assertEqual(self.cli("status", code=1)["state"], "pending")
        corrected = report("fail", "pass")
        self.assertEqual(self.record("observer", corrected)["state"], "needs_changes")
        saved = json.loads(self.log.read_text())
        saved["rounds"][0]["findings"].append(finding("B", "Bright gap below the tire."))
        self.log.write_text(json.dumps(saved))
        self.cli("status", code=2)
        self.cli("handoff", code=2)

    def test_continuity_can_block_unanimous_passes(self):
        self.cli("prepare", "--frame", "0", "a.png", "--frame", "8", "b.png")
        passed = report("pass", "pass")
        del passed["continuity"]
        self.rejects(passed)
        for value in (
            None,
            [],
            ["consistent"],
            ["consistent", ""],
            ["pass", "The light stays steady."],
            ["inconclusive", "The curb is hidden."],
        ):
            with self.subTest(continuity=value):
                self.rejects({**passed, "continuity": value})
        broken = ["broken", "The curb switches sides during the same move."]
        self.rejects({**passed, "continuity": broken})
        failed = report(
            "pass",
            "pass",
            overall="fail",
            continuity=broken,
            findings=[finding("B", "The curb has crossed the road.")],
        )
        self.assertEqual(self.record("observer", failed)["state"], "needs_changes")

    def test_failed_pictures_each_need_a_located_repair_and_check(self):
        self.cli("prepare", "--view", "2", "a.png", "--view", "5", "b.png")
        for key in ("issue", "explanation", "suggested_repair", "verification"):
            response = report("fail", "fail")
            del response["findings"][1][key]
            self.rejects(response)
        self.rejects(
            report("fail", "fail", findings=[finding("A", "Gap under the wheel.")])
        )
        self.assertEqual(
            self.record("observer", report("fail", "fail"))["state"], "needs_changes"
        )

    def test_reading_a_saved_report_rechecks_the_evidence(self):
        self.cli("prepare", "--frame", "0", "a.png", "--frame", "8", "b.png")
        self.record("observer", report("pass", "pass"))
        original = self.log.read_bytes()
        for case in ("continuity", "region", "strict_from", "legacy"):
            with self.subTest(tampered=case):
                log = json.loads(original)
                entry = log["rounds"][0]
                if case == "continuity":
                    entry["continuity"][0] = "broken"
                elif case == "region":
                    entry["pictures"]["B"]["subject"][0] = "inconclusive"
                elif case == "strict_from":
                    log["strict_from"] = 2
                else:
                    del log["strict_from"]
                    log["schema"] = "realistic-review-v1"
                self.log.write_text(json.dumps(log))
                self.cli("status", code=2)
                self.cli("handoff", code=2)
