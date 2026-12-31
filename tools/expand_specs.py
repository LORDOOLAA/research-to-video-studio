"""Expand every declared act into a scratch directory, and check the result.

An act is derivable from its spec and its narration, so the expansion is not committed:
it is megabytes, it grows with every act, and a copy in the repository is a second
source of truth that drifts from the declaration. What is committed is the spec, the
narration, and the digest of the expansion, so a change in either shows up as a failing
check rather than as a large diff nobody reads.

    python3 tools/expand_specs.py --out build/acts
    python3 tools/expand_specs.py --check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

from r2v.spec.build import expand, load  # noqa: E402

MANIFEST = ROOT / "specs" / "manifest.json"


def entries() -> list[dict]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["entries"]


def digest(act: dict) -> str:
    canonical = json.dumps(act, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def check() -> list[str]:
    """Expand every entry and compare it with what the manifest says it is."""
    problems = []
    for entry in entries():
        act = expand(load(ROOT / entry["spec"]), load(ROOT / entry["narration"]))
        got, count = digest(act), len(act["objects"])
        if got != entry["sha256"]:
            problems.append(f"{entry['act']}: expands to {got[:12]}, the manifest says "
                            f"{entry['sha256'][:12]}. If the change was intended, update the "
                            f"manifest with this digest.")
        if count != entry["objects"]:
            problems.append(f"{entry['act']}: expands to {count} objects, the manifest says "
                            f"{entry['objects']}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "build" / "acts"),
                        help="where to write the expansions (default build/acts)")
    parser.add_argument("--check", action="store_true",
                        help="verify each expansion against the manifest and write nothing")
    args = parser.parse_args()

    if args.check:
        problems = check()
        for line in problems:
            print(line, file=sys.stderr)
        print(f"{len(entries())} declared acts, {len(problems)} problems")
        return 1 if problems else 0

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    problems = []
    for entry in entries():
        act = expand(load(ROOT / entry["spec"]), load(ROOT / entry["narration"]))
        target = out / entry["act"]
        target.write_text(json.dumps(act, indent=1) + "\n", encoding="utf-8")
        got = digest(act)
        if got != entry["sha256"] or len(act["objects"]) != entry["objects"]:
            problems.append(entry["act"])
        print(f"{'ok  ' if entry['act'] not in problems else 'DIFF'} "
              f"{entry['act']:24s} {len(act['objects']):5d} objects  {got[:12]}  -> {target}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
