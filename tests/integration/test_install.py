"""Offline installer smoke test. Run with python3 -B tests/integration/test_install.py -v.

Requires Git and an existing npx cache of the skills CLI. Only the optional
native discovery checks need Linux network namespaces. No model turns run.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

if __package__:
    from .install_env import npm_cache, npm_command, offline_env
else:
    from install_env import npm_cache, npm_command, offline_env

ROOT = Path(__file__).resolve().parents[2]
TARGETS = {
    "codex": ".agents/skills/realistic",
    "claude-code": ".claude/skills/realistic",
    "cursor": ".agents/skills/realistic",
}
OFFLINE = ["unshare", "--user", "--map-current-user", "--net", "--"]


def cached_modules():
    # Copy just the CLI's dependency tree. Never let npm manage the real cache.
    root = npm_cache(os.environ, Path.home())
    launcher = "skills.cmd" if os.name == "nt" else "skills"
    candidates = (root / "_npx").glob("*/node_modules/.bin/" + launcher)
    for command in sorted(candidates, key=lambda p: p.lstat().st_mtime, reverse=True):
        modules = command.parents[1]
        package = modules.parent / "package.json"
        if not package.is_file() or not command.is_file():
            continue
        deps = json.loads(package.read_text(encoding="utf-8")).get("dependencies", {})
        if set(deps) == {"skills"}:
            return modules
    raise unittest.SkipTest("No cached npx skills installation in " + str(root))


def stage(source, env):
    # Include current edits and new helpers, omitting ignored build products.
    git = ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    names = subprocess.check_output(
        [*git, "--", "skills/", "*SKILL.md"], cwd=ROOT, env=env
    )
    files = {}
    for raw in names.split(b"\0"):
        path = Path(os.fsdecode(raw))
        if raw and (ROOT / path).is_file():
            (source / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / path, source / path)
            if path.is_relative_to("skills/realistic"):
                files[path.relative_to("skills/realistic")] = (ROOT / path).read_bytes()
    entries = list(source.rglob("SKILL.md"))
    if entries != [source / "skills/realistic/SKILL.md"]:
        raise AssertionError(f"Expected one realistic skill, found {entries}")
    return files


class Install(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        npx = npm_command("npx")
        if not npx:
            raise unittest.SkipTest("npx unavailable")
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        shutil.copytree(cached_modules(), root / "node_modules", symlinks=True)
        env = {
            **offline_env(root, root),
            "CI": "1",
            "DISABLE_TELEMETRY": "1",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "GIT_ALLOW_PROTOCOL": "file",
            "SKILLS_NO_CONFIG": "1",
        }
        # The native agents may try background updates during initialization.
        cls.isolation = []
        if (
            sys.platform.startswith("linux")
            and shutil.which("unshare")
            and subprocess.run(
                [*OFFLINE, "true"], env=env, capture_output=True, check=False
            ).returncode
            == 0
        ):
            cls.isolation = OFFLINE
        cls.skills = [*cls.isolation, npx, "--offline", "skills"]
        source = root / "source"
        cls.expected = stage(source, env)
        cls.targets = {}
        for agent in TARGETS:
            project, home = root / agent, root / (agent + "-home")
            project.mkdir()
            home.mkdir()
            options = {
                "cwd": project,
                "env": {**env, **offline_env(root, home)},
                "encoding": "utf-8",
            }
            add = ["add", str(source), "--skill", "realistic", "-a", agent, "-y"]
            subprocess.run(
                [*cls.skills, *add],
                **options,
                check=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                timeout=30,
            )
            cls.targets[agent] = options
        shutil.rmtree(source)  # Discovery must work independently of the checkout.

    def test_project_installs(self):
        self.assertTrue(any(path.parts[0] == "scripts" for path in self.expected))
        for agent, options in self.targets.items():
            with self.subTest(agent=agent):
                rows = json.loads(
                    subprocess.check_output(
                        [*self.skills, "list", "--project", "-a", agent, "--json"],
                        **options,
                        timeout=20,
                    )
                )
                dest = options["cwd"] / TARGETS[agent]
                self.assertEqual(len(rows), 1)
                row = rows[0]
                self.assertEqual((row["name"], row["scope"]), ("realistic", "project"))
                self.assertEqual(Path(row["path"]), dest)
                self.assertEqual(
                    list(options["cwd"].rglob("SKILL.md")), [dest / "SKILL.md"]
                )
                actual = {p.relative_to(dest) for p in dest.rglob("*") if p.is_file()}
                self.assertEqual(actual, set(self.expected))
                for path, original in self.expected.items():
                    self.assertTrue(
                        (dest / path).resolve().is_relative_to(options["cwd"]), path
                    )
                    self.assertTrue((dest / path).read_bytes() == original, path)

    def native(self, cli):
        if not shutil.which(cli):
            self.skipTest(f"{cli} unavailable")
        if not self.isolation:
            self.skipTest("Network namespaces unavailable for native discovery")
        return [*self.isolation, cli]

    def test_codex_discovery(self):
        options = self.targets["codex"]
        project = options["cwd"]
        command = self.native("codex") + ["app-server", "--stdio"]
        with subprocess.Popen(
            command,
            **options,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as server:
            watchdog = threading.Timer(20, server.kill)
            watchdog.start()

            def call(method, params, request_id=None):
                message = {"method": method, "params": params}
                if request_id is not None:
                    message["id"] = request_id
                print(json.dumps(message), file=server.stdin, flush=True)
                if request_id is not None:
                    for line in server.stdout:
                        reply = json.loads(line)
                        if reply.get("id") == request_id:
                            return reply["result"]
                    self.fail("Codex did not answer " + method)

            try:
                client = {"name": "install_test", "version": "1"}
                call("initialize", {"clientInfo": client}, 1)
                call("initialized", {})
                data = call(
                    "skills/list", {"cwds": [str(project)], "forceReload": True}, 2
                )
                skills = data["data"][0]["skills"]
                matches = [s for s in skills if s["name"] == "realistic"]
                self.assertEqual(len(matches), 1)
                self.assertTrue(matches[0]["enabled"])
                self.assertEqual(
                    Path(matches[0]["path"]), project / TARGETS["codex"] / "SKILL.md"
                )
            finally:
                watchdog.cancel()
                server.kill()

    def test_claude_code_discovery(self):
        command = self.native("claude") + [
            "--print",
            "--verbose",
            "--no-session-persistence",
            "--strict-mcp-config",
            "--input-format",
            "stream-json",
            "--output-format",
            "stream-json",
        ]
        initialize = {
            "type": "control_request",
            "request_id": "1",
            "request": {"subtype": "initialize"},
        }
        result = subprocess.check_output(
            command,
            **self.targets["claude-code"],
            input=json.dumps(initialize) + "\n",
            timeout=20,
        )
        for line in result.splitlines():
            event = json.loads(line)
            if (
                event["type"] == "control_response"
                and event["response"]["request_id"] == "1"
            ):
                commands = event["response"]["response"]["commands"]
                self.assertEqual(
                    [item["name"] for item in commands].count("realistic"), 1
                )
                return
        self.fail("Claude Code did not answer initialize")


if __name__ == "__main__":
    unittest.main()
