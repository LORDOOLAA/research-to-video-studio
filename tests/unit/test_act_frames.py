"""Rules about the picture, tested on pictures rather than on data."""
from __future__ import annotations

import unittest

from r2v.modules.qa.act_frames import (cells_in_frame, check_act_frames, motion_onset,
                                       trace_contrast)

W, H = 120, 90
RED = (0xC2, 0x45, 0x2D)
INK = (0x1B, 0x1B, 0x19)
GROUND = (0xF4, 0xF1, 0xEA)


def canvas(colour=GROUND):
    return [list(colour) for _ in range(W * H)]


def box(pixels, x0, y0, x1, y1, colour):
    for y in range(y0, y1):
        for x in range(x0, x1):
            pixels[y * W + x] = list(colour)


def raw(pixels):
    return bytes(channel for pixel in pixels for channel in pixel)


class CellCountTests(unittest.TestCase):
    def test_counts_the_bodies_a_viewer_could_point_at(self):
        pixels = canvas()
        for i in range(3):
            box(pixels, 10 + i * 20, 10, 26 + i * 20, 26, RED)
        self.assertEqual(cells_in_frame(raw(pixels), W, H, "#C2452D"), 3)

    def test_a_speck_is_not_a_body(self):
        pixels = canvas()
        box(pixels, 10, 10, 16, 16, RED)
        self.assertEqual(cells_in_frame(raw(pixels), W, H, "#C2452D"), 0)


class TraceContrastTests(unittest.TestCase):
    def test_ink_on_red_measures_above_three_to_one(self):
        pixels = canvas()
        box(pixels, 10, 10, 90, 70, RED)
        box(pixels, 10, 10, 90, 14, INK)
        result = trace_contrast(raw(pixels), W, H, "#C2452D", "#1B1B19")
        self.assertTrue(result["measured"])
        self.assertGreater(result["ratio"], 3.0)

    def test_a_red_mark_on_red_bodies_is_caught_in_pixels(self):
        pixels = canvas()
        box(pixels, 10, 10, 90, 70, RED)
        result = trace_contrast(raw(pixels), W, H, "#C2452D", "#C2452D")
        self.assertLess(result["ratio"], 1.2)


class MotionOnsetTests(unittest.TestCase):
    def _frames(self, onset_frame: int, count: int = 8):
        frames = []
        for index in range(count):
            pixels = canvas()
            # the region grows upward: its top y gets smaller once it starts moving
            height = 40 if index < onset_frame else 40 + (index - onset_frame + 1) * 8
            box(pixels, 20, 60 - height, 100, 60, RED)
            frames.append(raw(pixels))
        return frames

    def test_finds_the_frame_where_the_thing_starts_moving(self):
        # The onset is the first frame whose top has moved by more than the threshold,
        # so an 8 px step against an 8 px threshold reports the second such frame.
        self.assertEqual(motion_onset(self._frames(4), W, H, "#C2452D"), 5)
        self.assertEqual(motion_onset(self._frames(4), W, H, "#C2452D", threshold=4), 4)

    def test_still_frames_have_no_onset(self):
        self.assertIsNone(motion_onset(self._frames(99), W, H, "#C2452D"))


class CheckActFramesTests(unittest.TestCase):
    def _act(self, bodies: int, stroke: str) -> dict:
        return {"duration_s": 1.0,
                "objects": [{"id": f"c{i}", "type": "rect", "fill": "#C2452D", "born": 0.0}
                            for i in range(bodies)]
                           + [{"id": "trace", "type": "line", "stroke": stroke, "born": 0.0}]}

    def test_a_visible_mark_with_every_body_on_screen_passes(self):
        pixels = canvas()
        for i in range(4):
            box(pixels, 6 + i * 26, 40, 28 + i * 26, 70, RED)
        box(pixels, 6, 40, 100, 44, INK)
        frames = [raw(pixels)]
        self.assertEqual(check_act_frames(self._act(4, "#1B1B19"), frames, W, H, 30.0), [])

    def test_a_missing_body_is_a_failure(self):
        pixels = canvas()
        for i in range(3):
            box(pixels, 6 + i * 26, 40, 28 + i * 26, 70, RED)
        box(pixels, 6, 40, 100, 44, INK)
        problems = check_act_frames(self._act(4, "#1B1B19"), [raw(pixels)], W, H, 30.0)
        self.assertTrue(any("declares 4" in problem for problem in problems))

    def test_a_late_cue_is_named_with_its_seconds(self):
        frames = []
        for index in range(10):
            pixels = canvas()
            height = 40 if index < 6 else 40 + (index - 5) * 6
            box(pixels, 20, 60 - height, 100, 60, RED)
            box(pixels, 20, 60 - height, 100, 58 - height, INK)
            frames.append(raw(pixels))
        act = {"duration_s": 0.33, "objects": [{"id": "c", "type": "rect", "fill": "#C2452D", "born": 0.0},
                                               {"id": "t", "type": "line", "stroke": "#1B1B19", "born": 0.0}]}
        # Ten frames per second, so a frame is 0.1 s and the lag is unambiguous.
        problems = check_act_frames(act, frames, W, H, 10.0, cue_times={"move": 0.10})
        self.assertTrue(any("late" in problem and "0.10" in problem for problem in problems))


if __name__ == "__main__":
    unittest.main()
