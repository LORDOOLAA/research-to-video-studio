"""Error types.

Every failure the framework can name gets its own type, because a caller that
only ever sees ``Exception`` cannot tell a missing engine from a malformed
artifact, and those two need different answers: one is a skip, the other is a
bug in whatever wrote the file.
"""
from __future__ import annotations


class R2VError(Exception):
    """Base class. ``exit_code`` lets the CLI map failures to shell status."""

    exit_code = 1


class ConfigError(R2VError):
    """The configuration is missing, unreadable, or contradictory."""

    exit_code = 2


class SchemaError(R2VError):
    """An artifact does not satisfy its schema or its cross-artifact invariants."""

    exit_code = 3

    def __init__(self, artifact: str, problems: list[str]):
        self.artifact = artifact
        self.problems = problems
        detail = "\n".join(f"  - {p}" for p in problems) or "  - (no detail)"
        super().__init__(f"{artifact} failed validation:\n{detail}")


class ArtifactError(R2VError):
    """An artifact is missing, unreadable, or written by an unknown schema version."""

    exit_code = 4


class EngineUnavailable(R2VError):
    """An engine was asked to render and cannot run here.

    This is a normal outcome, not a crash: the selector treats it as a refusal
    and moves to the next candidate. It is raised rather than returned so a
    caller cannot forget to check it.
    """

    exit_code = 5


class StageError(R2VError):
    """A pipeline stage cannot run: wrong inputs, wrong order, or unsupported verb."""

    exit_code = 6


class MediaError(R2VError):
    """ffmpeg or ffprobe failed, or produced something unusable."""

    exit_code = 7
