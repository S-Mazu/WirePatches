"""Locating a sensor in the room map: nudged, turned far, lost. Synthetic rooms, no hardware."""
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
from test_align import PILLAR, ROOM, revs_of, scan  # noqa: E402
from test_drift import PERSON, moved  # noqa: E402
from test_roommap import A_POSE, B_POSE, station  # noqa: E402


def live(pose, seed=5):
    return drift.live_points(revs_of(scan([ROOM, PILLAR, PERSON], *pose, np.random.default_rng(seed)), n=2))


class Locate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b = station('A', A_POSE), station('B', B_POSE, seed=2)
        cls.m = roommap.RoomMap.build([cls.a, cls.b])

    def check(self, rot, x, y):
        new = moved(B_POSE, rot, x, y)
        est = localize.estimate(self.m, live(new), self.b)
        px, py, pr = drift.moved_pose(self.b, *est[:3])
        self.assertLess(math.hypot(px - new[0], py - new[1]), 20.0, (rot, x, y, est))
        self.assertLess(abs((pr - new[2] + 180) % 360 - 180), 0.4, (rot, x, y, est))
        return est

    def test_standing_still(self):
        est = self.check(0.0, 0.0, 0.0)
        self.assertFalse(drift.is_move(est))

    def test_nudged(self):
        self.assertTrue(drift.is_move(self.check(3.0, 40.0, -20.0)))

    def test_turned_far_and_pushed(self):
        for rot, x, y in ((90.0, 0.0, 0.0), (-90.0, 150.0, 100.0), (180.0, -150.0, 100.0)):
            self.assertTrue(drift.is_move(self.check(rot, x, y)))

    def test_mirrored_position(self):
        st = Station('B', 'B', x=B_POSE[0], y=B_POSE[1], rot=B_POSE[2], flip=True)
        rot, x, y = localize.relative(st, drift.moved_pose(st, 30.0, 70.0, -40.0))
        self.assertAlmostEqual(rot, 30.0, places=6)
        self.assertAlmostEqual(x, 70.0, places=6)
        self.assertAlmostEqual(y, -40.0, places=6)

    def test_a_fallen_sensor_fits_nowhere(self):
        rng = np.random.default_rng(1)
        a = rng.uniform(0, 2 * np.pi, 600)                      # lying on its nose: floor and junk close by
        d = rng.uniform(150, 600, 600)
        pts = np.stack([d * np.sin(a), d * np.cos(a)], 1) * 3.0
        est = localize.estimate(self.m, pts, self.b)
        self.assertLess(max(est[3], est[4]), drift.LOST_FIT)


class Lost(unittest.TestCase):
    def test_a_covered_sensor_is_blind(self):
        hand = revs_of(np.array([[0.0, 60.0], [30.0, 50.0]]), n=3)        # everything within a hand's width
        self.assertTrue(drift.covered(hand, drift.live_points(hand)))
        w = drift.Watch()
        for t in (0.0, 1.0, 2.0):
            w.update('B', drift.BLIND, t)
        self.assertIn('B', w.lost)

    def test_three_checks_then_lost_and_back(self):
        w = drift.Watch()
        bad, good = (0.0, 0.0, 0.0, 0.1, 0.05), (0.0, 0.0, 0.0, 0.9, 0.9)
        for t in (0.0, 1.0):
            w.update('B', bad, t)
        self.assertNotIn('B', w.lost)
        w.update('B', bad, 2.0)
        self.assertIn('B', w.lost)
        w.update('B', good, 3.0)
        self.assertNotIn('B', w.lost)


class EngineLocates(unittest.TestCase):
    def test_turned_ninety_degrees_followed_and_lost_left_out(self):
        from unittest import mock
        import connections
        import engine
        from test_setup import PORTS, LiveReader, engine_with
        with mock.patch.object(engine, 'LidarReader', LiveReader), \
                mock.patch.object(connections, '_comports', return_value=PORTS):
            eng, _ = engine_with([Station('A', 'A', port='usb@1-1.2'),
                                  Station('B', 'B', x=B_POSE[0], y=B_POSE[1], rot=B_POSE[2], port='usb@1-1.1')])
            for st, pose, seed in zip(eng.room.stations, (A_POSE, B_POSE), (1, 2)):
                st.bg.learn(revs_of(scan([ROOM, PILLAR], *pose, np.random.default_rng(seed)), n=5))
            eng.update_map()
            eng.set('auto_correct', True)
            new = moved(B_POSE, 90.0, 100.0, 0.0)
            LiveReader.revs = {'usb@1-1.2': revs_of(scan([ROOM, PILLAR], *A_POSE, np.random.default_rng(3)), n=3),
                               'usb@1-1.1': revs_of(scan([ROOM, PILLAR, PERSON], *new, np.random.default_rng(4)), n=3)}
            for t in (10.0, 11.0, 12.0):
                eng._drift_once(t)
            b = eng.room.station('B')
            self.assertLess(math.hypot(b.x - new[0], b.y - new[1]), 30.0)
            self.assertLess(abs((b.rot - new[2] + 180) % 360 - 180), 0.5)
            self.assertEqual(eng.auto_corrections, {'B': 1})
            rng = np.random.default_rng(1)                       # now it falls over
            a = rng.uniform(0, 360, 600)
            junk = [r for r in revs_of(np.zeros((1, 2)), n=1)]
            junk[0].angle = np.sort(a).astype(np.float32)
            junk[0].dist = rng.uniform(450, 1800, 600).astype(np.float32)
            LiveReader.revs['usb@1-1.1'] = junk * 3
            for t in (13.0, 14.0, 15.0):
                eng._drift_once(t)
            self.assertIn('B', eng.drift.lost)
            self.assertEqual(eng.lost_count, {'B': 1})
            self.assertEqual(eng.message[1], 'error')


if __name__ == '__main__':
    unittest.main()
