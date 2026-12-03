"""Moved sensors: noticing a turned or shifted sensor and following it. Synthetic rooms, no hardware."""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import drift  # noqa: E402
from room import Station  # noqa: E402
from scene import Background  # noqa: E402
from test_align import PILLAR, ROOM, revs_of, scan  # noqa: E402

PERSON = [(1500, 1000), (1800, 1000), (1800, 1300), (1500, 1300)]     # someone standing in the room


def background(pose, seed=1):
    bg = Background('unused.npy')
    bg.learn(revs_of(scan([ROOM, PILLAR], *pose, np.random.default_rng(seed)), n=10))
    return bg


def live(pose, extra=(), seed=2):
    return drift.live_points(revs_of(scan([ROOM, PILLAR, *extra], *pose, np.random.default_rng(seed)), n=3))


def moved(pose, rot, x, y):
    """A sensor at pose turned by rot in its own frame and shifted by (x, y) in its own frame."""
    a = math.radians(pose[2])
    return (pose[0] + math.cos(a) * x - math.sin(a) * y, pose[1] + math.sin(a) * x + math.cos(a) * y,
            pose[2] + rot)


class Estimate(unittest.TestCase):
    def test_standing_still_is_no_move_also_with_people(self):
        pose = (0.0, 0.0, 0.0)
        est = drift.estimate(live(pose, [PERSON]), background(pose))
        self.assertFalse(drift.is_move(est))

    def test_a_turn_and_a_shift_are_measured(self):
        old = (200.0, -300.0, 30.0)
        for rot, x, y in ((4.0, 0.0, 0.0), (0.0, 80.0, -50.0), (-12.0, 60.0, 40.0), (20.0, 0.0, 0.0)):
            est = drift.estimate(live(moved(old, rot, x, y), [PERSON]), background(old))
            self.assertTrue(drift.is_move(est), (rot, x, y, est))
            self.assertLess(abs(est[0] - rot), 0.3, (rot, est))
            self.assertLess(math.hypot(est[1] - x, est[2] - y), 20.0, (x, y, est))

    def test_describe(self):
        self.assertEqual(drift.describe(3.2, 30.0, 30.0), 'turned 3.2 degrees to the left, shifted 4 cm')
        self.assertEqual(drift.describe(-2.0, 0.0, 0.0), 'turned 2.0 degrees to the right')


class Correct(unittest.TestCase):
    def test_the_position_follows_the_sensor(self):
        for flip in (False, True):
            st = Station('B', 'B', x=1200.0, y=900.0, rot=-115.8, flip=flip)
            x, y, r = drift.moved_pose(st, 5.0, 70.0, -40.0)
            # a wall point seen now at p must map to where it was: old(R(5) p + t) == new(p)
            p = (np.array([1000.0, -300.0]), np.array([2500.0, 800.0]))
            old_map = st.to_map(*(np.array(drift.align._rot(np.stack(p, 1), 5.0) + [70.0, -40.0]).T))
            new = Station('B', 'B', x=x, y=y, rot=r, flip=flip)
            new_map = new.to_map(*p)
            np.testing.assert_allclose(np.stack(old_map), np.stack(new_map), atol=1e-6)

    def test_the_measurement_follows_the_sensor(self):
        old = (0.0, 0.0, 0.0)
        rot, x, y = 6.3, 80.0, -50.0
        bg = background(old)
        dist, _ = drift.moved_background(bg, rot, x, y)
        truth = background(moved(old, rot, x, y)).dist
        both = np.isfinite(dist) & np.isfinite(truth)
        self.assertGreater(both.mean(), 0.9)
        self.assertLess(np.median(np.abs(dist[both] - truth[both])), 15.0)


