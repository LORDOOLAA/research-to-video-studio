"""Artifacts: the only way stages talk to each other.

Every stage reads named artifacts and writes one. Each file is validated against
its JSON Schema before it lands, so a stage that produced nonsense fails at the
boundary rather than three stages later.
"""
from __future__ import annotations

from pathlib import Path

from .errors import ArtifactError, SchemaError
from .freshness import input_digests
from .jsonschema_lite import validate as validate_json
from .util import atomic_write_json, now_iso, read_json


class ArtifactStore:
    def __init__(self, project, schemas_dir: str | Path):
        self.project = project
        self.schemas_dir = Path(schemas_dir)
        self._schema_cache: dict[str, dict] = {}

    # -- schemas --------------------------------------------------------
    def schema_path(self, name: str) -> Path:
        return self.schemas_dir / f"{name}.schema.json"

    def schema(self, name: str) -> dict:
        if name not in self._schema_cache:
            path = self.schema_path(name)
            if not path.exists():
                raise ArtifactError(f"no schema for artifact {name!r} (looked for {path})")
            self._schema_cache[name] = read_json(path)
        return self._schema_cache[name]

    def known(self) -> list[str]:
        return sorted(p.name.removesuffix(".schema.json") for p in self.schemas_dir.glob("*.schema.json"))

    # -- read/write -----------------------------------------------------
    def path(self, name: str) -> Path:
        return self.project.artifacts_dir / f"{name}.json"

    def exists(self, name: str) -> bool:
        return self.path(name).exists()

    def write(self, name: str, data: dict, producer: str = "r2v") -> Path:
        """Validate, then write. An invalid artifact is never stored."""
        problems = self.validate(name, data)
        if problems:
            raise SchemaError(name, problems)
        envelope = {
            "schema": f"r2v/{name}@1",
            "name": name,
            "created_at": now_iso(),
            "producer": producer,
            # What this was made from, so a later edit upstream can be seen.
            "inputs": input_digests(self, name),
            "data": data,
        }
        path = self.path(name)
        atomic_write_json(path, envelope)
        return path

    def read(self, name: str) -> dict:
        path = self.path(name)
        if not path.exists():
            raise ArtifactError(
                f"artifact {name!r} is missing ({path}). Run the stage that produces it first."
            )
        envelope = read_json(path)
        expected = f"r2v/{name}@1"
        if envelope.get("schema") != expected:
            raise ArtifactError(
                f"{path}: schema {envelope.get('schema')!r} is not {expected!r}. "
                f"Major-version changes are not silently upgraded; migrate the artifact."
            )
        return envelope["data"]

    def envelope(self, name: str) -> dict:
        return read_json(self.path(name))

    def validate(self, name: str, data: dict) -> list[str]:
        return validate_json(data, self.schema(name))

    def summary(self) -> list[dict]:
        out = []
        for schema_name in self.known():
            path = self.path(schema_name)
            if path.exists():
                envelope = read_json(path)
                out.append({"name": schema_name, "created_at": envelope.get("created_at"),
                            "producer": envelope.get("producer"), "bytes": path.stat().st_size})
        return out
