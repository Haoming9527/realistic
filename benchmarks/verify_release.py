"""Compare a downloaded logs.zip with the benchmark records and gallery in this checkout."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile, ZipFile
from zlib import error as CompressionError

HERE = Path(__file__).resolve().parent
MODEL, EFFORT = "gpt-6.3-astra", "low"
SCENES = {
    "harbor": ("threejs/2026-12-26-pier", "gallery/pier-v2/{}.webp"),
    "departure": ("blender/2026-12-26-station", "{}.png"),
    "night-shift": ("unreal/2026-12-26-night-shift", "gallery/night-shift/{}.webp"),
    "iss": ("godot/2026-12-26-iss", "gallery/iss/{}.webp"),
}


def require(condition, field):
    if not condition:
        raise ValueError(f"Mismatch in {field}")


def check_requests(read, prompt):
    setup = json.loads(read("with-realistic/thread.json"))
    turn = json.loads(read("with-realistic/turn.json"))
    start = json.loads(read("with-realistic/start.json"))
    expected_setup = {
        "cwd": "<workspace>",
        "model": MODEL,
        "approvalPolicy": "never",
        "sandbox": "workspace-write",
        "ephemeral": False,
    }
    require(setup == {"id": 3, "method": "thread/start", "params": expected_setup}, "thread.json")
    require(start["id"] == setup["id"] and "error" not in start, "start.json response")
    result = start["result"]
    thread = result["thread"]
    for settings in (result, thread):
        require(settings["model"] == MODEL and settings["reasoningEffort"] == EFFORT,
                "start.json model or effort")
    require(result["instructionSources"] == [] and thread["turns"] == [], "initial context")
    for key in ("forkedFromId", "parentThreadId", "attachedToThreadId"):
        require(thread[key] is None, key)
    require(thread["id"] == "<session>", "redacted session ID")
    require(thread.get("ephemeral", False) is False, "initial thread persistence")
    expected_turn = {
        "threadId": thread["id"],
        "model": MODEL,
        "effort": EFFORT,
        "sandboxPolicy": {"type": "workspaceWrite", "networkAccess": True},
        "input": [
            {"type": "text", "text": prompt, "text_elements": []},
            {"type": "skill", "name": "realistic", "path": ".agents/skills/realistic/SKILL.md"},
        ],
    }
    require(turn == {"id": 4, "method": "turn/start", "params": expected_turn}, "turn.json")
    return thread


def check_timeline(data, reference):
    header, first, *items, last = map(json.loads, data.splitlines())
    require(header["model"] == MODEL and header["reasoningEffort"] == EFFORT, "event header")
    require(first["method"] == "turn/started" and first["status"] == "inProgress", "turn start")
    require(last["method"] == "turn/completed" and last["status"] == "completed", "turn end")
    require(all(row["method"] == "item/completed" for row in items), "completed items")
    users = [row["inputs"] for row in items if row["type"] == "userMessage"]
    require(users == [["text", "skill"]], "single user message")
    done = [row["type"] for row in items if row.get("status", "completed") == "completed"]
    require(done[:1] == ["userMessage"], "initial user message")
    require(all(row.get("query", "").strip() for row in items if row["type"] == "webSearch"),
            "recorded search terms")
    require(all(row.get("path", "").strip() for row in items if row["type"] == "imageView"),
            "recorded image filenames")
    require("webSearch" in done, "web search")
    require("imageView" in done[done.index("webSearch") + 1:], "image view after web search")
    first_view = next(row for row in items if row["type"] == "imageView")
    require(first_view["path"] == reference["viewed_filename"], "first image filename")
    return header


def check_scene(archive, scene, directory, pattern):
    def read(name):
        member = archive.getinfo(f"{scene}/{name}")
        require(member.file_size <= 1024 * 1024, f"{name} size")
        return archive.read(member)

    folder = HERE / directory
    prompt = read("prompt.txt")
    summary = read("run.json")
    require(prompt == (folder / "prompt.txt").read_bytes(), "prompt.txt")
    require(summary == (folder / "run.json").read_bytes(), "run.json")
    record = json.loads(summary)
    require(prompt == (record["prompt"] + "\n").encode(), "recorded prompt")
    require(record["model"] == MODEL and record["effort"] == EFFORT, "recorded settings")
    for label in ("without", "with"):
        side = f"{label}-realistic"
        run = record["runs"][side]
        inputs = ["text", "skill"] if label == "with" else ["text"]
        require(run["inputs"] == inputs and run["status"] == "completed", f"{side} settings")
        events = read(f"{side}/events.jsonl")
        require(sha256(events).hexdigest() == run["public_events_sha256"], f"{side}/events.jsonl")
        image = HERE.parent / "web/media" / pattern.format(label)
        key = "source_sha256" if image.suffix == ".png" else "webp_sha256"
        require(sha256(image.read_bytes()).hexdigest() == run[key], f"{side} gallery image")
        if scene == "night-shift":
            review = read("comparison.md").decode()
            require(f"`{label}.webp` | `{run[key]}`" in review, "blind comparison image")
        if label == "with":
            if scene == "departure":
                preview = HERE.parent / "web/media/gallery/station-with.webp"
                display = run["display"]
                baseline_size = record["runs"]["without-realistic"]["size"]
                require(display["size"] == baseline_size, "Departure display size")
                require(sha256(preview.read_bytes()).hexdigest() == display["sha256"],
                        "Departure display image")
            thread = check_requests(read, record["prompt"])
            if scene == "night-shift":
                viewport = read(f"{side}/viewport.log").decode()
                for marker in ("Engine Version: 5.8.4-", "DeviceName: llvmpipe",
                               "taken with size: 1280 x 720", "screenshot saved as <workspace>/"):
                    require(marker in viewport, "Unreal viewport log")
            header = check_timeline(events, run["reference"])
            require(header.get("cliVersion") == thread.get("cliVersion"), "CLI version")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, metavar="logs.zip")
    scene = "archive"
    try:
        with ZipFile(parser.parse_args().archive) as archive:
            names = archive.namelist()
            require(len(names) == len(set(names)), "unique ZIP member names")
            for scene, paths in SCENES.items():
                check_scene(archive, scene, *paths)
                print(f"{scene} passed")
    except (BadZipFile, CompressionError, OSError, RuntimeError, ValueError, KeyError,
            TypeError, AttributeError, EOFError) as exc:
        parser.error(f"{scene} check failed ({exc})")


if __name__ == "__main__":
    main()
