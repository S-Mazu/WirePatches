"""Following the sensors: small moves are corrected, a covered or carried sensor is left out and found
again. Synthetic rooms, no hardware."""
import math
import os
import sys
import time
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import align  # noqa: E402
import drift  # noqa: E402
from lidar import Revolution  # noqa: E402
from room import Station  # noqa: E402
from scene import Background  # noqa: E402
from test_align import PILLAR, ROOM, revs_of, scan  # noqa: E402

PERSON = [(1500, 1000), (1800, 1000), (1800, 1300), (1500, 1300)]     # someone standing in the room


def background(pose, seed=1):
    bg = Background('unused.npy')
    bg.learn(revs_of(scan([ROOM, PILLAR], *pose, np.random.default_rng(seed)), n=10))
    return bg


def moved(pose, rot, x, y):
    """A sensor at pose turned by rot in its own frame and shifted by (x, y) in its own frame."""
    a = math.radians(pose[2])
    return (pose[0] + math.cos(a) * x - math.sin(a) * y, pose[1] + math.sin(a) * x + math.cos(a) * y,
            pose[2] + rot)


class Describe(unittest.TestCase):
    def test_describe(self):
        self.assertEqual(drift.describe(3.2, 30.0, 30.0), 'turned 3.2 degrees to the left, shifted 4.2 cm')
        self.assertEqual(drift.describe(-2.0, 0.0, 0.0), 'turned 2.0 degrees to the right')
        self.assertEqual(drift.describe(0.0, 3.0, 4.0), 'shifted 5 mm')


class Correct(unittest.TestCase):
    def test_the_position_follows_the_sensor(self):
        for flip in (False, True):
            st = Station('B', 'B', x=1200.0, y=900.0, rot=-115.8, flip=flip)
            x, y, r = drift.moved_pose(st, 5.0, 70.0, -40.0)
            # a wall point seen now at p must map to where it was: old(R(5) p + t) == new(p)
            p = (np.array([1000.0, -300.0]), np.array([2500.0, 800.0]))
            old_map = st.to_map(*(np.array(align._rot(np.stack(p, 1), 5.0) + [70.0, -40.0]).T))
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


