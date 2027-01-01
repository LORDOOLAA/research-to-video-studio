"""The pipeline: stages, their artifacts, and the prompt packets agents fill in.

Each stage declares what it needs and what it produces. The deterministic stages
have a runner here; the cognitive ones do not, by design. They write a packet and
wait for an artifact, which is what keeps the framework model-agnostic and free.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from .core.resources import resource
from .core.approvals import require_approval
from .core.artifacts import ArtifactStore
from .core.config import Config
from .core.errors import StageError
from .core.project import Project


@dataclass
class StageSpec:
    name: str
    artifact: str
    needs: list[str] = field(default_factory=list)
    cognitive: bool = False
    summary: str = ""
    instructions: str = ""


STAGES: list[StageSpec] = [
    StageSpec("discover", "candidates", [], False,
              "Search the scholarly sources for candidate papers.",
              "Run `r2v discover <query>`. Ranking is by relevance from the sources, "
              "not by citation count: popularity is not quality."),
    StageSpec("evaluate", "evaluation", ["candidates"], True,
              "Score candidates on the rubric and pick one.",
              "Fill `scores.json` with an integer 0-5 and a written justification for every "
              "axis, then run `r2v evaluate scores.json`. A score without a reason is refused, "
              "and a hard rejection overrides the total."),
    StageSpec("place", "placement", ["evaluation"], False,
              "Check the paper's concepts against the curriculum.",
              "Run `r2v place --concepts a,b,c --paper-id <id>`. It refuses concepts the graph "
              "does not know and concepts whose prerequisites no finished episode teaches."),
    StageSpec("research", "analysis", ["evaluation"], True,
              "Read the paper properly: method, results, limitations, and what you tried yourself.",
              "Write `analysis.json`. Separate what the paper claims from what you reproduced; "
              "`code` must be the path of the file you ran, next to analysis.json. "
              "record every reproduction with an id and a status so claims can point at it."),
    StageSpec("verify", "claims", ["analysis"], True,
              "Build the claims ledger every on-screen number must trace to.",
              "Write `claims.json`. Every claim needs a provenance class and a locator "
              "(section, table, figure, page). Claims classed `reproduced` or "
              "`original_experiment` must name a reproduction that exists in the analysis."),
    StageSpec("story", "script", ["claims"], True,
              "Write the spoken script, scene by scene.",
              "Write `script.json`. Each scene states the idea the viewer leaves with, its "
              "narration, and the claim ids it asserts. Explain, do not summarise."),
    StageSpec("storyboard", "storyboard", ["script"], False,
              "Turn the script into timed scenes and visual intent.",
              "Run `r2v storyboard build` for a first cut, then edit durations, visual kinds "
              "and content by hand. Every scene must earn its place."),
    StageSpec("scenes", "scenes", ["storyboard", "script"], False,
              "Build scene/1 specifications and choose an engine for each.",
              "Run `r2v scenes build`. Refusals are recorded per engine so you can see why a "
              "scene went where it did."),
    StageSpec("narrate", "narration", ["script"], False,
              "Produce one audio file per scene and measure it.",
              "Run `r2v narrate --provider silent` (or a real provider)."),
    StageSpec("render", "timeline", ["scenes", "narrate"], False,
              "Render every scene and composite it onto the channel ground.",
              "Run `r2v render`."),
    StageSpec("assemble", "timeline", ["render", "narrate"], False,
              "Place clips on the narration timeline and master the result.",
              "Run `r2v assemble`."),
    StageSpec("qa", "qa-report", ["assemble", "scenes", "script", "claims"], False,
              "Check the assembled episode and report numbers.",
              "Run `r2v qa`."),
    StageSpec("publish", "publish", ["qa"], False,
              "Prepare the publishing kit. It never uploads.",
              "Run `r2v publish-prep`."),
]

STAGE_BY_NAME = {stage.name: stage for stage in STAGES}
COGNITIVE = {stage.name for stage in STAGES if stage.cognitive}


def schemas_dir() -> Path:
    return resource("schemas")


def open_store(project: Project) -> ArtifactStore:
    return ArtifactStore(project, schemas_dir())


def require(store: ArtifactStore, name: str, stage: str) -> dict:
    if not store.exists(name):
        raise StageError(
            f"stage {stage!r} needs the {name!r} artifact, which does not exist yet. "
            f"Run the stage that produces it, or `r2v stage prepare <stage>` to see what it expects."
        )
    return store.read(name)


def prepare(project: Project, store: ArtifactStore, stage_name: str, config: Config) -> dict:
    stage = STAGE_BY_NAME.get(stage_name)
    if stage is None:
        raise StageError(f"unknown stage {stage_name!r}; known: {[s.name for s in STAGES]}")
    if not stage.cognitive:
        raise StageError(
            f"{stage_name!r} is deterministic: run it with `r2v {stage_name}`. "
            f"Only {sorted(COGNITIVE)} take a prompt packet."
        )
    out_dir = project.stage_dir(stage_name)
    inputs = {}
    for name in stage.needs:
        if store.exists(name):
            inputs[name] = store.read(name)
    prompt = _prompt(stage, inputs, config, store, out_dir)
    provider = _provider(config)
    result = provider.complete(prompt, store.schema(stage.artifact), out_dir)
    return {"stage": stage_name, "artifact": stage.artifact, "inputs": list(inputs),
            **result}


# Above this many characters an input goes in its own file, whole.
INLINE_LIMIT = 12_000


def _prompt(stage: StageSpec, inputs: dict, config: Config, store: ArtifactStore,
            out_dir: Path) -> str:
    identity = config.identity
    lines = [
        f"# Stage: {stage.name}",
        "",
        stage.summary,
        "",
        "## What to do",
        "",
        stage.instructions,
        "",
        f"## Output",
        "",
        f"Write one JSON object that satisfies `schemas/{stage.artifact}.schema.json`.",
        "Submit it with:",
        "",
        f"    r2v stage submit {stage.name} <file.json>",
        "",
        "The artifact is validated on submission; a schema violation is refused with the",
        "exact path and rule that failed.",
        "",
        "## Channel",
        "",
        f"- channel: {config.channel}",
        f"- target runtime: {config.get('story.target_minutes')} minutes",
        f"- ground {identity['ground']}, ink {identity['ink']}, accent {identity['accent']}",
        f"- scene limits: {config.get('direction.min_scene_s')}s to "
        f"{config.get('direction.max_scene_s')}s",
        "",
        "## Inputs",
        "",
    ]
    if not inputs:
        lines.append("_No upstream artifacts; this stage starts from the request._")
    for name, data in inputs.items():
        lines.append(f"### {name}")
        text = json.dumps(data, indent=2, ensure_ascii=False)
        if len(text) <= INLINE_LIMIT:
            lines += ["```json", text, "```"]
        else:
            whole = Path(out_dir) / f"input-{name}.json"
            whole.write_text(text, encoding="utf-8")
            lines.append(f"Too long to include here ({len(text)} characters). Read the whole of "
                         f"`{whole}` before writing anything.")
        lines.append("")
    return "\n".join(lines)


def submit(project: Project, store: ArtifactStore, stage_name: str, path: str | Path) -> Path:
    """Validate, then store.

    Two gates, not one. The schema catches shape; ``cross_checks`` catches the
    things a schema cannot express, such as a claim that points at a reproduction
    which does not exist, or a script that asserts a claim nobody wrote down. A
    packet that fails either gate is refused with the reasons, and nothing is
    stored.
    """
    stage = STAGE_BY_NAME.get(stage_name)
    if stage is None:
        raise StageError(f"unknown stage {stage_name!r}; known: {[s.name for s in STAGES]}")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "data" in data and "schema" in data:
        data = data["data"]  # accept an artifact envelope as well as bare data

    problems = store.validate(stage.artifact, data) + cross_checks(stage_name, data, store)
    evidence = []
    if stage_name == "research" and not problems:
        evidence, problems = _find_evidence(data, Path(path).resolve().parent, project.root.resolve())
    if problems:
        raise StageError(
            f"{stage_name!r} was refused; nothing was stored:\n  " + "\n  ".join(problems)
        )
    # After the content checks, so a wrong script is told what is wrong with it first.
    if stage_name == "story" and store.exists("claims"):
        require_approval(project, store, "claims")
    for record, source in evidence:
        # Keep a copy with the project, so the record still points at something
        # after the folder it was submitted from has gone.
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", record["id"]).strip(".") or "record"
        kept = project.artifacts_dir / "reproductions" / safe / source.name
        kept.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, kept)
        record["code_sha256"] = hashlib.sha256(kept.read_bytes()).hexdigest()
    written = store.write(stage.artifact, data, producer=f"stage:{stage_name}")
    project.mark(stage_name, "done", f"submitted {Path(path).name}")
    return written


def _resolve_inside(named: str, roots) -> Path | None:
    """A non-empty file inside one of the roots, or nothing."""
    for root in roots:
        try:
            candidate = (root / named).resolve()
            if candidate.is_relative_to(root) and candidate.is_file() and candidate.stat().st_size:
                return candidate
        except (OSError, ValueError):
            continue
    return None


def _find_evidence(analysis: dict, *roots: Path) -> tuple[list, list[str]]:
    """The code file behind each record that says something ran, and what came out.

    This proves the files exist. It does not prove the code ran or that running it
    produced that output, and nothing is executed here.
    """
    found, problems = [], []
    for record in analysis.get("reproductions", []) or []:
        status = record.get("status")
        if status not in ("reproduced", "attempted", "failed"):
            continue
        rid = record.get("id", "?")
        named = str(record.get("code", "")).strip()
        source = _resolve_inside(named, roots)
        if source is None:
            problems.append(
                f"reproduction {rid!r}: code must be the path of a non-empty file "
                f"next to the submitted analysis or inside the project, not {named[:80]!r}")
        else:
            found.append((record, source))
        if status == "reproduced":
            # A record that says it reproduced something has to point at the result.
            # Prose in the output field is a description of a result, not one.
            written = str(record.get("output", "")).strip()
            if _resolve_inside(written, roots) is None:
                problems.append(
                    f"reproduction {rid!r}: output must be the path of a non-empty file "
                    f"next to the submitted analysis or inside the project, not {written[:80]!r}")
    return found, problems


def cross_checks(stage_name: str, data: dict, store: ArtifactStore) -> list[str]:
    """Invariants that span artifacts, checked at submission rather than later."""
    from .modules.research.claims import verify as verify_claims
    from .modules.story.script import check_script, check_storyboard

    problems: list[str] = []
    if stage_name == "research":
        from .modules.research.claims import check_reproduction
        for record in data.get("reproductions", []) or []:
            problems.extend(check_reproduction(record))
        if not data.get("sections"):
            problems.append("an analysis with no sections has not read the paper")
        if not data.get("limitations"):
            problems.append("an analysis with no limitations is not an honest reading")
    elif stage_name == "verify":
        analysis = store.read("analysis") if store.exists("analysis") else None
        problems += verify_claims(data, analysis)
    elif stage_name == "story":
        ledger = store.read("claims") if store.exists("claims") else None
        problems += check_script(data, ledger)
    elif stage_name == "storyboard":
        # One branch for both gates. There used to be two ``elif`` branches with the
        # same condition, so the structural check below never ran.
        from .modules.research.claims import bind_script
        script = store.read("script") if store.exists("script") else None
        ledger = store.read("claims") if store.exists("claims") else None
        # The numbers in the picture and in the narration have to come from the
        # ledger, checked here so a fabricated sentence cannot reach a render.
        report = bind_script(script or {"scenes": []}, data.get("scenes") or [],
                             ledger or {"claims": []})
        problems += report["unbound"]
        if script is not None:
            # Coverage and claim checks only. Duration policy belongs to the
            # channel configuration at storyboard-build time; a submission gate
            # that hard-codes a scene-length floor refuses legitimate short scenes.
            problems += check_storyboard(data, script, ledger, target_minutes=0,
                                         tolerance_minutes=10_000, min_scene_s=0,
                                         max_scene_s=10_000)
    return problems


def _provider(config: Config):
    from .providers.model import build_provider
    return build_provider("manual", config)


def status(project: Project, store: ArtifactStore) -> list[dict]:
    rows = []
    for stage in STAGES:
        rows.append({
            "stage": stage.name,
            "artifact": stage.artifact,
            "present": store.exists(stage.artifact),
            "cognitive": stage.cognitive,
            "state": project.stage_state(stage.name),
            "summary": stage.summary,
        })
    return rows
