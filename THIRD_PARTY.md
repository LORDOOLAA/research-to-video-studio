# Third-party software and licences

No third-party code is vendored in this repository. The following are supported
as **external** tools, addressed through adapters, and are not distributed here.

| Project | Licence | Used for | Vendored? |
| --- | --- | --- | --- |
| Manim Community | MIT | mathematical animation | no |
| SeeCode (Aryanutkarsh) | MIT | animated diagrams from a JSON spec | no |
| Anima (Garinmckayl) | MIT | biology and pharmacology figures | no |
| Anatomy (wheresryan22) | MIT | isometric technical figures | no |
| Factory (AirsupHQ) | MIT | discrete-event factory simulation | no |
| Teardown (elvarofficial) | MIT | 3D machine simulators and capture | no |
| FFmpeg | LGPL/GPL depending on build | decoding, encoding, muxing | no (invoked as a program) |
| Chrome/Chromium | BSD-style | headless capture | no (invoked as a program) |
| Node.js | MIT | capture driver | no |

## Deliberately excluded

**Tinycharts** (april-zhu.com). Its free tier is non-commercial: the project's own
pricing table lists commercial use as Pro-only. Nothing here requires it, and no
adapter is shipped for it.

## Assets

The demo episode contains no third-party images, figures, fonts or datasets. Its
numbers are computed by `examples/birthday-problem/build_demo.py`. Typography uses
fonts already installed on the machine; the example channel names DejaVu because it
is widely available, and no font files are redistributed.

## Research papers

This framework processes papers; it does not redistribute them. Reusing a paper's
figures requires checking that paper's own licence, which is a decision the
pipeline records (`paper.licence_checked`) rather than assumes.
