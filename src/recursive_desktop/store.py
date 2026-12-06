"""Local run history for the Recursive desktop app."""

from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path


def app_data_dir() -> Path:
    override = os.getenv("RECURSIVE_DATA_DIR", "").strip()
    if override:
        path = Path(override).expanduser().resolve()
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / "Recursive"
    elif sys.platform.startswith("win"):
        root = os.getenv("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        path = Path(root) / "Recursive"
    else:
        path = Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "recursive"
    path.mkdir(parents=True, exist_ok=True)
    (path / "runs").mkdir(parents=True, exist_ok=True)
    return path


def settings_path() -> Path:
    return app_data_dir() / "settings.json"


def default_settings() -> dict:
    return {
        "project_dir": "",
        "driver": "none",
        "driver_note": "",
        "api_key_set": False,
        "updates": {
            "automatic": False,
            "last_checked": "",
            "dismissed_tag": "",
        },
    }


def load_settings() -> dict:
    path = settings_path()
    base = default_settings()
    if not path.exists():
        return base
    try:
        data = json.loads(path.read_text())
        if not isinstance(data, dict):
            return base
        base.update({k: data.get(k, base.get(k)) for k in ("project_dir", "driver", "driver_note", "api_key_set")})
        updates = data.get("updates") if isinstance(data.get("updates"), dict) else {}
        base["updates"] = {
            "automatic": bool(updates.get("automatic", False)),
            "last_checked": str(updates.get("last_checked", "") or ""),
            "dismissed_tag": str(updates.get("dismissed_tag", "") or ""),
        }
        return base
    except Exception:
        return base


def save_settings(data: dict) -> None:
    path = settings_path()
    current = default_settings()
    current.update(data or {})
    updates = current.get("updates") if isinstance(current.get("updates"), dict) else {}
    current["updates"] = {
        "automatic": bool(updates.get("automatic", False)),
        "last_checked": str(updates.get("last_checked", "") or ""),
        "dismissed_tag": str(updates.get("dismissed_tag", "") or ""),
    }
    path.write_text(json.dumps(current, indent=2))
    try:
        path.chmod(0o600)
    except OSError:
        pass


def list_runs(limit: int = 50) -> list[dict]:
    runs_dir = app_data_dir() / "runs"
    files = sorted(runs_dir.glob("*.json"), reverse=True)
    out = []
    for path in files[:limit]:
        try:
            out.append(json.loads(path.read_text()))
        except Exception:
            continue
    return out


def save_run(record: dict) -> Path:
    runs_dir = app_data_dir() / "runs"
    run_id = record.get("id") or uuid.uuid4().hex[:12]
    record["id"] = run_id
    record.setdefault("created_at", datetime.now(timezone.utc).isoformat())
    path = runs_dir / f"{record['created_at'].replace(':', '')}_{run_id}.json"
    path.write_text(json.dumps(record, indent=2))
    return path


def delete_run(run_id: str) -> bool:
    runs_dir = app_data_dir() / "runs"
    deleted = False
    for path in runs_dir.glob(f"*_{run_id}.json"):
        path.unlink(missing_ok=True)
        deleted = True
    return deleted
