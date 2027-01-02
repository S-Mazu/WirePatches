"""The ring buffer per sensor: which revolutions are dropped, when a sensor is lost and when it sees again.
Synthetic rooms, no hardware."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import revwatch  # noqa: E402
from lidar import Revolution  # noqa: E402
from test_align import PILLAR, ROOM, scan  # noqa: E402

MODEL, NEAR = 'STL-27L', 60.0
PEOPLE = [[(1500, 1000), (1800, 1000), (1800, 1300), (1500, 1300)],
          [(-1500, -500), (-1200, -500), (-1200, -200), (-1500, -200)]]


def rev(t, pose=(0.0, 0.0, 0.0), extra=(), seed=0, step=0.25):
    pts = scan([ROOM, PILLAR, *extra], *pose, np.random.default_rng(seed), step=step, noise=5.0)
    ang = np.degrees(np.arctan2(pts[:, 0], pts[:, 1])) % 360.0
    o = np.argsort(ang)
    dist = np.hypot(pts[:, 0], pts[:, 1])
    return Revolution(t, ang[o].astype(np.float32), dist[o].astype(np.float32), np.full(len(o), 100, np.uint8), 10.0)


def covered(t, mm=40.0):
    """A hand or a box right on the sensor: every point inside the near field."""
    ang = np.arange(0.0, 360.0, 0.25, dtype=np.float32)
    return Revolution(t, ang, np.full(len(ang), mm, np.float32), np.full(len(ang), 100, np.uint8), 10.0)


def feed(w, revs):
    return [w.add(r, NEAR, MODEL) for r in revs]


class Buffer(unittest.TestCase):
    def test_people_moving_through_the_room_are_kept(self):
        w = revwatch.RevWatch()
        feed(w, [rev(i * 0.1, seed=i) for i in range(30)])
        ok = feed(w, [rev(3.0 + i * 0.1, extra=PEOPLE, seed=100 + i) for i in range(20)])
        self.assertTrue(all(ok))
        self.assertFalse(w.lost)

    def test_a_small_turn_is_kept(self):
        w = revwatch.RevWatch()
        feed(w, [rev(i * 0.1, seed=i) for i in range(30)])
        self.assertTrue(all(feed(w, [rev(3.0 + i * 0.1, pose=(0.0, 0.0, 0.5), seed=50 + i) for i in range(10)])))

    def test_a_covered_sensor_is_dropped_then_lost_and_back_when_uncovered(self):
        w = revwatch.RevWatch()
        feed(w, [rev(i * 0.1, seed=i) for i in range(30)])
        ok = feed(w, [covered(3.0 + i * 0.1) for i in range(29)])
        self.assertFalse(any(ok))
        self.assertTrue(w.dropping)
        self.assertFalse(w.lost)                                    # not yet 3 s
        feed(w, [covered(5.9 + i * 0.1) for i in range(3)])
        self.assertTrue(w.lost)
        self.assertTrue(w.add(rev(6.5, seed=7), NEAR, MODEL))       # the hand is taken away: the same room again
        self.assertFalse(w.lost)

    def test_someone_right_in_front_stays_in_the_field(self):
        body = [(-250, 200), (250, 200), (250, 400), (-250, 400)]   # 50 cm wide, 20 cm in front: 103 degrees
        w = revwatch.RevWatch()
        for i in range(30):
            w.add(rev(i * 0.1, seed=i), NEAR, MODEL)
        self.assertTrue(w.add(rev(3.0, extra=[body], seed=3), NEAR, MODEL))

    def test_a_covered_turn_is_broken_down_as_near(self):
        w = revwatch.RevWatch()
        feed(w, [rev(i * 0.1, seed=i) for i in range(30)])
        w.add(covered(3.0), NEAR, MODEL)
        self.assertGreaterEqual(w.last_breakdown['near'], 95)

    def test_carried_to_another_place_it_becomes_a_candidate_and_is_adopted(self):
        w = revwatch.RevWatch()
        feed(w, [rev(i * 0.1, seed=i) for i in range(30)])
        there = (-1500.0, 1200.0, 90.0)
        feed(w, [rev(3.0 + i * 0.1, pose=there, seed=200 + i) for i in range(10)])
        self.assertIsNone(w.candidate())                            # not steady for 3 s yet
        feed(w, [rev(4.0 + i * 0.1, pose=there, seed=300 + i) for i in range(25)])
        self.assertTrue(w.lost)
        self.assertIsNotNone(w.candidate())
        w.adopt()
        self.assertFalse(w.lost)
        self.assertTrue(w.add(rev(7.6, pose=there, seed=9), NEAR, MODEL))

    def test_the_spread_is_at_least_the_datasheet_std(self):
        st = revwatch.Stats([rev(0.0, seed=1)] * 5, NEAR, MODEL)  # five identical turns: no measured spread
        ok = np.isfinite(st.mean)
        self.assertTrue(np.all(st.sigma[ok] >= 5.0))


if __name__ == '__main__':
    unittest.main()
