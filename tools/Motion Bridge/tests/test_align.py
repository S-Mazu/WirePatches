"""Automatic alignment of a position from synthetic empty-room scans. No hardware."""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import align  # noqa: E402
from lidar import Revolution  # noqa: E402
from room import Station  # noqa: E402
from test_connections import engine_with  # noqa: E402

# An irregular room (mm) with a free-standing pillar; walls as segments.
ROOM = [(-3000, -1500), (2500, -2000), (3500, 1000), (1500, 3500), (-1000, 2800), (-3200, 1200)]
PILLAR = [(500, 500), (800, 500), (800, 800), (500, 800)]
RECT = [(-3000, -2000), (3000, -2000), (3000, 2000), (-3000, 2000)]


def _segments(polys):
    segs = []
    for poly in polys:
        for i in range(len(poly)):
            segs.append((np.array(poly[i], float), np.array(poly[(i + 1) % len(poly)], float)))
    return segs


def scan(polys, sx, sy, rot, rng, step=0.5, noise=3.0, fan=None):
    """Points a sensor at (sx, sy), turned by rot degrees, sees: nearest wall per ray, in its own frame."""
    segs = _segments(polys)
    out = []
    for a in np.arange(0.0, 360.0, step):
        if fan is not None and not (fan[0] <= a <= fan[1]):
            continue
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        best = None
        for p, q in segs:
            e = q - p
            den = d[0] * (-e[1]) - d[1] * (-e[0])
            if abs(den) < 1e-9:
                continue
            w = p - (sx, sy)
            t = (w[0] * (-e[1]) - w[1] * (-e[0])) / den
            u = (d[0] * w[1] - d[1] * w[0]) / den
            if t > 1 and 0 <= u <= 1 and (best is None or t < best):
                best = t
        if best is not None:
            m = np.array([sx, sy]) + d * (best + rng.normal(0, noise))
            out.append(m)
    pts = np.array(out) - (sx, sy)                  # map -> sensor frame
    return align._rot(pts, -rot)


class Align(unittest.TestCase):
    def test_finds_the_pose_without_a_guess(self):
        rng = np.random.default_rng(1)
        fixed = scan([ROOM, PILLAR], 0, 0, 0, rng)
        for x, y, rot in ((1200, 900, -115.8), (-1500, 300, 37.0), (300, -800, 178.0)):
            moving = scan([ROOM, PILLAR], x, y, rot, rng, step=0.17)     # other model, other spacing
            r = align.align(moving, fixed)
            self.assertTrue(r.ok)
            self.assertFalse(r.ambiguous)
            self.assertLess(abs((r.rot - rot + 180) % 360 - 180), 0.3)
            self.assertLess(math.hypot(r.x - x, r.y - y), 20.0)

    def test_partial_overlap(self):
        rng = np.random.default_rng(2)
        fixed = scan([ROOM, PILLAR], 0, 0, 0, rng, fan=(0, 200))
        moving = scan([ROOM, PILLAR], 1000, 1000, 60.0, rng, fan=(90, 300))
        r = align.align(moving, fixed)
        self.assertTrue(r.ok)
        self.assertLess(abs((r.rot - 60.0 + 180) % 360 - 180), 0.5)
        self.assertLess(math.hypot(r.x - 1000, r.y - 1000), 30.0)

    def test_a_symmetric_room_is_reported(self):
        rng = np.random.default_rng(3)
        fixed = scan([RECT], -500, 0, 0, rng)
        moving = scan([RECT], 500, 300, 20.0, rng)
        r = align.align(moving, fixed)
        self.assertTrue(r.ambiguous)

    def test_too_little_in_common(self):
        rng = np.random.default_rng(4)
        fixed = scan([ROOM], 0, 0, 0, rng)
        moving = rng.uniform(-3000, 3000, (800, 2))
        r = align.align(moving, fixed)
        self.assertFalse(r.ok)
        self.assertIsNone(align.align(moving[:5], fixed))
        self.assertIsNone(align.align(np.full((50, 2), np.nan), fixed))


def revs_of(pts, n=5):
    """Sensor-frame points as revolutions (angle 0 = front = +y, clockwise)."""
    ang = np.degrees(np.arctan2(pts[:, 0], pts[:, 1])) % 360.0
    dist = np.hypot(pts[:, 0], pts[:, 1])
    o = np.argsort(ang)
    return [Revolution(0.0, ang[o].astype(np.float32), dist[o].astype(np.float32),
                       np.full(len(o), 100, np.uint8), 10.0) for _ in range(n)]


class EngineAligns(unittest.TestCase):
    def test_button_places_the_position_and_undo_puts_it_back(self):
        from unittest import mock
        import connections
        import engine
        from test_connections import BEFORE, FakeReader
        with mock.patch.object(engine, 'LidarReader', FakeReader), \
                mock.patch.object(connections, '_comports', return_value=BEFORE):
            eng, _ = engine_with([Station('A', 'A'), Station('B', 'B', x=200.0)])
            rng = np.random.default_rng(5)
            for st, (x, y, rot) in zip(eng.room.stations, ((0, 0, 0), (1200, 900, -115.8))):
                st.bg.learn(revs_of(scan([ROOM, PILLAR], x, y, rot, rng)))
            b = eng.room.station('B')
            self.assertTrue(eng.align_position('B', wait=True))
            self.assertLess(math.hypot(b.x - 1200, b.y - 900), 30.0)
            self.assertLess(abs(b.rot + 115.8), 0.5)
            self.assertEqual(eng.message[1], 'ok')
            self.assertTrue(eng.undo())
            self.assertEqual((b.x, b.y, b.rot), (200.0, 0.0, 0.0))

    def test_nothing_to_align_to(self):
        from unittest import mock
        import engine
        from test_connections import FakeReader
        with mock.patch.object(engine, 'LidarReader', FakeReader):
            eng, _ = engine_with([Station('A', 'A'), Station('B', 'B', x=200.0)])
            self.assertFalse(eng.align_position('B'))
            self.assertEqual(eng.message[1], 'error')


if __name__ == '__main__':
    unittest.main()
