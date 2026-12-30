# Stage: research

Read the paper properly: method, results, limitations, and what you tried yourself.

## What to do

Write `analysis.json`. Separate what the paper claims from what you reproduced; record every reproduction with an id and a status so claims can point at it.

## Output

Write one JSON object that satisfies `schemas/analysis.schema.json`.
Submit it with:

    r2v stage submit research <file.json>

The artifact is validated on submission; a schema violation is refused with the
exact path and rule that failed.

## Channel

- channel: example
- target runtime: 1.5 minutes
- ground #F4F1EA, ink #1B1B19, accent #C2452D
- scene limits: 4.0s to 45.0s

## Inputs

_No upstream artifacts; this stage starts from the request._