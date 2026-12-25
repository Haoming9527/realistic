"""Keep offline npm runs and agent homes inside the temporary test project."""

import os
import shutil
from pathlib import Path


def npm_command(name, *, windows=os.name == "nt"):
    # Windows ships the .cmd launcher alongside an extensionless shell script.
    return shutil.which(name + ".cmd" if windows else name)


def npm_cache(env, home, *, windows=os.name == "nt"):
    override = env.get("npm_config_cache") or env.get("NPM_CONFIG_CACHE")
    if override:
        return Path(override)
    if windows:
        return Path(env.get("LOCALAPPDATA") or home / "AppData" / "Local") / "npm-cache"
    return home / ".npm"


def offline_env(root, home, *, windows=os.name == "nt"):
    env = {
        "HOME": str(home),
        "PATH": os.environ["PATH"],
        "TMPDIR": str(root),
        "npm_config_cache": str(root / "npm-cache"),
        "npm_config_offline": "true",
        "npm_config_update_notifier": "false",
    }
    if windows:
        for key in ("SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT"):
            if key in os.environ:
                env[key] = os.environ[key]
        env.update(
            USERPROFILE=str(home),
            LOCALAPPDATA=str(home / "AppData" / "Local"),
            APPDATA=str(home / "AppData" / "Roaming"),
            TEMP=str(root),
            TMP=str(root),
        )
    return env
