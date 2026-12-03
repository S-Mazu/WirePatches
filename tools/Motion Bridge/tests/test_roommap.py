"""The room map from the measurements of all sensors. Synthetic rooms, no hardware."""
import math
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import roommap  # noqa: E402
from room import Station  # noqa: E402
from scene import Background  # noqa: E402
from test_align import PILLAR, ROOM, revs_of, scan  # noqa: E402

A_POSE, B_POSE = (0.0, 0.0, 0.0), (1200.0, 900.0, -115.8)


def station(sid, pose, extra=(), seed=1):
    st = Station(sid, sid, x=pose[0], y=pose[1], rot=pose[2])
    st.bg = Background('unused.npy')
    st.bg.learn(revs_of(scan([ROOM, PILLAR, *extra], *pose, np.random.default_rng(seed)), n=5))
    return st


def housing(pose, r=60.0):
    """A small square where a sensor stands: what the other sensor sees of its housing."""
    x, y = pose[0], pose[1]
    return [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]


class Build(unittest.TestCase):
    def setUp(self):
        self.a = station('A', A_POSE, [housing(B_POSE)])
        self.b = station('B', B_POSE, [housing(A_POSE)], seed=2)
        self.m = roommap.RoomMap.build([self.a, self.b])

    def state_at(self, x, y):
        c, r, inside = self.m.cells(np.array([x]), np.array([y]))
        return int(self.m.state[r[0], c[0]]) if inside[0] else None

    def test_walls_free_space_and_unknown(self):
        self.assertEqual(self.state_at(-3000 * 0.5 + 2500 * 0.5, -1750 + 1), roommap.OCCUPIED)    # on the wall
        self.assertEqual(self.state_at(-1000, 500), roommap.FREE)                                 # in the room
        self.assertLess(float(self.m.distance(np.array([500.0]), np.array([650.0]))[0]),          # pillar's face
                        roommap.CELL_MM * 1.5)
        self.assertEqual(self.state_at(650, 650), roommap.UNKNOWN)                                # inside it
        self.assertEqual(self.state_at(-3500, -2200), roommap.UNKNOWN)                            # outside

    def test_the_other_sensors_housing_is_no_part_of_the_room(self):
        self.assertNotEqual(self.state_at(B_POSE[0] + 60, B_POSE[1]), roommap.OCCUPIED)
        self.assertNotEqual(self.state_at(A_POSE[0] + 60, A_POSE[1]), roommap.OCCUPIED)

    def test_the_measurements_lie_on_the_map(self):
        for st in (self.a, self.b):
            sx, sy = st.bg.xy()
            mx, my = st.to_map(sx, sy)
            far = np.hypot(mx - B_POSE[0], my - B_POSE[1]) > 300
            far &= np.hypot(mx - A_POSE[0], my - A_POSE[1]) > 300
            self.assertLess(np.percentile(self.m.distance(mx[far], my[far]), 95), roommap.CELL_MM)

    def test_distance_field(self):
        # the left wall runs from (-3200, 1200) to (-3000, -1500); a point 200 mm inside the room
        x, y = -2950.0 + 200.0, -500.0
        d = float(self.m.distance(np.array([x]), np.array([y]))[0])
        a, b = np.array([-3000.0, -1500.0]), np.array([-3200.0, 1200.0])
        u = (b - a) / np.linalg.norm(b - a)
        v = np.array([x, y]) - a
        exact = abs(u[0] * v[1] - u[1] * v[0])
        self.assertLess(abs(d - exact), 0.1 * exact + roommap.CELL_MM)
        self.assertEqual(float(self.m.distance(np.array([1e6]), np.array([0.0]))[0]), roommap.DIST_MAX_MM)

    def test_save_and_load(self):
        path = os.path.join(tempfile.mkdtemp(), 'map.npz')
        self.m.save(path)
        m2 = roommap.RoomMap.load(path)
        np.testing.assert_array_equal(m2.state, self.m.state)
        self.assertEqual((m2.x0, m2.y0, m2.cell), (self.m.x0, self.m.y0, self.m.cell))
        self.assertIsNone(roommap.RoomMap.load(os.path.join(tempfile.mkdtemp(), 'none.npz')))

    def test_nothing_measured_no_map(self):
        self.assertIsNone(roommap.RoomMap.build([Station('A', 'A')]))


class DistanceField(unittest.TestCase):
    def test_against_exact_distances(self):
        occ = np.zeros((60, 80), bool)
        occ[30, 40] = True
        d = roommap.distance_field(occ, 10.0, 250.0)
        r, c = np.mgrid[0:60, 0:80]
        exact = np.minimum(np.hypot(r - 30, c - 40) * 10.0, 250.0)
        self.assertLess(np.max(np.abs(d - exact) / np.maximum(exact, 1.0)), 0.09)


