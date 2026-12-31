"""The capability page has to stay true, or it is worse than no page.

It is the thing a scene writer reads when a build refuses, so a check it names has to
exist under that name and a kind it lists has to be a kind. This is a cheap guard against
the page drifting away from the code, which is how a writer ends up hunting a spelling
that was renamed a week ago.
"""
from __future__ import annotations

import pathlib
import re
import unittest

from r2v.adapters.act import KINDS

PAGE = pathlib.Path(__file__).resolve().parents[2] / "docs" / "CAPABILITIES.md"


class ThePageIsTrueTests(unittest.TestCase):
    def setUp(self):
        self.text = PAGE.read_text()

    def test_every_check_it_names_exists(self):
        named = set(re.findall(r"`(check_[a-z_]+)", self.text))
        self.assertGreater(len(named), 10, "the page names almost no checks")
        source = ""
        for path in ("src/r2v/spec/build.py", "src/r2v/adapters/act.py"):
            source += (PAGE.parents[1] / path).read_text()
        for name in sorted(named):
            self.assertIn(f"def {name}(", source, f"{name} is named in the page and not defined")

    def test_every_kind_it_lists_is_a_kind(self):
        for kind in KINDS:
            self.assertIn(f'"{kind}"', self.text, f"the page does not list the {kind} kind")

    def test_it_names_the_capabilities_the_film_needs(self):
        for spelling in ('"resolves"', '"crossing"', '"ramp"', '"as_pair"', '"anchor"',
                         '"sample"', '"format"', '"head"', '"derived"'):
            self.assertIn(spelling, self.text, f"the page does not mention {spelling}")


if __name__ == "__main__":
    unittest.main()
