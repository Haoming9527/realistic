#!/usr/bin/env python3
"""Find a physical intervention and check by symptom or technique. Runs offline."""

import argparse
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parents[1] / "references" / "techniques"
TABLES = ("lighting", "movement", "setting", "surfaces", "transport")
STOP = {
    "a",
    "an",
    "the",
    "of",
    "for",
    "and",
    "on",
    "to",
    "with",
    "like",
    "when",
    "that",
    "is",
    "are",
    "in",
    "at",
    "do",
    "does",
    "looks",
}


@dataclass(frozen=True)
class Entry:
    category: str
    terms: tuple[str, ...]
    mode: str
    symptom: str
    action: str
    check: str


def read_index(directory=DIRECTORY):
    entries = []
    seen = set()
    for name in TABLES:
        file = directory / (name + ".tsv")
        for i, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            fields = line.split("\t")
            if len(fields) != 6 or not all(x.strip() for x in fields):
                raise ValueError(f"Expected six fields in {file.name} line {i}")
            family, names, mode, *advice = fields
            terms = tuple(names.split("|"))
            if mode not in ("both", "offline", "interactive"):
                raise ValueError(f"Unknown mode in {file.name} line {i}")
            for term in terms:
                key = family.casefold(), term.casefold()
                if not term.strip() or key in seen or term != term.strip():
                    raise ValueError(f"Blank or repeated term in {file.name} line {i}")
                seen.add(key)
            entries.append(Entry(family, terms, mode, *advice))
    if not entries:
        raise ValueError("No techniques installed")
    return entries


@lru_cache(maxsize=4096)
def normalize(value):
    # Keep accented terms such as moiré searchable with either spelling.
    text = unicodedata.normalize("NFD", value.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", text.replace("colour", "color")))


@lru_cache(maxsize=4096)
def tokens(value):
    # A small amount of plural handling keeps short technical names intact.
    words = set(normalize(value).split()) - STOP
    stems = set(words)
    for word in words:
        if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
            stems.add(word[:-1])
        if len(word) > 6 and word.endswith("ing"):
            stems.add(word[:-3])
    return frozenset(stems)


def rank(entries, text):
    q = normalize(text)
    q = q.replace("surface subscattering", "subsurface scattering").replace(
        "tesselat", "tessellat"
    )
    terms = tokens(q)
    if not q:
        return []
    scores = []
    words = []
    freq = Counter()
    for item in entries:
        columns = [
            tokens(" ".join(item.terms)),
            tokens(item.symptom),
            tokens(item.action),
            tokens(item.check),
        ]
        words.append(columns)
        freq.update(frozenset.union(*columns))
    for item, cols in zip(entries, words):
        names = [normalize(n) for n in item.terms]
        score = 0.0
        if q in names:
            score = 10000
        elif any(f" {q} " in f" {n} " for n in names):
            score = 100
        for word in terms:
            weight = sum(w for w, c in zip((4, 3, 1, 0.65), cols) if word in c)
            score += weight * math.log1p(len(entries) / (1 + freq[word]))
        if score > 0:
            coverage = len(terms & frozenset.union(*cols)) / max(1, len(terms))
            scores.append((score * (0.4 + 0.6 * coverage), item))
    return [item for _, item in sorted(scores, key=lambda row: -row[0])]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "query", nargs="*", help="technique name or short problem description"
    )
    parser.add_argument("--category", help="one heading as shown by --list")
    parser.add_argument(
        "--mode",
        choices=["offline", "interactive"],
        help="include shared and selected checks",
    )
    parser.add_argument(
        "--list", action="store_true", help="show matching categories and term counts"
    )
    parser.add_argument(
        "--limit", type=int, default=3, help="maximum answers, default 3"
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.limit <= 0:
        parser.error("--limit must be positive")
    try:
        items = read_index()
    except (OSError, ValueError) as e:
        parser.error(str(e))
    if args.category:
        items = [
            e
            for e in items
            if e.category.casefold() == args.category.strip().casefold()
        ]
        if not items:
            parser.error("unknown category, use --list")
    if args.mode:
        items = [e for e in items if e.mode in ("both", args.mode)]
    if args.query:
        items = rank(items, " ".join(args.query))
    if args.list or not (args.query or args.category):
        result = Counter(term.category for term in items for _ in term.terms)
        if not args.json:
            print("\n".join(f"{n:>3}  {k}" for k, n in sorted(result.items())))
    else:
        result = [asdict(e) for e in items[: args.limit]]
        if not args.json:
            for row in result:
                print(
                    f"\n{' · '.join(row['terms'])}  ({row['category']}, {row['mode']})"
                )
                print(row["symptom"], row["action"], row["check"], sep="\n")
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    if not result:
        print("No match. Try a shorter query or --list.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    # Redirected output on Windows may use a legacy system encoding.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