class EngineMap(unittest.TestCase):
    def test_made_after_measuring_kept_with_the_venue_and_gone_after_reset(self):
        from unittest import mock
        import connections
        import engine
        from test_setup import PORTS, LiveReader, engine_with
        with mock.patch.object(engine, 'LidarReader', LiveReader), \
                mock.patch.object(connections, '_comports', return_value=PORTS):
            eng, room_dir = engine_with([Station('A', 'A', port='usb@1-1.2'),
                                         Station('B', 'B', x=B_POSE[0], y=B_POSE[1], rot=B_POSE[2],
                                                 port='usb@1-1.1')])
            for st, pose in zip(eng.room.stations, (A_POSE, B_POSE)):
                st.bg.learn(revs_of(scan([ROOM, PILLAR], *pose, np.random.default_rng(3)), n=5))
            self.assertIsNone(eng.room_map)
            eng.update_map()
            self.assertIsNotNone(eng.room_map)
            self.assertTrue(os.path.exists(os.path.join(room_dir, 'map.npz')))
            first = eng.room_map
            eng.update_map()
            self.assertIs(eng.room_map, first)                      # nothing changed: not made again
            eng.load_room('T')
            np.testing.assert_array_equal(eng.room_map.state, first.state)
            eng.reset_room()
            eng.update_map()
            self.assertIsNone(eng.room_map)
            self.assertFalse(os.path.exists(os.path.join(room_dir, 'map.npz')))


class Changes(unittest.TestCase):
    """The change layer: what stays for ABSORB_S is added, what is gone for ABSORB_S is taken away."""

    def setUp(self):
        self.m = roommap.RoomMap.build([station('A', A_POSE), station('B', B_POSE, seed=2)])
        self.box = np.array([[-1000.0 + k * 10.0, -500.0] for k in range(30)])     # the front of a box, 30 cm

    def note(self, pts, t):
        return self.m.note(pts[:, 0], pts[:, 1], np.full(len(pts), 15.0), t)

    def test_a_box_that_stays_is_added_and_taken_away_when_gone(self):
        before = float(self.m.distance(np.array([-850.0]), np.array([-500.0]))[0])
        for k in range(95):
            self.assertFalse(self.note(self.box, k * 0.1))
        self.assertTrue(self.note(self.box, 10.0))
        self.assertLess(float(self.m.distance(np.array([-850.0]), np.array([-500.0]))[0]), 20.0)
        self.assertGreater(before, 100.0)
        wall = np.array([[ROOM[0][0], ROOM[0][1]]])                 # it sees only the measured walls now
        changed = [self.note(wall, 10.0 + k * 0.5) for k in range(21)]
        self.assertTrue(any(changed))
        self.assertFalse(self.m.added.any())

    def test_someone_walking_through_is_not_added(self):
        for k in range(150):
            step = np.array([[-1500.0 + k * 20.0, 0.0]])            # 20 cm per turn: walking, 2 m/s
            self.note(step, k * 0.1)
        self.assertFalse(self.m.added.any())

    def test_carved_space_lets_a_found_sensor_see_further(self):
        st = Station('C', 'C', x=-1500.0, y=1200.0, rot=90.0)
        before = self.m.expected(st, 'STL-27L').dist.copy()
        self.m.state[self.m.state == roommap.FREE] = roommap.UNKNOWN   # as if nobody had measured the room
        blind = self.m.expected(st, 'STL-27L').dist.copy()
        ang = np.radians(np.arange(0.0, 360.0, 0.5))
        far = 6000.0
        self.m.carve(st.x, st.y, st.x + far * np.sin(ang), st.y + far * np.cos(ang), np.full(len(ang), 15.0))
        after = self.m.expected(st, 'STL-27L').dist
        self.assertLess(np.median(blind), 100.0)                     # unknown all around: it ends at once
        self.assertGreater(np.median(after), np.median(before) * 0.9)  # carved: it reaches the walls again
        self.assertFalse((self.m.carved & (self.m.state == roommap.OCCUPIED)).any())   # walls stay walls

    def test_the_measured_walls_are_never_added(self):
        wall = np.array([[ROOM[1][0] + 0.5 * (ROOM[2][0] - ROOM[1][0]), ROOM[1][1] + 0.5 * (ROOM[2][1] - ROOM[1][1])]])
        for k in range(120):
            self.note(wall, k * 0.1)
        self.assertFalse(self.m.added.any())


if __name__ == '__main__':
    unittest.main()