class Confirm(unittest.TestCase):
    def test_two_agreeing_checks_confirm_and_standing_again_clears(self):
        w = drift.Watch()
        est = (3.0, 10.0, 0.0, 0.8, 0.3)
        self.assertFalse(w.update('B', est, 0.0))
        self.assertTrue(w.update('B', (3.2, 15.0, 0.0, 0.8, 0.3), 4.0))
        self.assertIn('B', w.moved)
        self.assertFalse(w.update('B', est, 8.0))                     # reported once
        self.assertFalse(w.update('B', (0.1, 2.0, 0.0, 0.9, 0.9), 12.0))
        self.assertNotIn('B', w.moved)                                 # put back by hand

    def test_auto_correct_needs_a_third_check_and_a_good_fit(self):
        w = drift.Watch()
        good, weak = (3.0, 10.0, 0.0, 0.8, 0.3), (3.0, 10.0, 0.0, 0.5, 0.3)
        w.update('B', good, 0.0)
        w.update('B', good, 4.0)
        self.assertIn('B', w.moved)
        self.assertFalse(w.sure('B'))                                  # reported, not yet sure
        w.update('B', good, 8.0)
        self.assertTrue(w.sure('B'))
        w.forget('B')
        for t in (0.0, 4.0, 8.0, 12.0):
            w.update('B', weak, t)
        self.assertFalse(w.sure('B'))                                  # half the walls: furniture, not the sensor

    def test_checks_that_disagree_do_not_confirm(self):
        w = drift.Watch()
        self.assertFalse(w.update('B', (3.0, 0.0, 0.0, 0.8, 0.3), 0.0))
        self.assertFalse(w.update('B', (8.0, 0.0, 0.0, 0.8, 0.3), 4.0))
        self.assertNotIn('B', w.moved)
        self.assertFalse(w.due('B', 4.5))
        self.assertTrue(w.due('B', 5.0))



class EngineFollows(unittest.TestCase):
    def test_a_bumped_sensor_is_reported_and_corrected(self):
        from unittest import mock
        import connections
        import engine
        from test_setup import PORTS, LiveReader, engine_with
        with mock.patch.object(engine, 'LidarReader', LiveReader),                 mock.patch.object(connections, '_comports', return_value=PORTS):
            old = (1200.0, 900.0, -115.8)
            eng, _ = engine_with([Station('B', 'B', x=old[0], y=old[1], rot=old[2], port='usb@1-1.1')])
            st = eng.room.station('B')
            st.bg.learn(revs_of(scan([ROOM, PILLAR], *old, np.random.default_rng(1)), n=10))
            new = moved(old, -3.5, 50.0, 30.0)                      # someone bumped into it
            LiveReader.revs = {'usb@1-1.1': revs_of(scan([ROOM, PILLAR, PERSON], *new, np.random.default_rng(2)),
                                                    n=5)}
            eng._drift_once(100.0)
            self.assertEqual(eng.drift.moved, {})                   # one check is not enough
            eng._drift_once(105.0)
            self.assertIn('B', eng.drift.moved)
            self.assertEqual(eng.message[1], 'warn')
            self.assertIn('turned 3.5 degrees to the right', eng.message[0])
            self.assertTrue(eng.correct_sensor('B'))
            self.assertLess(math.hypot(st.x - new[0], st.y - new[1]), 25.0)
            self.assertLess(abs(st.rot - new[2]), 0.4)
            eng._drift_once(110.0)
            eng._drift_once(115.0)
            self.assertEqual(eng.drift.moved, {})                   # stands as measured now
            self.assertEqual(eng.moves, {'B': 1})

    def test_auto_correct_follows_without_a_click(self):
        from unittest import mock
        import connections
        import engine
        from test_setup import PORTS, LiveReader, engine_with
        with mock.patch.object(engine, 'LidarReader', LiveReader),                 mock.patch.object(connections, '_comports', return_value=PORTS):
            old = (1200.0, 900.0, -115.8)
            eng, _ = engine_with([Station('B', 'B', x=old[0], y=old[1], rot=old[2], port='usb@1-1.1')])
            eng.set('auto_correct', True)
            st = eng.room.station('B')
            st.bg.learn(revs_of(scan([ROOM, PILLAR], *old, np.random.default_rng(1)), n=10))
            new = moved(old, 4.0, -40.0, 60.0)
            LiveReader.revs = {'usb@1-1.1': revs_of(scan([ROOM, PILLAR, PERSON], *new, np.random.default_rng(2)),
                                                    n=5)}
            eng._drift_once(100.0)
            eng._drift_once(105.0)
            self.assertEqual((st.x, st.y, st.rot), old)                 # reported, not yet corrected
            eng._drift_once(110.0)
            self.assertLess(math.hypot(st.x - new[0], st.y - new[1]), 25.0)
            self.assertLess(abs(st.rot - new[2]), 0.4)
            self.assertEqual(eng.auto_corrections, {'B': 1})
            self.assertIn('corrected automatically', eng.message[0])


if __name__ == '__main__':
    unittest.main()
