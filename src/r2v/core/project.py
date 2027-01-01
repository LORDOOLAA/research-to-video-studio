"""Project state on disk.

A project is a directory. ``.r2v/project.json`` holds the only mutable state the
framework keeps, and it is deliberately small: an id, the channel, which stage
last completed, and per-stage status. Everything else is an artifact file, so a
project can be inspected, diffed, copied and resumed without a database.
"""
from __future__ import annotations

import json
import secrets
from pathlib import Path

from .errors import ArtifactError
from .freshness import dependants
from .util import atomic_write_json, now_iso, read_json

PROJECT_FILE = "project.json"
STATE_DIR = ".r2v"


class Project:
    def __init__(self, root: Path, meta: dict):
        self.root = Path(root)
        self.meta = meta

    # -- lifecycle ------------------------------------------------------
    @classmethod
    def init(cls, root: str | Path, channel: str = "example", title: str = "",
             project_id: str | None = None) -> "Project":
        root = Path(root)
        state = root / STATE_DIR
        if (state / PROJECT_FILE).exists():
            raise ArtifactError(f"{root} already contains a project ({state / PROJECT_FILE})")
        for sub in (state / "stages", state / "logs", state / "cache", root / "artifacts", root / "media"):
            sub.mkdir(parents=True, exist_ok=True)
        meta = {
            "schema": 1,
            "id": project_id or f"prj-{secrets.token_hex(6)}",
            "channel": channel,
            "title": title,
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "completed_stages": [],
            "stage_status": {},
        }
        project = cls(root, meta)
        project.save()
        return project

    @classmethod
    def open(cls, root: str | Path) -> "Project":
        root = Path(root)
        path = root / STATE_DIR / PROJECT_FILE
        if not path.exists():
            raise ArtifactError(
                f"no project at {root}: {path} does not exist. Run `r2v init {root}` first."
            )
        meta = read_json(path)
        if meta.get("schema") != 1:
            raise ArtifactError(f"{path}: unknown project schema {meta.get('schema')!r}")
        return cls(root, meta)

    def save(self) -> None:
        self.meta["updated_at"] = now_iso()
        atomic_write_json(self.root / STATE_DIR / PROJECT_FILE, self.meta)

    # -- paths ----------------------------------------------------------
    @property
    def state_dir(self) -> Path:
        return self.root / STATE_DIR

    @property
    def artifacts_dir(self) -> Path:
        return self.root / "artifacts"

    @property
    def media_dir(self) -> Path:
        return self.root / "media"

    @property
    def log_path(self) -> Path:
        return self.state_dir / "logs" / "run.log"

    def stage_dir(self, stage: str) -> Path:
        path = self.state_dir / "stages" / stage
        path.mkdir(parents=True, exist_ok=True)
        return path

    def media_path(self, *parts: str) -> Path:
        path = self.media_dir.joinpath(*parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    # -- stage bookkeeping ---------------------------------------------
    def mark(self, stage: str, status: str, detail: str = "") -> None:
        self.meta.setdefault("stage_status", {})[stage] = {
            "status": status,
            "at": now_iso(),
            "detail": detail,
        }
        if status == "done" and stage not in self.meta["completed_stages"]:
            self.meta["completed_stages"].append(stage)
        # Anything built from this stage was built from what it held before.
        for name in dependants(stage):
            record = self.meta["stage_status"].get(name)
            if record:
                record["status"] = "stale"
                record["detail"] = f"{stage} ran again"
                if name in self.meta["completed_stages"]:
                    self.meta["completed_stages"].remove(name)
        self.save()

    def stage_state(self, stage: str) -> str:
        return (self.meta.get("stage_status", {}).get(stage) or {}).get("status", "pending")

    def summary(self) -> str:
        done = ", ".join(self.meta.get("completed_stages", [])) or "none"
        return (f"project {self.meta['id']}  channel={self.meta['channel']}  "
                f"title={self.meta.get('title') or '(untitled)'}\ncompleted stages: {done}")

    def to_json(self) -> dict:
        return json.loads(json.dumps(self.meta))
