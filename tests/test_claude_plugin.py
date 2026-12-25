"""Check the Claude Code marketplace without using the developer's settings."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OFFLINE = ["unshare", "--user", "--map-current-user", "--net", "--"]


class ClaudePlugin(unittest.TestCase):
    def test_marketplace_points_to_existing_skill(self):
        manifests = ROOT / ".claude-plugin"
        market = json.loads((manifests / "marketplace.json").read_text())
        (entry,) = market["plugins"]
        source = (ROOT / entry["source"]).resolve()
        self.assertEqual(source, ROOT)
        plugin = json.loads((source / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(entry["name"], plugin["name"])
        self.assertEqual(f"{entry['name']}@{market['name']}", "realistic@realistic")
        self.assertTrue((source / "skills/realistic/SKILL.md").is_file())

    def test_offline_plugin_discovery(self):
        if not shutil.which("claude") or not shutil.which("unshare"):
            self.skipTest("Requires Claude Code and unshare")
        probe = subprocess.run([*OFFLINE, "true"], capture_output=True, check=False)
        if probe.returncode:
            self.skipTest("Network namespaces unavailable")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        source, home, project = root / "source", root / "home", root / "project"
        home.mkdir()
        project.mkdir()
        for name in (".claude-plugin", "skills"):
            shutil.copytree(ROOT / name, source / name)

        def claude(*args, data=""):
            return subprocess.check_output(
                [*OFFLINE, "claude", *args],
                cwd=project,
                env={
                    "HOME": str(home),
                    "PATH": os.environ["PATH"],
                    "CLAUDE_CONFIG_DIR": str(home / ".claude"),
                    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
                },
                input=data,
                text=True,
                timeout=20,
            )

        claude("plugin", "marketplace", "add", str(source))
        claude("plugin", "install", "realistic@realistic")
        # Request only command discovery, without sending a prompt.
        output = claude(
            "--print",
            "--verbose",
            "--no-session-persistence",
            "--strict-mcp-config",
            "--input-format",
            "stream-json",
            "--output-format",
            "stream-json",
            data='{"type":"control_request","request_id":"1","request":{"subtype":"initialize"}}\n',
        )
        for event in map(json.loads, output.splitlines()):
            if (
                event["type"] == "control_response"
                and event["response"]["request_id"] == "1"
            ):
                commands = event["response"]["response"]["commands"]
                # Recent clients expose the short command as an alias.
                matches = [
                    cmd
                    for cmd in commands
                    if cmd["name"] == "realistic"
                    or "realistic" in cmd.get("aliases", [])
                ]
                self.assertEqual(len(matches), 1)
                return
        self.fail("Claude Code did not answer initialize")


if __name__ == "__main__":
    unittest.main()
