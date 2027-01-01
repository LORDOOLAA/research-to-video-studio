#!/usr/bin/env bash
# Run the demo end to end. Usage: ./run.sh <project-directory>
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
PROJECT="${1:-$HERE/../birthday-run}"

cd "$HERE"
python3 build_demo.py

export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
r2v init "$PROJECT" --title "23 people, even odds"
P=(--project "$PROJECT")

r2v "${P[@]}" curriculum import "$HERE/curriculum.json"
r2v "${P[@]}" stage submit research   "$HERE/analysis.json"
r2v "${P[@]}" stage submit verify     "$HERE/claims.json"
# A real episode: `r2v approve claims --by <name>`, typed by a person who read them.
python3 "$HERE/approve_demo.py" "$PROJECT" claims
r2v "${P[@]}" stage submit story      "$HERE/script.json"
r2v "${P[@]}" stage submit storyboard "$HERE/storyboard.json"
python3 "$HERE/approve_demo.py" "$PROJECT" script
r2v "${P[@]}" place --concepts probability,counting_pairs,independence,birthday_problem \
    --paper-id demo:birthday-problem
r2v "${P[@]}" scenes build
r2v "${P[@]}" narrate
r2v "${P[@]}" render
r2v "${P[@]}" assemble
r2v "${P[@]}" qa
python3 "$HERE/approve_demo.py" "$PROJECT" final
r2v "${P[@]}" publish-prep

echo "master: $PROJECT/media/master/master.mp4"
