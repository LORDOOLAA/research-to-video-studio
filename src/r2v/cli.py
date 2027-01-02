"""The command line.

One command per stage, plus the inspection commands you need when a stage refuses.
Every command prints either a short human line or JSON with ``--json``; failures
exit non-zero with a message that says what to do next, not just what broke.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, pipeline
from .adapters.actscene import prepare_acts
from .adapters.registry import build_registry
from .modules.research.claims import bind_script
from .core import approvals
from .core.approvals import require_approval
from .core.freshness import digest, require_fresh
from .core.artifacts import ArtifactStore
from .core.config import Config
from .core.errors import R2VError, StageError
from .core.logging import configure, get_logger
from .core.media import version as media_version
from .core.project import Project
from .core.util import atomic_write_json, read_json, slugify

log = get_logger("cli")


def _ctx(args) -> tuple[Config, Project, ArtifactStore]:
    project = Project.open(args.project)
    overrides = {"channel": getattr(args, "channel", None)}
    config = Config.load(channel=getattr(args, "channel", None) or project.meta["channel"],
                         root=Path(args.project), overrides=overrides)
    configure("debug" if getattr(args, "verbose", False) else "info", project.log_path)
    store = pipeline.open_store(project)
    return config, project, store


def _print(data, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(data if isinstance(data, str) else json.dumps(data, indent=2, ensure_ascii=False))


# -- commands --------------------------------------------------------------
def cmd_init(args) -> int:
    project = Project.init(args.directory, channel=args.channel, title=args.title)
    print(f"created {project.root}  ({project.meta['id']}, channel {args.channel})")
    print(f"next: r2v discover \"<a research question>\" --project {args.directory}")
    return 0


def cmd_doctor(args) -> int:
    config = Config.load(channel=args.channel, root=Path(args.project))
    report = {
        "version": __version__,
        "channel": config.channel,
        "python": sys.version.split()[0],
        "media": media_version(),
        "engines": {},
        "providers": {},
    }
    registry = build_registry(config)
    for engine_id, adapter in registry.items():
        probe = adapter.probe()
        report["engines"][engine_id] = {
            "status": probe.status, "available": probe.available,
            "reason": probe.reason, "version": probe.version,
            "licence": adapter.capabilities.licence,
        }
    from .modules.audio.providers import build_provider, provider_ids
    for provider_id in provider_ids():
        provider = build_provider(provider_id, config)
        available, reason = provider.probe()
        report["providers"][provider_id] = {"available": available, "reason": reason}
    if args.json:
        _print(report, True)
    else:
        print(f"research-to-video-studio {report['version']}  (channel {report['channel']})")
        print(f"  python {report['python']}")
        print(f"  {report['media'].get('ffmpeg', 'ffmpeg unavailable')}")
        print("  engines:")
        for engine_id, info in report["engines"].items():
            mark = "ok  " if info["available"] else info["status"]
            print(f"    {engine_id:<10} {mark:<10} {info['reason']}")
        print("  voice providers:")
        for provider_id, info in report["providers"].items():
            print(f"    {provider_id:<10} {'ok' if info['available'] else 'unavailable'}"
                  f"  {info['reason']}")
    return 0


def cmd_adapters(args) -> int:
    config = Config.load(channel=args.channel, root=Path(args.project))
    rows = []
    for engine_id, adapter in build_registry(config).items():
        caps = adapter.capabilities
        probe = adapter.probe()
        rows.append({
            "id": engine_id,
            "kinds": list(caps.kinds),
            "transparency": caps.transparency,
            "video_out": caps.video_out,
            "licence": caps.licence,
            "requires": list(caps.requires),
            "status": probe.status,
            "reason": probe.reason,
            "notes": caps.notes,
        })
    if args.json:
        _print(rows, True)
    else:
        print(f"{'id':<10} {'status':<9} {'alpha':<6} {'licence':<12} kinds")
        for row in rows:
            print(f"{row['id']:<10} {row['status']:<9} {str(row['transparency']):<6} "
                  f"{row['licence']:<12} {', '.join(row['kinds'])[:70]}")
    return 0


def cmd_stage(args) -> int:
    if args.stage_command == "list":
        project = Project.open(args.project)
        store = pipeline.open_store(project)
        rows = pipeline.status(project, store)
        if args.json:
            _print(rows, True)
        else:
            print(f"{'stage':<12} {'artifact':<12} {'present':<8} {'kind':<14} summary")
            for row in rows:
                kind = "agent fills" if row["cognitive"] else "deterministic"
                print(f"{row['stage']:<12} {row['artifact']:<12} "
                      f"{str(row['present']):<8} {kind:<14} {row['summary']}")
        return 0
    config, project, store = _ctx(args)
    if args.stage_command == "prepare":
        result = pipeline.prepare(project, store, args.name, config)
        _print(result if args.json else
               f"prompt packet written: {result.get('prompt')}\n"
               f"fill it, then: r2v stage submit {args.name} <file.json>", args.json)
        return 0
    if args.stage_command == "submit":
        path = pipeline.submit(project, store, args.name, args.file)
        print(f"stored {path}")
        return 0
    raise StageError("stage takes list, prepare or submit")


def cmd_discover(args) -> int:
    from .modules.discovery import discover
    config, project, store = _ctx(args)
    result = discover(args.query, sources=args.sources.split(","), limit=args.limit,
                      mode=args.mode)
    store.write("candidates", result, producer="stage:discover")
    project.mark("discover", "done", f"{result['count']} candidates")
    if args.json:
        _print({"count": result["count"], "failures": result.get("failures", []),
                "top": [c["title"] for c in result["candidates"][:5]]}, True)
    else:
        print(f"{result['count']} candidates for {args.query!r}")
        for candidate in result["candidates"][:10]:
            print(f"  {candidate.get('year') or '----'}  {candidate['title'][:90]}")
        for failure in result.get("failures", []):
            print(f"  ! {failure['source']}: {failure['error']}")
    return 0


def cmd_evaluate(args) -> int:
    from .modules.evaluation import evaluate
    config, project, store = _ctx(args)
    candidates = pipeline.require(store, "candidates", "evaluate")
    scored = read_json(args.file)
    result = evaluate(scored)
    unknown = [paper_id for paper_id in scored if paper_id not in
               {candidate["id"] for candidate in candidates["candidates"]}]
    if unknown:
        print(f"warning: scored papers not in the candidate list: {unknown}", file=sys.stderr)
    store.write("evaluation", result, producer="stage:evaluate")
    project.mark("evaluate", "done", f"winner {result['winner']}")
    if args.json:
        _print(result, True)
    else:
        for entry in result["ranked"]:
            print(f"  {entry['percent']:6.2f}%  {entry['verdict']:<7} {entry['paper_id']}  "
                  f"{entry['title'][:60]}")
        print(f"winner: {result['winner']}")
    return 0


def cmd_curriculum(args) -> int:
    from .modules import curriculum as curriculum_module
    if args.action == "import":
        config, project, store = _ctx(args)
        graph = read_json(args.file)
        problems = curriculum_module.validate(graph)
        if problems:
            for problem in problems:
                print(f"  - {problem}", file=sys.stderr)
            return 3
        store.write("curriculum", graph, producer="curriculum import")
        print(f"stored curriculum: {len(graph['concepts'])} concepts")
        return 0
    config, project, store = _ctx(args)
    graph = store.read("curriculum")
    if args.action == "check":
        problems = curriculum_module.validate(graph)
        for problem in problems:
            print(f"  - {problem}")
        print("ok" if not problems else f"{len(problems)} problem(s)")
        return 0 if not problems else 3
    if args.action == "next":
        for season, name, prereq in curriculum_module.next_ready(graph):
            print(f"  S{season}  {name:<40} needs: {', '.join(prereq) or '-'}")
        return 0
    if args.action == "coverage":
        _print(curriculum_module.coverage(graph), args.json)
        return 0
    raise StageError("curriculum takes import, check, next or coverage")


def cmd_place(args) -> int:
    from .modules.curriculum import place
    config, project, store = _ctx(args)
    graph = store.read("curriculum")
    concepts = [part.strip() for part in args.concepts.split(",") if part.strip()]
    result = place(graph, args.paper_id, concepts, episode=args.episode)
    store.write("placement", result, producer="stage:place")
    project.mark("place", "done" if not result["blocked"] else "blocked",
                 "; ".join(result["blocked"])[:200])
    if result["blocked"]:
        print("blocked:")
        for item in result["blocked"]:
            print(f"  - {item}")
        return 1
    print(f"placed {len(concepts)} concept(s); prerequisites met by: "
          f"{result['prerequisites_met_by'] or 'nothing outstanding'}")
    return 0


def cmd_claims(args) -> int:
    from .modules.research.claims import by_provenance, traceability, verify
    config, project, store = _ctx(args)
    ledger = read_json(args.ledger) if args.ledger else store.read("claims")
    analysis = read_json(args.analysis) if args.analysis else (
        store.read("analysis") if store.exists("analysis") else None)
    problems = verify(ledger, analysis)
    report = {"claims": len(ledger.get("claims", [])), "problems": problems,
              "by_provenance": by_provenance(ledger)}
    if store.exists("script"):
        report["traceability"] = traceability(store.read("script").get("scenes", []), ledger)
    if args.json:
        _print(report, True)
    else:
        for problem in problems:
            print(f"  - {problem}")
        print(f"{report['claims']} claims, {len(problems)} problem(s); "
              f"by provenance: {report['by_provenance']}")
    return 0 if not problems else 3


def cmd_script(args) -> int:
    from .modules.story.script import check_script
    config, project, store = _ctx(args)
    script = read_json(args.file) if args.file else store.read("script")
    ledger = store.read("claims") if store.exists("claims") else None
    problems = check_script(script, ledger,
                            words_per_second=float(config.get("audio.words_per_second", 2.4)),
                            max_scene_s=float(config.get("direction.max_scene_s", 45.0)))
    for problem in problems:
        print(f"  - {problem}")
    print(f"{len(script.get('scenes', []))} scenes, {len(problems)} problem(s)")
    return 0 if not problems else 3


def cmd_storyboard(args) -> int:
    from .modules.story.script import check_storyboard, storyboard_from_script
    config, project, store = _ctx(args)
    script = store.read("script")
    kinds = read_json(args.kinds) if args.kinds else {}
    storyboard = storyboard_from_script(
        script, kinds, float(config.get("audio.words_per_second", 2.4)))
    problems = check_storyboard(
        storyboard, script,
        store.read("claims") if store.exists("claims") else None,
        target_minutes=float(config.get("story.target_minutes", 12.0)),
        tolerance_minutes=float(config.get("story.runtime_tolerance_minutes", 4.0)),
        min_scene_s=float(config.get("direction.min_scene_s", 4.0)),
        max_scene_s=float(config.get("direction.max_scene_s", 45.0)))
    store.write("storyboard", storyboard, producer="stage:storyboard")
    project.mark("storyboard", "done" if not problems else "draft",
                 f"{len(storyboard['scenes'])} scenes")
    for problem in problems:
        print(f"  - {problem}")
    total = sum(scene["duration_s"] for scene in storyboard["scenes"])
    print(f"{len(storyboard['scenes'])} scenes, {total / 60:.1f} min, {len(problems)} problem(s)")
    return 0 if not problems else 1


def cmd_scenes(args) -> int:
    from .modules.direction import Selector, build_scenes, check_scenes
    config, project, store = _ctx(args)
    require_fresh(store, "storyboard")
    require_approval(project, store, "script")
    storyboard = store.read("storyboard")
    script = store.read("script")
    storyboard = prepare_acts(storyboard, project.root, project.media_dir / "acts")
    registry = build_registry(config)
    selector = Selector(registry, config)
    scenes = build_scenes(storyboard, script, config.identity, selector, config,
                          episode=project.meta.get("title", ""))
    problems = check_scenes(scenes, storyboard, config)
    # What an act shows is only known once it is expanded, so it is checked here.
    if any("act_spec" in (e.get("content") or {}) for e in storyboard["scenes"]):
        ledger = store.read("claims") if store.exists("claims") else {"claims": []}
        unbound = bind_script(script, storyboard["scenes"], ledger)["unbound"]
        if unbound:
            raise StageError("an act shows numbers no claim carries:\n  " + "\n  ".join(unbound))
    store.write("scenes", scenes, producer="stage:scenes")
    project.mark("scenes", "done" if not problems else "blocked",
                 f"{len(scenes['scenes'])} scenes")
    for scene in scenes["scenes"]:
        print(f"  {scene['id']:<5} {scene['visual']['kind']:<20} -> "
              f"{scene['engine']['id'] or 'NO ENGINE':<10} {scene['engine']['reason'][:80]}")
    for problem in problems:
        print(f"  ! {problem}")
    return 0 if not problems else 1


def cmd_render(args) -> int:
    from .adapters.base import RenderContext
    from .modules.video.composite import composite
    config, project, store = _ctx(args)
    require_fresh(store, "scenes", "narration")
    require_approval(project, store, "script")
    scenes = store.read("scenes")
    # What this render is made from, before narration timing is folded in below.
    sources = {"scenes": digest(scenes),
               "narration": digest(store.read("narration")) if store.exists("narration") else None}
    registry = build_registry(config)
    # --only renders a subset, which is what a long episode needs when one scene
    # is being fixed: re-rendering twenty minutes to change one card is waste.
    if getattr(args, "only", None):
        wanted = {part.strip() for part in args.only.split(",") if part.strip()}
        missing = wanted - {scene["id"] for scene in scenes["scenes"]}
        if missing:
            raise StageError(f"--only names scenes that do not exist: {sorted(missing)}")
        scenes["scenes"] = [scene for scene in scenes["scenes"] if scene["id"] in wanted]
    # A scene is authored for the time it is on screen, and the time it is on
    # screen is the narration's, not the storyboard's estimate: the master pads
    # video to narration, so a scene planned at 11s and narrated at 15s used to
    # spend its last four seconds as a frozen frame. Authoring the page for the
    # narrated length spreads the reveals across the real duration and removes
    # the freeze instead of hiding it.
    narration = store.read("narration") if store.exists("narration") else None
    if narration:
        measured = {segment["id"]: float(segment["duration_s"])
                    for segment in narration.get("segments", []) if segment.get("duration_s")}
        for scene in scenes["scenes"]:
            spoken = measured.get(scene["id"])
            planned = float((scene.get("duration") or {}).get("target_s") or 0.0)
            if spoken and spoken > planned:
                scene.setdefault("duration", {})["target_s"] = round(spoken, 3)
                scene["duration"]["authored_for_narration_s"] = round(spoken, 3)

    results, failures = [], []
    for scene in scenes["scenes"]:
        engine_id = scene["engine"]["id"]
        adapter = registry.get(engine_id)
        if adapter is None:
            failures.append(f"{scene['id']}: no adapter {engine_id!r}")
            continue
        context = RenderContext(
            workdir=project.state_dir / "render" / scene["id"],
            media_dir=project.media_path("clips"),
            fps=int(config.get("video.fps", 30)),
            width=int(config.get("video.width", 1920)),
            height=int(config.get("video.height", 1080)),
            ground=config.identity["ground"],
            identity=config.identity,
            crf=int(config.get("video.crf", 18)),
            preset=str(config.get("video.preset", "veryfast")),
            extra={"chrome": config.engine_root("chrome")},
        )
        context.workdir.mkdir(parents=True, exist_ok=True)
        print(f"  rendering {scene['id']} with {engine_id}…", file=sys.stderr)
        try:
            result = adapter.render(scene, context)
        except Exception as exc:  # noqa: BLE001 - one bad scene must not lose the others
            failures.append(f"{scene['id']}: {type(exc).__name__}: {exc}")
            continue
        if not result.ok:
            failures.append(f"{scene['id']}: engine returned no usable clip")
            continue
        results.append({"scene_id": result.scene_id, "engine": result.engine,
                        "clip": result.clip, "alpha": result.alpha,
                        "duration_s": result.duration_s, "frames": result.frames,
                        "facts": result.facts, "log": result.log})

    composed = composite(results, project.media_path("composite"), config) if results else []
    record = {"scenes": results, "composed": composed, "failures": failures, "sources": sources}
    previous_path = project.media_dir / "render" / "results.json"
    if getattr(args, "only", None) and previous_path.exists():
        # Merge a partial render into the previous record instead of dropping the
        # scenes that were not re-rendered.
        previous = read_json(previous_path)
        kept_scenes = {scene["scene_id"]: scene for scene in previous.get("scenes", [])}
        kept_composed = {entry["scene_id"]: entry for entry in previous.get("composed", [])}
        for entry in results:
            kept_scenes[entry["scene_id"]] = entry
        for entry in composed:
            kept_composed[entry["scene_id"]] = entry
        order = [scene["id"] for scene in store.read("scenes")["scenes"]]
        record = {"scenes": [kept_scenes[i] for i in order if i in kept_scenes],
                  "composed": [kept_composed[i] for i in order if i in kept_composed],
                  "failures": failures, "sources": sources}
        # Re-rendering one scene does not freshen the others.
        if previous.get("sources") != sources:
            record["scenes"] = [e for e in record["scenes"] if e["scene_id"] in {r["scene_id"] for r in results}]
            record["composed"] = [e for e in record["composed"] if e["scene_id"] in {c["scene_id"] for c in composed}]
    atomic_write_json(previous_path, record)
    missing = [scene["id"] for scene in store.read("scenes")["scenes"]
               if scene["id"] not in {entry["scene_id"] for entry in record["composed"]}]
    project.mark("render", "done" if not failures and not missing else "partial",
                 f"{len(results)} rendered, {len(failures)} failed")
    for entry in composed:
        check = entry.get("background_check", {})
        print(f"  {entry['scene_id']:<5} {entry['engine']:<10} {entry['duration_s']:6.2f}s  "
              f"bg {check.get('dominant')} ({check.get('dominant_share')}) "
              f"{'ok' if check.get('pass') else 'FAIL'}")
    for failure in failures:
        print(f"  ! {failure}", file=sys.stderr)
    return 0 if not failures else 1


def cmd_narrate(args) -> int:
    from .modules.audio import build_provider, narrate
    config, project, store = _ctx(args)
    require_fresh(store, "script")
    require_approval(project, store, "script")
    script = store.read("script")
    provider_id = args.provider or config.get("audio.provider", "silent")
    provider = build_provider(provider_id, config)
    available, reason = provider.probe()
    if not available:
        raise StageError(f"voice provider {provider_id!r} is unavailable: {reason}")
    if hasattr(provider, "prepare"):
        provider.prepare(script, project.root / "voice")
    narration = narrate(script, project.media_path("narration"), provider, config,
                        voice=args.voice or "", speed=float(config.get("audio.speed", 1.0)))
    store.write("narration", narration, producer="stage:narrate")
    project.mark("narrate", "done", f"{len(narration['segments'])} segments")
    print(f"{len(narration['segments'])} segments, {narration['total_s']:.1f}s "
          f"({provider_id})")
    return 0


def cmd_assemble(args) -> int:
    from .modules.video.assemble import assemble, build_timeline
    config, project, store = _ctx(args)
    require_fresh(store, "scenes", "narration")
    narration = store.read("narration")
    script = store.read("script")
    record = read_json(project.media_dir / "render" / "results.json")
    now = {"scenes": digest(store.read("scenes")), "narration": digest(narration)}
    if record.get("sources") != now:
        raise StageError("the scenes or the narration changed after the render: run `r2v render` again")
    missing = [scene["id"] for scene in store.read("scenes")["scenes"]
               if scene["id"] not in {entry["scene_id"] for entry in record["composed"]}]
    if missing:
        raise StageError(f"these scenes are not rendered: {', '.join(missing)}")
    if record.get("failures"):
        raise StageError(
            "the render stage reported failures; fix them before assembling:\n  "
            + "\n  ".join(record["failures"])
        )
    composed = record["composed"]
    timeline = build_timeline(composed, narration, config)
    result = assemble(timeline, narration, script, project.media_path("master"), config,
                      fps=int(config.get("video.fps", 30)))
    timeline = result["timeline"]
    artifact = {
        "episode": project.meta.get("title", ""),
        "width": result["width"],
        "height": result["height"],
        "fps": int(round(result["fps"])) or int(config.get("video.fps", 30)),
        "ground": config.identity["ground"],
        "master": result["master"],
        "subtitles": result["subtitles"],
        "total_s": result["duration_s"],
        "clips": timeline,
    }
    store.write("timeline", artifact, producer="stage:assemble")
    atomic_write_json(project.media_dir / "master" / "assemble.json", result)
    project.mark("assemble", "done", f"{result['duration_s']:.1f}s")
    print(f"master {result['master']}  {result['duration_s']:.1f}s  "
          f"{result['width']}x{result['height']}  silent={result['silent_narration']}")
    return 0


def cmd_qa(args) -> int:
    from .modules.qa import run_checks
    config, project, store = _ctx(args)
    require_fresh(store, "timeline")
    record = read_json(project.media_dir / "render" / "results.json")
    assemble_record = read_json(project.media_dir / "master" / "assemble.json")
    timeline = store.read("timeline")
    facts = {scene["scene_id"]: scene.get("facts", {}) for scene in record["scenes"]}
    report = run_checks({
        "config": config,
        "timeline": timeline["clips"],
        "narration": store.read("narration"),
        "scenes": store.read("scenes"),
        "script": store.read("script"),
        "ledger": store.read("claims"),
        "analysis": store.read("analysis") if store.exists("analysis") else None,
        "master": timeline["master"],
        "subtitles": timeline.get("subtitles"),
        "render_facts": facts,
        "loudness": assemble_record.get("loudness", {}),
        "silent_narration": assemble_record.get("silent_narration", False),
        "episode": project.meta.get("title", ""),
        "planned_duration": sum(entry["duration_s"] for entry in timeline["clips"]),
        "master_duration": timeline["total_s"],
        "publish": store.read("publish") if store.exists("publish") else None,
    })
    store.write("qa-report", report, producer="stage:qa")
    project.mark("qa", "done" if report["verdict"] != "fail" else "failed",
                 report["verdict"])
    if args.json:
        _print(report, True)
    else:
        for check in report["checks"]:
            print(f"  {check['status']:<5} {check['id']:<22} {check['detail'][:90]}")
        print(f"verdict: {report['verdict']}  worst offset {report['worst_offset_ms']} ms")
    return 0 if report["verdict"] != "fail" else 1


def cmd_approve(args) -> int:
    config, project, store = _ctx(args)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise StageError("approval is for a person at a terminal; it cannot be piped or scripted")
    if args.gate == "final":
        require_fresh(store, "qa-report")
        if store.read("qa-report")["verdict"] == "fail":
            raise StageError("QA failed; fix that before approving the video")
        print(f"Watch the whole video first: {store.read('timeline')['master']}")
    else:
        require_fresh(store, args.gate)
        print(json.dumps(store.read(args.gate), indent=2, ensure_ascii=False))
    answer = input(f"\nType 'approve' to approve the {args.gate} as shown: ")
    if answer.strip() != "approve":
        print("not approved")
        return 1
    entry = approvals.record(project, store, args.gate, args.by)
    print(f"{args.gate} approved by {entry['by']}")
    return 0


def cmd_publish(args) -> int:
    from .modules.publish import build_kit
    config, project, store = _ctx(args)
    require_fresh(store, "qa-report")
    require_approval(project, store, "final")
    report = store.read("qa-report")
    if report["verdict"] == "fail":
        raise StageError("QA failed; refusing to prepare a publishing kit for an episode "
                         "that did not pass its own checks")
    # The picture gate fails here rather than in qa, so a preview stays reviewable and a
    # kit is never built on dead time. A deliberate hold is allowed, but it has to say
    # why: an override with a reason is a decision, and an override without one is a
    # threshold somebody switched off.
    picture_check = next((check for check in report.get("checks") or []
                          if check.get("id") == "picture.motion"), None)
    if picture_check and picture_check.get("status") == "warn":
        raise StageError(f"the picture gate failed: {picture_check['detail']}")
    timeline = store.read("timeline")
    script = store.read("script")
    ledger = store.read("claims")
    source = {}
    if store.exists("candidates") and store.exists("evaluation"):
        winner = store.read("evaluation").get("winner")
        for candidate in store.read("candidates")["candidates"]:
            if candidate["id"] == winner:
                source = {"title": candidate["title"], "url": candidate.get("url", ""),
                          "publication_status": candidate.get("publication_status", "")}
    artifact = build_kit(
        title=args.title or script.get("title") or project.meta.get("title") or "untitled",
        script=script, timeline=timeline["clips"], narration=store.read("narration"),
        ledger=ledger, config=config, out_dir=project.media_path("publish"),
        master=timeline["master"], subtitles=timeline.get("subtitles"), source=source)
    store.write("publish", artifact, producer="stage:publish")
    project.mark("publish", "done", f"{len(artifact['files'])} files")
    problems = artifact["validation"]["problems"]
    print(f"kit written to {project.media_dir / 'publish'}  "
          f"({len(artifact['chapters'])} chapters)")
    for problem in problems:
        print(f"  ! {problem}")
    print("this kit is not uploaded anywhere: uploading is a person's action")
    return 0 if not problems else 1


def cmd_status(args) -> int:
    config, project, store = _ctx(args)
    print(project.summary())
    for row in pipeline.status(project, store):
        print(f"  {row['stage']:<12} {row['state']:<9} artifact={row['artifact']:<12} "
              f"{'present' if row['present'] else '-'}")
    return 0


def cmd_config(args) -> int:
    config = Config.load(channel=args.channel, root=Path(args.project))
    _print(config.as_dict(), True)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="r2v",
        description="Turn research papers into educational videos, stage by stage.",
    )
    parser.add_argument("--project", default=".", help="project directory (default: .)")
    parser.add_argument("--channel", default=None, help="channel name (default: from project)")
    parser.add_argument("--verbose", action="store_true", help="debug logging")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--version", action="version", version=f"r2v {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create a project")
    p.add_argument("directory")
    p.add_argument("--channel", default="example")
    p.add_argument("--title", default="")
    p.set_defaults(func=cmd_init)

    sub.add_parser("doctor", help="what is installed and what can run").set_defaults(func=cmd_doctor)
    sub.add_parser("adapters", help="list engines and their capabilities").set_defaults(func=cmd_adapters)
    sub.add_parser("status", help="stage-by-stage project state").set_defaults(func=cmd_status)
    sub.add_parser("config", help="print the resolved configuration").set_defaults(func=cmd_config)

    p = sub.add_parser("stage", help="list stages, prepare a prompt packet, submit an artifact")
    stage_sub = p.add_subparsers(dest="stage_command", required=True)
    stage_sub.add_parser("list")
    prep = stage_sub.add_parser("prepare")
    prep.add_argument("name")
    subm = stage_sub.add_parser("submit")
    subm.add_argument("name")
    subm.add_argument("file")
    p.set_defaults(func=cmd_stage)

    p = sub.add_parser("discover", help="search arXiv, OpenAlex and Crossref")
    p.add_argument("query")
    p.add_argument("--sources", default="arxiv,openalex,crossref")
    p.add_argument("--limit", type=int, default=15)
    p.add_argument("--mode", choices=["research", "teaching"], default="research")
    p.set_defaults(func=cmd_discover)

    p = sub.add_parser("evaluate", help="score candidates from a scores file")
    p.add_argument("file")
    p.set_defaults(func=cmd_evaluate)

    p = sub.add_parser("curriculum", help="import, check and read the concept graph")
    p.add_argument("action", choices=["import", "check", "next", "coverage"])
    p.add_argument("file", nargs="?")
    p.set_defaults(func=cmd_curriculum)

    p = sub.add_parser("place", help="check a paper's concepts against the curriculum")
    p.add_argument("--concepts", required=True, help="comma-separated concept names")
    p.add_argument("--paper-id", default="")
    p.add_argument("--episode", default=None)
    p.set_defaults(func=cmd_place)

    p = sub.add_parser("claims", help="verify the claims ledger")
    p.add_argument("--ledger", default=None)
    p.add_argument("--analysis", default=None)
    p.set_defaults(func=cmd_claims)

    p = sub.add_parser("script", help="check a script")
    p.add_argument("--file", default=None)
    p.set_defaults(func=cmd_script)

    p = sub.add_parser("storyboard", help="build a first-cut storyboard from the script")
    p.add_argument("action", choices=["build"])
    p.add_argument("--kinds", default=None, help="JSON file mapping scene id to visual kind")
    p.set_defaults(func=cmd_storyboard)

    p = sub.add_parser("scenes", help="build scene specs and choose engines")
    p.add_argument("action", choices=["build"])
    p.set_defaults(func=cmd_scenes)

    p = sub.add_parser("render", help="render and composite scenes")
    p.add_argument("--only", default=None, help="comma-separated scene ids to render")
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("narrate", help="generate narration audio")
    p.add_argument("--provider", default=None)
    p.add_argument("--voice", default=None)
    p.set_defaults(func=cmd_narrate)

    p = sub.add_parser("approve", help="a person approves the claims, the script or the video")
    p.add_argument("gate", choices=approvals.GATES)
    p.add_argument("--by", required=True, help="your name")
    p.set_defaults(func=cmd_approve)
    sub.add_parser("assemble", help="assemble the master video").set_defaults(func=cmd_assemble)
    sub.add_parser("qa", help="run the quality checks").set_defaults(func=cmd_qa)

    p = sub.add_parser("publish-prep", help="build the publishing kit (never uploads)")
    p.add_argument("--title", default=None)
    p.set_defaults(func=cmd_publish)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except R2VError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.exit_code
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