class FollowOne(unittest.TestCase):
    def feed(self, offsets, noise, seed=0):
        f = drift.Follow()
        rng = np.random.default_rng(seed)
        for k in range(31):
            rel = tuple(np.asarray(offsets) + rng.normal(0, noise, 3))
            f.add(k * 0.1, rel, (0.0, 0.0, 0.0), 0.8)
        return f

    def test_scatter_alone_is_no_move(self):
        self.assertIsNone(self.feed((0.0, 0.0, 0.0), (0.2, 15.0, 15.0)).move('STL-27L', 0.1))

    def test_a_turn_of_the_angle_step_is_a_move(self):
        mv = self.feed((0.3, 0.0, 0.0), (0.1, 5.0, 5.0)).move('STL-27L', 0.1)
        self.assertIsNotNone(mv)
        self.assertAlmostEqual(mv[0], 0.3, delta=0.1)

    def test_a_few_millimetres_are_a_move_when_they_are_sure(self):
        self.assertIsNotNone(self.feed((0.0, 4.0, 0.0), (0.01, 1.0, 1.0)).move('STL-27L', 0.1))
        self.assertIsNone(self.feed((0.0, 4.0, 0.0), (0.01, 30.0, 30.0)).move('STL-27L', 0.1))

    def test_not_before_the_buffer_is_full(self):
        f = drift.Follow()
        for k in range(10):
            f.add(k * 0.1, (2.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.8)
        self.assertIsNone(f.move('STL-27L', 0.1))

    def test_a_score_that_falls_to_half_does_not_fit(self):
        f = drift.Follow()
        for k in range(1000):
            f.add(k * 0.1, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.8)
        self.assertTrue(f.fits)
        for k in range(30):
            f.add(100.0 + k * 0.1, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.1)
        self.assertFalse(f.fits)
        self.assertTrue(f.found(0.5))
        self.assertFalse(f.found(0.3))
        f.found_again()                                            # found: it fits until the next turn says otherwise
        self.assertTrue(f.fits)
        f.add(110.0, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.7)
        self.assertTrue(f.fits)


class Stream:
    """A reader whose revolutions are pushed one by one (rev_count counts them)."""

    def __init__(self, port, model='', device=None):
        self.port, self.model, self.device = port, 'STL-27L', device
        self.connected, self.packets, self.rev_count, self.crc_bad, self.drops = True, 1, 0, 0, 0
        self.revs = []

    def start(self):
        pass

    def stop(self):
        pass

    def latest(self, n=1):
        return self.revs[-n:]

    def push(self, r):
        self.revs.append(r)
        self.rev_count += 1


def turn(pose, t, seed, extra=(PERSON,)):
    pts = scan([ROOM, PILLAR, *extra], *pose, np.random.default_rng(seed), step=0.167, noise=5.0)
    ang = np.degrees(np.arctan2(pts[:, 0], pts[:, 1])) % 360.0
    o = np.argsort(ang)
    return Revolution(t, ang[o].astype(np.float32), np.hypot(pts[:, 0], pts[:, 1])[o].astype(np.float32),
                      np.full(len(o), 100, np.uint8), 10.0)


def again(r, t):
    return Revolution(t, r.angle, r.dist, r.intensity, r.hz)


class EngineFollows(unittest.TestCase):
    """The engine takes each revolution through the ring buffer (_judge) and follows it in the map
    (_follow_once); these call the two directly instead of running the threads."""

    def setUp(self):
        import connections
        import engine
        from test_setup import PORTS, engine_with
        self.patches = [mock.patch.object(engine, 'LidarReader', Stream),
                        mock.patch.object(connections, '_comports', return_value=PORTS)]
        for p in self.patches:
            p.start()
        self.old = (1200.0, 900.0, -115.8)
        self.eng, _ = engine_with([Station('A', 'A', port='usb@1-1.2'),
                                   Station('B', 'B', x=self.old[0], y=self.old[1], rot=self.old[2], port='usb@1-1.1')])
        for st, pose, seed in zip(self.eng.room.stations, ((0.0, 0.0, 0.0), self.old), (1, 2)):
            st.bg.learn(revs_of(scan([ROOM, PILLAR], *pose, np.random.default_rng(seed)), n=5))
        self.eng.update_map()
        self.st = self.eng.room.station('B')
        self.rd = self.eng.readers['usb@1-1.1']
        self.t = 100.0

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def run_for(self, revs, secs, follow=True):
        """Pushes the revolutions in turn, 10 per second, for secs; judges each and follows every one."""
        out = []
        for k in range(int(secs * 10)):
            self.t += 0.1
            self.rd.push(again(revs[k % len(revs)], self.t))
            out.append(self.eng._judge(self.st, self.rd, 1, self.t))
            if follow:
                self.eng._follow_once(self.t)
        return out

    def test_a_small_bump_is_followed_with_auto_correct(self):
        self.eng.set('auto_correct', True)
        here = [turn(self.old, 0.0, s) for s in range(3)]
        self.run_for(here, 2.0)
        new = moved(self.old, -0.8, 25.0, 15.0)                       # someone bumped into it
        there = [turn(new, 0.0, 10 + s) for s in range(3)]
        out = self.run_for(there, 4.0)
        self.assertTrue(all(r is not None for r in out))                # never left out: a bump is not a loss
        self.assertGreaterEqual(self.eng.auto_corrections.get('B', 0), 1)
        self.assertLess(math.hypot(self.st.x - new[0], self.st.y - new[1]), 8.0)
        self.assertLess(abs(self.st.rot - new[2]), 0.2)

    def test_without_auto_correct_it_is_reported_and_corrected_by_click(self):
        here = [turn(self.old, 0.0, s) for s in range(3)]
        self.run_for(here, 2.0)
        new = moved(self.old, 0.8, 0.0, 0.0)
        self.run_for([turn(new, 0.0, 10 + s) for s in range(3)], 4.0)
        self.assertIn('B', self.eng.drift.moved)
        self.assertEqual(self.eng.message[1], 'warn')
        self.assertEqual((self.st.x, self.st.y, self.st.rot), self.old)
        self.assertTrue(self.eng.correct_sensor('B'))
        self.assertLess(abs(self.st.rot - new[2]), 0.2)

    def test_covered_it_is_left_out_lost_and_back_when_uncovered(self):
        here = [turn(self.old, 0.0, s) for s in range(3)]
        self.run_for(here, 3.0)
        ang = np.arange(0.0, 360.0, 0.167, dtype=np.float32)
        hand = Revolution(0.0, ang, np.full(len(ang), 40.0, np.float32), np.full(len(ang), 100, np.uint8), 10.0)
        out = self.run_for([hand], 3.5)
        self.assertTrue(all(r is None for r in out))                    # left out from the first turn
        self.assertIn('B', self.eng.drift.lost)
        self.assertEqual(self.eng.lost_count, {'B': 1})
        self.assertEqual(self.eng.message[1], 'error')
        out = self.run_for(here, 0.5)
        self.assertIsNotNone(out[-1])
        self.assertNotIn('B', self.eng.drift.lost)

    def test_carried_somewhere_else_it_is_found_and_works_on(self):
        here = [turn(self.old, 0.0, s) for s in range(3)]
        self.run_for(here, 3.0)
        new = (-1500.0, 1200.0, 90.0)
        there = [turn(new, 0.0, 20 + s) for s in range(3)]
        self.run_for(there, 7.0)
        deadline = time.time() + 60.0
        while 'B' not in self.eng.drift.confirming and time.time() < deadline:
            time.sleep(0.2)
            if self.eng._search is None:
                self.eng._follow_once(self.t)
        self.assertIn('B', self.eng.drift.lost)                         # found, but not back before it is confirmed
        self.assertEqual(self.eng.sensor_state('B'), 'confirming')
        out = self.run_for(there, 3.5)
        self.assertNotIn('B', self.eng.drift.lost)
        self.assertIsNotNone(out[-1])
        self.eng.save_room()                                            # the file keeps where it was measured
        import json
        with open(os.path.join(self.eng.room.folder, 'room.json')) as f:
            saved = next(s for s in json.load(f)['stations'] if s['sid'] == 'B')
        self.assertEqual((saved['x'], saved['y'], saved['rot']), self.old)
        self.assertLess(math.hypot(self.st.x - new[0], self.st.y - new[1]), 15.0)
        self.assertLess(math.hypot(self.st.x - new[0], self.st.y - new[1]), 15.0)
        self.assertLess(abs((self.st.rot - new[2] + 180) % 360 - 180), 0.3)
        self.assertEqual(self.eng.relocations, {'B': 1})
        out = self.run_for(there, 1.0)
        self.assertIsNotNone(out[-1])                                   # it works on at the new place


if __name__ == '__main__':
    unittest.main()
