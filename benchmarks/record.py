"""Record one persistent Codex benchmark in a private, write-once directory."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def run(
    server, folder, workspace, prompt, model, assisted, *, archive=True, network=False
):
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    with (
        (folder / "events.jsonl").open("xb", buffering=0) as events,
        (folder / "messages.md").open("x", buffering=1, encoding="utf-8") as transcript,
    ):

        def send(message):
            line = json.dumps(message).encode() + b"\n"
            if message.get("method") in ("turn/start", "thread/start"):
                (folder / (message["method"].split("/")[0] + ".json")).write_bytes(line)
            server.stdin.write(line)
            server.stdin.flush()

        def receive(request=None, root=None, turn=None):
            for line in server.stdout:
                msg = json.loads(line)
                method = msg.get("method", "")
                params = msg.get("params") or {}
                item = params.get("item") or {}
                if method and "id" in msg:
                    send(
                        {
                            "id": msg["id"],
                            "error": {
                                "code": -32601,
                                "message": "No interactive client",
                            },
                        }
                    )
                    continue
                if not method and request is not None and msg.get("id") == request:
                    if "error" in msg:
                        raise RuntimeError(f"Codex rejected request {request}")
                    if request in (3, 4):
                        events.write(line)
                    return msg["result"]
                if request == 5:
                    continue
                if (
                    method.startswith(("thread/", "turn/", "item/"))
                    and "reasoning" not in method.lower()
                    and item.get("type") not in ("reasoning", "rawResponseItem")
                ):
                    events.write(line)
                if method == "item/completed" and item.get("type") == "agentMessage":
                    transcript.write(
                        f"\n## {params.get('threadId')}\n\n{item['text']}\n"
                    )
                if (
                    root
                    and method == "turn/completed"
                    and params.get("threadId") == root
                    and params["turn"]["id"] == turn
                ):
                    if params["turn"]["status"] != "completed":
                        raise RuntimeError("Incomplete primary turn")
                    return
            raise RuntimeError("Codex disconnected before completion")

        def call(i, method, params):
            send({"id": i, "method": method, "params": params})
            return receive(request=i)

        call(1, "initialize", {"clientInfo": {"name": "benchmark", "version": "1.0"}})
        send({"method": "initialized", "params": {}})
        available = call(2, "skills/list", {"cwds": [workspace], "forceReload": True})[
            "data"
        ][0]["skills"]
        paths = [
            s["path"] for s in available if s["enabled"] and s["name"] == "realistic"
        ]
        if len(paths) != int(assisted):
            raise ValueError(
                "Realistic availability does not match the requested condition"
            )
        inputs = [{"type": "text", "text": prompt, "text_elements": []}]
        if assisted:
            inputs.append({"type": "skill", "name": "realistic", "path": paths[0]})
        info = call(
            3,
            "thread/start",
            {
                "cwd": workspace,
                "model": model,
                "approvalPolicy": "never",
                "sandbox": "workspace-write",
                "ephemeral": False,
            },
        )
        if info["model"] != model:
            raise RuntimeError("Unexpected model")
        root = info["thread"]["id"]
        transcript.write(f"# {root}\n\n{prompt}\n")
        turn = {"threadId": root, "model": model, "effort": "low", "input": inputs}
        if network:
            turn["sandboxPolicy"] = {"type": "workspaceWrite", "networkAccess": True}
        result = call(4, "turn/start", turn)
        receive(root=root, turn=result["turn"]["id"])
        # Archive only our own completed benchmark. Preserve its original log boundary.
        if archive:
            try:
                call(5, "thread/archive", {"threadId": root})
            except (OSError, RuntimeError, ValueError, KeyError):
                print(
                    "Recording complete. Could not confirm chat archival.",
                    file=sys.stderr,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", type=Path)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--realistic", action="store_true")
    parser.add_argument(
        "--keep-open",
        action="store_true",
        help="Keep the completed chat in the sidebar",
    )
    parser.add_argument(
        "--network",
        action="store_true",
        help="Enable network access for this workspace-write turn, including browser sockets",
    )
    parser.add_argument("--model", default="gpt-6.3-astra")
    args = parser.parse_args()
    prompt = args.prompt.read_text(encoding="utf-8-sig").removesuffix("\n")
    if not prompt.strip() or len(prompt.splitlines()) != 1:
        parser.error("Expected one prompt line")
    os.umask(0o077)
    workspace = str(args.workspace.resolve(strict=True))
    folder = args.output.resolve() / "local" / "capture"
    if Path(workspace) in folder.parents:
        parser.error("Keep recordings outside the workspace")
    # npm also installs a POSIX shell script named codex on Windows.
    launchers = ("codex.exe", "codex.cmd", "codex.bat") if os.name == "nt" else ("codex",)
    launcher = next((path for name in launchers if (path := shutil.which(name))), None)
    if not launcher:
        parser.error("Install Codex CLI or add its launcher to PATH")
    with subprocess.Popen(
        [launcher, "app-server", "--stdio", "-c", 'model_reasoning_effort="low"'],
        cwd=workspace,
        env={**os.environ, "PWD": workspace},
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as server:
        try:
            run(
                server,
                folder,
                workspace,
                prompt,
                args.model,
                args.realistic,
                archive=not args.keep_open,
                network=args.network,
            )
        finally:
            server.terminate()
