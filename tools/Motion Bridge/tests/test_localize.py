"""Locating a sensor in the room map: followed from revolution to revolution, found anywhere after being
carried, and a fallen sensor that fits nowhere. Synthetic rooms, no hardware."""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import drift  # noqa: E402
import localize  # noqa: E402
import roommap  # noqa: E402
from room import Station  # noqa: E402
from test_drift import PERSON, moved  # noqa: E402
from test_revwatch import rev  # noqa: E402
from test_roommap import A_POSE, B_POSE, station  # noqa: E402

MODEL = 'STL-27L'


def pts_at(pose, seed=5, extra=(PERSON,)):
    return localize.thin(localize.points(rev(0.0, pose=pose, extra=extra, seed=seed, step=0.167), 60.0))


def err(pose, truth):
    return math.hypot(pose[0] - truth[0], pose[1] - truth[1]), abs((pose[2] - truth[2] + 180) % 360 - 180)


class Locate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b = station('A', A_POSE), station('B', B_POSE, seed=2)
        cls.m = roommap.RoomMap.build([cls.a, cls.b])
        p = pts_at(B_POSE)
        cls.normal = localize.score(cls.m, p, localize.sigma(p, MODEL), B_POSE, False)

    def track(self, truth, start, seed=5):
        p = pts_at(truth, seed)
        return localize.track(self.m, p, localize.sigma(p, MODEL), start, False, MODEL)

    def test_standing_still_to_a_few_millimetres(self):
        pose, s = self.track(B_POSE, B_POSE)
        mm, deg = err(pose, B_POSE)
        self.assertLess(mm, 5.0)
        self.assertLess(deg, 0.15)

    def test_a_nudge_is_followed_within_one_revolution(self):
        new = moved(B_POSE, 0.6, 15.0, -10.0)
        mm, deg = err(self.track(new, B_POSE)[0], new)
        self.assertLess(mm, 5.0)
        self.assertLess(deg, 0.15)

    def test_a_larger_push_is_followed_over_a_few_revolutions(self):
        new = moved(B_POSE, 3.0, 60.0, -40.0)
        pose = B_POSE
        for k in range(5):
            pose, _ = self.track(new, pose, seed=10 + k)
        mm, deg = err(pose, new)
        self.assertLess(mm, 5.0)
        self.assertLess(deg, 0.15)

    def test_carried_somewhere_else_it_is_found_in_the_whole_map(self):
        for new in ((-1500.0, 1200.0, 90.0), (800.0, -800.0, 200.0)):
            res = localize.search(self.m, localize.points(rev(0.0, pose=new, extra=[PERSON], seed=8, step=0.167), 60.0),
                                  False, MODEL)
            mm, deg = err(res[0], new)
            self.assertLess(mm, 10.0, new)
            self.assertLess(deg, 0.3, new)
            self.assertGreater(res[1], drift.FIT_SHARE * self.normal)
            self.assertLessEqual(res[2], localize.RATIO * res[1], new)    # no other place nearly as good

    def test_a_fallen_sensor_fits_nowhere(self):
        rng = np.random.default_rng(1)
        a = rng.uniform(0, 2 * np.pi, 600)                      # lying on its side: floor and junk close by
        d = rng.uniform(150, 1800, 600)
        pts = np.stack([d * np.sin(a), d * np.cos(a)], 1)
        res = localize.search(self.m, pts, False, MODEL)
        self.assertLess(res[1], drift.FIT_SHARE * self.normal)

    def test_mirrored_position(self):
        st = Station('B', 'B', x=B_POSE[0], y=B_POSE[1], rot=B_POSE[2], flip=True)
        rot, x, y = localize.relative(st, drift.moved_pose(st, 30.0, 70.0, -40.0))
        self.assertAlmostEqual(rot, 30.0, places=6)
        self.assertAlmostEqual(x, 70.0, places=6)
        self.assertAlmostEqual(y, -40.0, places=6)

    def test_the_distance_is_interpolated_between_cells(self):
        y = 500.0
        xs = np.linspace(-500.0, -400.0, 41)
        d = self.m.distance(xs, np.full(len(xs), y))
        self.assertLess(np.max(np.abs(np.diff(d))), self.m.cell / 2.0)   # no steps of a whole cell


if __name__ == '__main__':
    unittest.main()
