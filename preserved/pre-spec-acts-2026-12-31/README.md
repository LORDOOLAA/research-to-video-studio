# Pre-spec acts, preserved as they were

Two accepted acts from the studio's prototype era, committed whole because the renders
exist nowhere else. They are not r2v projects: there is no project directory, no `.r2v`
state and no `media/` tree, and each page is self-contained, with geometry, camera,
palette and timing inside the one HTML file and no external image, font or data. That
is why there was nothing for `scripts/collect_act.py` to hash beyond the page and the
command that rendered it.

This is a one-off. It preserves work that would otherwise be one disk failure from
gone. From the next act onward, an act is committed as its spec and a manifest with
hashed inputs and outputs, and the render is derived and regenerated from them;
renders are not committed. `.gitignore` still refuses `*.mp4`, `*.mov` and `*.wav`, and
these files are here because they were force-added deliberately, not because the rule
changed.

| file | bytes | sha256 | media |
|---|---|---|---|
| `audio/A12.wav` | 424,890 | `15bbdf779d6cd67954c45d1ecf877159c80d8c1db98b1e2cb399a6c15ae14c43` | pcm audio, 8.851 s |
| `chance-a12/BRIEF.md` | 6,786 | `3f0cab8f9dddd93589cc5c41085b88ff6b4a92a54b71322b51568804117ee100` |  |
| `chance-a12/alignment.json` | 2,780 | `09726dd692286256d38a829b5f0545a37f7d617ce991ca2d2134b68486a6509d` |  |
| `chance-a12/page.html` | 4,452 | `2ded8c3837666c7a17316b01fc8ddcb59316b0a38b4e52e109497c36f5c4eb00` |  |
| `chance-a12/spec.json` | 2,577 | `9fc67ad5b4d466a262c6d479a0c63e38196fea25332b7d362cffed99cda91e96` |  |
| `chance-a12/take_a12_v4.mp4` | 1,478,111 | `87361260ac4e52717261ff8745f40d011928361aac77d2c58d8165a90977d26f` | h264 1920x1080 30/1 fps, 8.867 s |
| `take20/page.html` | 4,367 | `d4718d94d5cc90d6b2b83b30c295de21eecc021a2325819e35f342851048a990` |  |
| `take20/spec.json` | 4,083 | `c5d75196fb2c8fbf1123f2cc2df6f0ef1505e8c81843dec97b0ceb737b80d4cd` |  |
| `take20/take20_v4.mp4` | 6,202,259 | `f7bd0bb1aa3072864d3fde75b1d4f304a246855afe15f1dc9987131b4c0a87ce` | h264 1920x1080 30/1 fps, 20.000 s |
| `tools/capture_frames.mjs` | 10,541 | `32f2b910bb801400f692a81ac6c431f05b86285b0557eb08ff1bc5fb30d5e0b5` |  |

The audio is the narration the A12 cut is measured against. `tools/capture_frames.mjs`
is the capture tool as it stood when these were rendered, kept here because it was
living outside every project and would have gone with the sandbox.

`--verify` from `scripts/collect_act.py` does not apply to this directory: these acts
predate the manifest format. The hashes above are the record.
