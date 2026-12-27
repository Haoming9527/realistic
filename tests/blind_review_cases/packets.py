"""Check the neutral brief, packet contents and picture constraints."""

import json
import os
import shutil
import struct
import zlib
from pathlib import Path

from .fixtures import PNG, SCRIPT, picture, report


class PacketCases:
    def assert_shared_review_standard(self, brief):
        for term in (
            "premise as given, even if impossible", "photographed together",
            "artificial CGI", "highly critical", "contact", "native",
            "visible evidence", "subjective confidence", "change your mind",
            "physical", "first", "verdict", "other files",
        ):
            self.assertIn(term.casefold(), brief.casefold())
        self.assertNotIn("JSON", brief)
        self.assertNotIn("physically convincing in its own world", brief)

    def test_one_standard_for_all_subjects_and_media(self):
        def brief(name, *args):
            self.log = self.root / (name + ".json")
            return self.cli("prepare", *args, "--brief")["brief"]

        # The picture and its filename cannot select a different review standard.
        (self.root / "dragon.png").write_bytes((self.root / "second.png").read_bytes())
        still = brief("one", "--still", "first.png")
        self.assertEqual(still, brief("two", "--still", "dragon.png"))
        film = brief("film", *self.frames)
        views = brief("views", "--view", "1", "first.png", "--view", "2", "dragon.png")
        self.assertEqual(film, views)
        for question in (still, film):
            self.assert_shared_review_standard(question)
        self.assertIn("genuine camera photograph or artificial CGI", still)
        self.assertNotIn("continuity", still)
        self.assertIn("genuine live-action footage", film)
        self.assertIn("continuity across views", film)
        self.assertNotIn("genuine camera photograph", film)

    def test_report_format_is_a_separate_follow_up_for_the_same_reviewer(self):
        for name, args in (("photo", ("--still", "first.png")), ("set", self.frames)):
            self.log = self.root / (name + ".json")
            packet = self.cli("prepare", *args, "--brief")
            original = self.log.read_bytes()
            follow_up = self.cli(
                "brief", "--packet", packet["packet"], "--report-format"
            )
            self.assertEqual(follow_up["pictures"], packet["pictures"])
            for field in ("JSON", "existing review", "frame", "subject", "elsewhere",
                          "confidence", "findings", "reconsider", "verification"):
                self.assertIn(field, follow_up["brief"])
            self.assertEqual("continuity" in follow_up["brief"], name == "set")
            self.assertNotIn("JSON", packet["brief"])
            self.assertEqual(original, self.log.read_bytes())

    def test_standalone_brief_keeps_local_checks_and_excludes_builder_notes(self):
        script = self.root / "scripts" / SCRIPT.name
        script.parent.mkdir()
        script.write_bytes(SCRIPT.read_bytes())
        shutil.copytree(
            SCRIPT.parent / "blind_review", script.parent / "blind_review",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        guide = self.root / "references" / "review" / "blind-review.md"
        guide.parent.mkdir(parents=True)
        sample = (
            "### Neutral reviewer brief\n\n"
            "> First impression\n> Subject detail\n> Independent comparison\n\n"
            "Private set notes\n\n> Check continuity\n> State limits\n\n"
            "**Review format.**\n\n> Private verdict\n"
        )
        guide.write_text(sample, encoding="utf-8")
        common = "First impression\nSubject detail\nIndependent comparison"
        photo = self.cli("prepare", "--still", "first.png", "--brief", script=script)
        self.assertEqual(photo["brief"], common)
        self.log = self.root / "film.json"
        film = self.cli("prepare", *self.frames, "--brief", script=script)
        self.assertEqual(film["brief"], "Check continuity\nState limits")
        # Blank lines in Markdown can contain whitespace.
        check = ("brief", "--packet", film["packet"])
        guide.write_text(sample.replace("\n\n", "\n \t\n\n"), encoding="utf-8")
        self.assertEqual(
            self.cli(*check, script=script),
            {"brief": film["brief"], "pictures": film["pictures"]},
        )
        # Reject ambiguous boundaries instead of leaking a builder instruction.
        for old, new in (
            ("> Subject detail", "Private note"),
            ("**Review format.**\n\n> Private verdict", "Private verdict"),
            ("Private set notes", "> Private set notes"),
            ("Private set notes", "  > Private set notes"),
            ("Private set notes", "Private set notes\n> Extra instruction"),
        ):
            with self.subTest(old=old, new=new):
                guide.write_text(sample.replace(old, new), encoding="utf-8")
                self.cli(*check, script=script, code=2)
                self.assertEqual(self.cli("status", code=1)["state"], "pending")

    def test_prepare_with_brief_is_one_unjudged_round(self):
        packet = self.cli("prepare", "--still", "first.png", "--brief")
        self.assertEqual(set(packet), {"packet", "pictures", "brief"})
        self.assert_shared_review_standard(packet["brief"])
        self.assertNotIn("first.png", packet["brief"])
        self.assertEqual(packet["pictures"], ["A.png"])
        image = Path(packet["packet"]) / "A.png"
        self.assertNotIn(b"private", image.read_bytes())
        self.assertEqual(self.cli("status", code=1)["state"], "pending")
        self.cli("prepare", "--brief", "--still", "second.png", code=2)
        self.assertEqual(self.cli("status", code=1)["round"], 1)

    def test_prepare_with_brief_matches_an_independent_packet_check(self):
        packet = self.cli("prepare", "--brief", *self.frames)
        folder = packet.pop("packet")
        self.assertEqual(packet, self.cli("brief", "--packet", folder))
        self.assertEqual(packet["pictures"], ["A.png", "B.png"])
        self.assert_shared_review_standard(packet["brief"])
        self.assertIn("continuity", packet["brief"])
        self.assertNotIn(str(self.log), json.dumps(packet))
        self.assertNotIn("24", packet["brief"])

    def test_blind_brief_never_contains_project_context(self):
        directory = self.cli("prepare", *self.frames)["packet"]
        packet = ["--packet", directory]
        result = self.cli("brief", *packet)
        self.assertEqual(set(result), {"pictures", "brief"})
        self.assertEqual(result["pictures"], ["A.png", "B.png"])
        self.assert_shared_review_standard(result["brief"])
        self.assertNotRegex(result["brief"], r"(?i)\bround\b")
        for word in (
            "first.png",
            "second.png",
            directory,
            str(self.log),
            "previous reviewer",
        ):
            self.assertNotIn(word, json.dumps(result))
        self.record("anon01", report("pass", "pass"), *packet)
        self.cli("brief", *packet, code=2)

    def test_copies_must_stay_anonymous_and_unchanged(self):
        folder = Path(self.cli("prepare", "--still", "first.png")["packet"])
        packet = ["--packet", str(folder)]
        first = self.cli("brief", *packet)
        self.assertEqual(first["pictures"], ["A.png"])
        self.assert_shared_review_standard(first["brief"])
        photo = folder / "A.png"
        original = photo.read_bytes()
        notes = folder / "notes.txt"
        notes.write_text("prior verdict")
        self.cli("brief", *packet, code=2)
        notes.unlink()
        for source in ("first.png", "second.png"):
            photo.write_bytes((self.root / source).read_bytes())
            self.cli("brief", *packet, code=2)
            self.record("anon", report("pass"), *packet, code=2)
        photo.write_bytes(original)
        self.assertEqual(self.cli("brief", *packet), first)
        self.assertEqual(self.cli("status", code=1)["state"], "pending")

    def test_packet_and_first_pass(self):
        picture(self.root / "third.png", seed=37)
        result = self.cli("prepare", *self.frames, "--frame", "127", "third.png")
        packet = Path(result["packet"])
        self.assertEqual(
            sorted(p.name for p in packet.iterdir()), ["A.png", "B.png", "C.png"]
        )
        self.assertNotIn(str(self.log), json.dumps(result))
        if os.name == "posix":
            self.assertEqual(self.log.stat().st_mode & 0o077, 0)
            self.assertEqual(packet.stat().st_mode & 0o077, 0)
        for name, expected in [("A.png", self.first), ("B.png", self.second)]:
            data = (packet / name).read_bytes()
            self.assertEqual(data[:8], PNG)
            self.assertNotIn(b"private", data)
            offset = len(PNG)
            for tag in [b"IHDR", b"IDAT", b"IEND"]:
                n, kind = struct.unpack_from(">I4s", data, offset)
                self.assertEqual(tag, kind)
                if tag == b"IDAT":
                    raw = zlib.decompress(data[offset + 8 : offset + 8 + n])
                    pitch = len(raw) // 5
                    self.assertEqual(raw[::pitch], bytes(5))
                    self.assertEqual(
                        b"".join(
                            raw[i + 1 : i + pitch] for i in range(0, len(raw), pitch)
                        ),
                        expected,
                    )
                offset += n + 12
            self.assertEqual(offset, len(data))
        self.assertEqual(self.cli("status", code=1)["packet"], str(packet))
        self.record("one", report("pass", "pass", "pass"))
        self.assertEqual(self.cli("status")["state"], "approved")
        self.cli(
            "prepare",
            *self.frames,
            "--frame",
            "127",
            "third.png",
            "--change",
            "test",
            code=2,
        )

    def test_single_frame_is_never_a_sequence_review(self):
        self.cli("prepare", *self.frames[:3], code=2)
        self.cli("prepare", *self.frames)
        self.cli("status", "--still", "first.png", code=2)

    def test_distinct_views_use_pixels_not_names_or_bit_depth(self):
        picture(self.root / "copy.png", depth=16, filtered=False)
        self.cli("prepare", *self.frames[:-1], "copy.png", code=2)
        self.assertFalse(self.log.exists())
        self.assertFalse(list(self.root.glob("pictures-*")))

    def test_bad_packets(self):
        self.cli("status", code=2)
        self.cli("prepare", *self.frames[:3], code=2)
        self.cli("prepare", *self.frames, *self.frames, code=2)
        self.cli("prepare", *self.frames[:-1], "./first.png", code=2)
        for number in ["-1", "-4", "81"]:
            self.cli("prepare", "--frame", number, *self.frames[2:], code=2)
        for options in [{"width": 1}, {"alpha": 254}]:
            picture(self.root / "first.png", **options)
            self.cli("prepare", *self.frames, code=2)
        damaged = (self.root / "second.png").read_bytes()
        for data in [b"file", damaged[:-1], damaged[:-1] + b"x", damaged + damaged]:
            (self.root / "first.png").write_bytes(data)
            self.cli("prepare", *self.frames, code=2)
        self.assertFalse(self.log.exists())
        self.assertFalse(list(self.root.glob("pictures-*")))
