"""Execute bounded project commands and capture logs."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path


PRESETS = {
    "mini_world": {
        "label": "Miniature world demo",
        "argv": [sys.executable, "-m", "lessons.mini_world"],
    },
    "tests": {
        "label": "Run mini-world tests",
        "argv": [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"],
    },
}


def run_command(project_dir: str, preset: str = "mini_world",
                custom: str | None = None, timeout: int = 600) -> dict:
    root = Path(project_dir).expanduser().resolve()
    if not root.is_dir():
        return {
            "ok": False,
            "exit_code": 2,
            "duration_s": 0,
            "command": [],
            "stdout": "",
            "stderr": f"Not a directory: {root}",
        }

    if custom and custom.strip():
        # Shell form only when the user explicitly typed a custom command.
        command_display = custom.strip()
        use_shell = True
        argv = custom.strip()
    else:
        preset_info = PRESETS.get(preset) or PRESETS["mini_world"]
        argv = list(preset_info["argv"])
        command_display = " ".join(argv)
        use_shell = False

    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        [str(root), str(root / "src"), env.get("PYTHONPATH", "")]
    )

    started = time.time()
    try:
        completed = subprocess.run(
            argv,
            cwd=str(root),
            shell=use_shell,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        return {
            "ok": completed.returncode == 0,
            "exit_code": completed.returncode,
            "duration_s": round(time.time() - started, 3),
            "command": command_display,
            "stdout": completed.stdout[-200_000:],
            "stderr": completed.stderr[-50_000:],
            "project_dir": str(root),
            "preset": preset if not custom else "custom",
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "ok": False,
            "exit_code": 124,
            "duration_s": round(time.time() - started, 3),
            "command": command_display,
            "stdout": (exc.stdout or "")[-200_000:] if isinstance(exc.stdout, str) else "",
            "stderr": f"Timed out after {timeout}s",
            "project_dir": str(root),
            "preset": preset if not custom else "custom",
        }
