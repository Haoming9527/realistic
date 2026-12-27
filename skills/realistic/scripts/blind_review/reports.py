"""Derive verdicts from reviewer evidence and check saved decisions."""

import re

from .validation import note, require, review_text

DETAILS = ("explanation", "suggested_repair", "verification")
CHECKS = ("frame", "subject", "elsewhere")
REPORT = {
    "pictures",
    "reason",
    "preserve",
    "reconsider",
    "confidence",
    "overall",
    "findings",
}
NEW_FIELDS = {"pictures", "preserve", "reconsider", "continuity"}
PLACEHOLDERS = {
    "n a",
    "na",
    "none",
    "unknown",
    "todo",
    "tbd",
    "ok",
    "yes",
    "no",
    "looks good",
    "looks real",
    "no issues",
    "pass",
    "fail",
    "photographic",
    "rendered",
    "consistent",
    "broken",
    "inconclusive",
}


def evidence(value):
    """Catch empty answers and obvious placeholders. Only a reviewer can assess meaning."""
    words = " ".join(re.findall(r"[^\W_]+", review_text(value).casefold()))
    require(words and words not in PLACEHOLDERS, "Supply specific visible evidence")
    return words


def assessment(pair, positive, negative):
    require(
        isinstance(pair, list)
        and len(pair) == 2
        and pair[0] in (positive, negative, "inconclusive"),
        f"Expected [judgment, evidence] with {positive}, {negative} or inconclusive",
    )
    return pair[0], evidence(pair[1])


def decision(votes, negative):
    if negative in votes:
        return "fail"
    return "inconclusive" if "inconclusive" in votes else "pass"


def validate_report(report, frames):
    """Derive decisions from the weakest observation, independent of confidence."""
    fields = REPORT | ({"continuity"} if len(frames) > 1 else set())
    require(
        isinstance(report, dict) and report.keys() == fields,
        "Expected exactly these report fields: " + ", ".join(sorted(fields)),
    )
    pictures = report["pictures"]
    require(
        isinstance(pictures, dict) and pictures.keys() == frames.keys(),
        "Assess each supplied picture by letter",
    )
    for key in ("reason", "preserve", "reconsider"):
        evidence(report[key])
    views = {}
    observations = set()
    for label, view in pictures.items():
        require(
            isinstance(view, dict) and view.keys() == {"first", *CHECKS, "verdict"},
            f"{label} needs first, frame, subject, elsewhere and verdict",
        )
        evidence(view["first"])
        checks = [assessment(view[k], "photographic", "rendered") for k in CHECKS]
        details = frozenset(text for _, text in checks)
        require(
            len(details) == len(CHECKS),
            f"{label} needs distinct evidence for each check",
        )
        require(
            details not in observations,
            f"{label} repeats another picture's entire assessment",
        )
        observations.add(details)
        views[label] = decision([vote for vote, _ in checks], "rendered")
        require(
            view["verdict"] == views[label],
            f"{label} verdict conflicts with its checks",
        )
    votes = list(views.values())
    continuity = None
    if len(frames) > 1:
        continuity, _ = assessment(report["continuity"], "consistent", "broken")
        votes.append(decision([continuity], "broken"))
    expected = decision(votes, "fail")
    require(expected != "inconclusive", "Inconclusive review remains pending")
    require(
        report["overall"] == expected, "Overall verdict conflicts with the evidence"
    )
    covered = set()
    require(isinstance(report["findings"], list), "Expected a findings array")
    for finding in report["findings"]:
        require(
            isinstance(finding, dict)
            and finding.keys() == {"picture", "issue", *DETAILS}
            and finding["picture"] in frames,
            "Provide a complete finding for a supplied picture",
        )
        for key in ("issue", *DETAILS):
            evidence(finding[key])
        covered.add(finding["picture"])
    failed = {label for label, verdict in views.items() if verdict == "fail"}
    require(failed <= covered, "Cover every failed picture in the findings")
    require(
        continuity == "broken" or covered <= failed,
        "Only a continuity break can justify a finding on a picture that did not fail",
    )
    return views


def validate_verdict(entry, frames, still):
    """Apply the same rules to a new decision and to a saved one."""
    verdict, views, findings = entry["overall"], entry["views"], entry["findings"]
    require(verdict in ("pass", "fail"), "Invalid overall verdict")
    if "confidence" in entry:
        confidence = entry["confidence"]
        require(
            type(confidence) in (int, float) and 0 <= confidence <= 100,
            "Confidence must be a percentage from 0 to 100",
        )
    require(
        isinstance(views, dict)
        and views.keys() == frames.keys()
        and all(v in ("pass", "fail", "inconclusive") for v in views.values()),
        "Supply one verdict per picture",
    )
    require(isinstance(findings, list), "Invalid findings")
    # Older sets could omit their rationale. Preserve those records unchanged.
    if still or "reason" in entry or "inconclusive" in views.values():
        review_text(entry.get("reason"))
    if still:
        require(views["A"] == verdict, "The single verdict must agree")
    if verdict == "pass":
        require(
            all(v == "pass" for v in views.values()) and not findings,
            "Every picture must pass without findings",
        )
    else:
        # A set can fail on continuity even if every individual picture passed.
        require(1 <= len(findings) <= 5, "Record one to five concrete findings")
    for finding in findings:
        require(
            isinstance(finding, dict) and finding["picture"] in frames,
            "Tie each finding to A, B or C in this set",
        )
        if still or any(k in finding for k in DETAILS):
            for key in ("issue", *DETAILS):
                review_text(finding.get(key))
        else:
            note(finding["issue"])  # Multi-picture reviews allow a short finding.
