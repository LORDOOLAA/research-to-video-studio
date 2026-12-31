"""Check a bundle, or a range, before it leaves this machine.

Every failure that cost a night here was a process failure rather than a rendering one:
a bundle named in prose and never attached, a bundle based on a commit nobody else had,
a commit whose diff quietly deleted a colleague's work. Each of them is checkable in one
command, so this is that command.

It prints the head, the commits the bundle carries, the files it deletes and the files it
changes against the base, and it exits non-zero when the deletion list is anything other
than empty. A deletion is not always wrong - removing a generated file is a legitimate
change - so it can be allowed by exact path, and the allowance is printed as part of the
verdict rather than buried.

    python3 tools/check_bundle.py --bundle /downloads/r2v-foo.bundle
    python3 tools/check_bundle.py --range a7f054a..HEAD
    python3 tools/check_bundle.py --bundle b.bundle --allow examples/x/act-learning.json
"""
from __future__ import annotations

import argparse
import subprocess
import sys

REFUSED = 1
UNUSABLE = 2


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def bundle_facts(path: str) -> tuple[str, str | None]:
    """The head a bundle carries and the commit it needs to already exist."""
    heads = git("bundle", "list-heads", path).splitlines()
    if not heads:
        raise RuntimeError(f"{path} carries no refs")
    head = heads[0].split()[0]
    # "The bundle requires this ref:" is a header, and the sha is the line after it.
    verify = git("bundle", "verify", path).splitlines()
    base = None
    for index, line in enumerate(verify):
        if "requires this ref" in line.lower():
            for follow in verify[index + 1:]:
                token = follow.strip()
                if not token or token.lower().startswith("the bundle"):
                    continue
                base = token.split()[0]
                break
            break
    return head, base


def report(base: str, head: str, allowed: list[str]) -> int:
    commits = git("log", "--oneline", f"{base}..{head}").strip().splitlines()
    deleted = sorted({line for line in
                      git("log", "--diff-filter=D", "--name-only", "--format=",
                          f"{base}..{head}").splitlines() if line.strip()})
    changed = [line for line in git("diff", "--stat", f"{base}..{head}").splitlines()
               if line.strip() and " changed," not in line]

    print(f"base     {base}")
    print(f"head     {head}  {git('log', '-1', '--format=%s', head).strip()}")
    print(f"commits  {len(commits)}")
    for line in commits:
        print(f"         {line}")
    print(f"changed  {len(changed)} file(s)")
    for line in changed:
        print(f"         {line.strip()}")

    unexpected = [path for path in deleted if path not in allowed]
    print(f"deletes  {len(deleted)} file(s)")
    for path in deleted:
        mark = "allowed" if path in allowed else "UNEXPECTED"
        print(f"         {mark:10s} {path}")

    if unexpected:
        print(f"VERDICT  REFUSED - {len(unexpected)} deletion(s) this bundle did not "
              f"declare. If a deletion is intended, name it with --allow and say why in "
              f"the report; otherwise the base is stale.")
        return REFUSED
    if deleted:
        print(f"VERDICT  clean - every deletion is named and allowed ({len(deleted)})")
        return 0
    print("VERDICT  clean - no deletions")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bundle", help="a git bundle to check")
    parser.add_argument("--range", dest="span", help="a local range, base..head")
    parser.add_argument("--allow", action="append", default=[],
                        help="a path this bundle is allowed to delete (repeatable)")
    args = parser.parse_args()
    if not args.bundle and not args.span:
        parser.error("give --bundle or --range")

    try:
        if args.bundle:
            head, base = bundle_facts(args.bundle)
            if base is None:
                print(f"VERDICT  REFUSED - {args.bundle} needs no other commit, so it carries "
                      f"history rather than a change on top of main. A bundle for review is a "
                      f"thin bundle with a base that exists on origin.")
                return REFUSED
        else:
            if ".." not in args.span:
                parser.error("--range wants base..head")
            base, head = args.span.split("..", 1)
    except RuntimeError as error:
        print(f"VERDICT  UNUSABLE - {error}", file=sys.stderr)
        return UNUSABLE

    try:
        return report(base, head, args.allow)
    except RuntimeError as error:
        print(f"VERDICT  UNUSABLE - {error}", file=sys.stderr)
        return UNUSABLE


if __name__ == "__main__":
    raise SystemExit(main())
