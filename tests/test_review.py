"""Exercise review bookkeeping with small synthetic pixel arrays only."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

# Keep the CLI fixtures available to the other review test modules.
if __package__:
    from .blind_review_cases import PacketCases, RevisionCases, VerdictCases
    from .blind_review_cases.fixtures import (
        PNG, SCRIPT, ReviewCLI, chunk, finding, picture, report,
    )
else:
    from blind_review_cases import PacketCases, RevisionCases, VerdictCases
    from blind_review_cases.fixtures import (
        PNG, SCRIPT, ReviewCLI, chunk, finding, picture, report,
    )


class Review(PacketCases, RevisionCases, VerdictCases, ReviewCLI):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.log = self.root / "private" / "review.json"
        self.first = picture(self.root / "first.png", alpha=255)
        self.second = picture(self.root / "second.png", seed=9, depth=16)
        self.frames = ["--frame", "24", "first.png", "--frame", "81", "second.png"]


if __name__ == "__main__":
    unittest.main()
