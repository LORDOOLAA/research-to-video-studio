# A worked packet

`research-prompt.md` is the packet the pipeline generated for this demo's
`research` stage, copied here unchanged. It is what an agent receives: the stage's
instructions, the channel's constraints, the upstream artifacts as JSON, and the
schema its answer must satisfy.

What came back is `../analysis.json`, and it is submitted with:

```bash
r2v --project <dir> stage submit research ../analysis.json
```

That submission is not a formality. `pipeline.submit` runs the schema and then the
cross-artifact checks, and refuses the packet without storing it if:

- an analysis has no sections, or no limitations (`research`);
- a claim marked `reproduced` names a reproduction that does not exist or has not
  reached status `reproduced` (`verify`);
- a script asserts a claim id that is not in the ledger (`story`);
- a storyboard covers a script scene that does not exist, or the reverse (`storyboard`).

So the packet is a contract with teeth, not a suggestion. The framework does not
read the paper or write the script; it makes sure that whatever does cannot quietly
skip the parts that make an episode honest.
