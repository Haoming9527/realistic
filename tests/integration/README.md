# Offline installation check

From a Git checkout with Python 3.9+, Node.js and a previously cached `npx skills` installer, run

```sh
python3 -B tests/integration/test_install.py -v
```

On Windows use `py -3 -B tests/integration/test_install.py -v`. The test reads npm’s existing `_npx` cache and copies the installer into temporary storage. Set `npm_config_cache` if your cache lives outside `~/.npm` or `%LOCALAPPDATA%\npm-cache` on Windows. No downloads or sign-in are required.

For each agent the test creates an empty project and a separate temporary home, then runs `npx --offline skills add <local-source> --skill realistic -a <agent> -y`. It removes the staged source before checking the installer’s project listing, installation path and every file against the working tree. This includes uncommitted edits and excludes Git-ignored caches.

| Agent | Project directory | Additional startup check |
| --- | --- | --- |
| `codex` | `.agents/skills/realistic` | The app server reports one enabled `realistic` entry with the expected `SKILL.md` path. |
| `claude-code` | `.claude/skills/realistic` | Claude Code lists `/realistic` once during initialization. |
| `cursor` | `.agents/skills/realistic` | Installer and file checks only. |

The installation and file checks run independently of Linux. Only the optional startup checks use Linux `unshare` to block network access. They send no user prompt and start no model turn. Check the test summary for skips if a CLI, the installer cache or network namespaces are unavailable.
