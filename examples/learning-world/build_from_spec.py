"""The reference act, generated from its declaration.

`build_act.py` next door is the hand-written version of the same act, kept on purpose:
when the same thing is expressed once as a loop and once as a declaration, the
differences between them are bugs in one or the other. The spec found one - a stagger
divided by columns instead of columns-minus-one, so the last climbing column arrived up
to 0.6 s early - and the spec is now the definition.
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
from r2v.spec.build import expand, load  # noqa: E402


def main() -> int:
    spec = load(HERE.parents[1] / "specs" / "learning-world.spec.json")
    narration = load(HERE / "narration-timed.json")
    act = expand(spec, narration)
    out = HERE / "act-learning.json"
    out.write_text(json.dumps(act, indent=1) + "\n")
    print(f"{len(act['objects'])} objects, {act['duration_s']:.3f}s -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
