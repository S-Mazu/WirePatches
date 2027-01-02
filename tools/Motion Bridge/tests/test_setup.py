"""Setting up several sensors: assigning them, learning the empty room with all at once, aligning. No hardware."""
import os
import sys
import time
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import align  # noqa: E402
import calibration  # noqa: E402
import connections  # noqa: E402
import engine  # noqa: E402
from room import Station  # noqa: E402
from test_align import PILLAR, RECT, ROOM, revs_of, scan  # noqa: E402
from test_connections import BEFORE, engine_with  # noqa: E402

# A: COM19 at socket 1-1.2, B: COM20 at socket 1-1.1, plus a third sensor
PORTS = BEFORE + [type(BEFORE[0])('COM21', '1-3')]


class LiveReader:
    """A reader that delivers the same synthetic revolution again and again once started."""

    revs = {}                   # connection -> revolutions to deliver

    def __init__(self, port, model='', device=None):
        self.port, self.model, self.device = port, model, device
        self.connected, self.packets, self.rev_count, self.crc_bad = True, 1, 0, 0

    def start(self):
        pass

    def stop(self):
        pass

    def latest(self, n=1):
        return self.revs.get(self.port, revs_of(np.zeros((0, 2))))[-n:]


class SetupBase(unittest.TestCase):
    """Fake sensors and the helpers of the tests below."""

    def setUp(self):
        self.patches = [mock.patch.object(engine, 'LidarReader', LiveReader),
                        mock.patch.object(connections, '_comports', return_value=PORTS),
                        mock.patch.object(calibration, 'beep', lambda kind: None)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    # ------------------------------------------------ learning with all sensors, then aligning
    def _two_sensor_room(self, b_pose=(1200, 900, -115.8)):
        rng = np.random.default_rng(5)
        LiveReader.revs = {'usb@1-1.2': revs_of(scan([ROOM, PILLAR], 0, 0, 0, rng)),
                           'usb@1-1.1': revs_of(scan([ROOM, PILLAR], *b_pose, rng))}
        eng, _ = engine_with([Station('A', 'A', port='usb@1-1.2'), Station('B', 'B', x=1000.0, port='usb@1-1.1')])
        eng.set('countdown_s', 0)
        return eng

    def _measure(self, eng, revs=calibration.CAL_REVS, stop=None):
        """Runs the calibration task as the engine loop would, the sensors turning as it goes."""
        self.assertTrue(eng.request('background'))
        for _ in range(revs + 5):
            for rd in eng.readers.values():
                if rd.port != stop:
                    rd.rev_count += 1
            eng.cal.step(eng.room, eng.reader_of, [])
            if eng.cal.task is None:
                break


class Setup(SetupBase):
    # ------------------------------------------------ assigning sensors
    def test_a_new_rooms_position_is_filled_first_then_new_ones_are_made(self):
        eng, _ = engine_with([Station('A', 'A')])
        done = eng.assign_sensors([('COM19', 'STL-19P'), ('COM20', 'STL-27L'), ('COM21', 'STL-27L')])
        self.assertEqual(done, [('A', 'usb@1-1.2', False), ('B', 'usb@1-1.1', True), ('C', 'usb@1-3', True)])
        self.assertEqual([s.model for s in eng.room.stations], ['STL-19P', 'STL-27L', 'STL-27L'])
        self.assertEqual(eng.assign_sensors([('COM19', 'STL-19P')]), [])           # all held: nothing changes

    def test_a_place_where_a_sensor_stood_keeps_its_scan_and_gets_no_sensor(self):
        eng, _ = engine_with([Station('A', 'A'), Station('B', 'B', x=1000.0, port='usb@1-1.2')])
        eng.room.station('A').bg.learn(revs_of(scan([ROOM], 0, 0, 0, np.random.default_rng(1))))
        done = eng.assign_sensors([('COM20', 'STL-27L')])
        self.assertEqual(done, [('C', 'usb@1-1.1', True)])
        self.assertIsNone(eng.room.station('A').port)

    def test_a_new_room_takes_over_every_sensor(self):
        eng, _ = engine_with([Station('A', 'A', port='usb@1-1.2', model='STL-19P'), Station('B', 'B'),
                              Station('C', 'C', port='usb@1-1.1', model='STL-27L')])
        self.assertTrue(eng.new_room('Next'))
        self.assertEqual([(s.sid, s.port, s.model) for s in eng.room.stations],
                         [('A', 'usb@1-1.2', 'STL-19P'), ('B', 'usb@1-1.1', 'STL-27L')])

    def test_learning_measures_every_sensor_at_once_and_aligns_them(self):
        eng = self._two_sensor_room()
        self._measure(eng)
        self.assertTrue(all(s.bg.ok for s in eng.room.stations))
        eng._align_thread.join()
        a, b = eng.room.station('A'), eng.room.station('B')
        self.assertEqual((a.x, a.y, a.rot), (0.0, 0.0, 0.0))                     # the reference stays
        self.assertLess(np.hypot(b.x - 1200, b.y - 900), 30.0)
        self.assertLess(abs(b.rot + 115.8), 0.5)
        self.assertEqual(eng.message[1], 'ok')
        self.assertIn('B aligned', eng.message[0])
        self.assertTrue(eng.undo())                                              # one step back
        self.assertEqual((b.x, b.y, b.rot), (1000.0, 0.0, 0.0))

    def test_a_sensor_without_data_is_left_out_and_named(self):
        eng = self._two_sensor_room()
        with mock.patch.object(calibration, 'CAL_TIMEOUT_S', 0.3):
            self.assertTrue(eng.request('background'))
            for _ in range(calibration.CAL_REVS + 5):
                eng.readers['usb@1-1.2'].rev_count += 1                         # only A turns
                eng.cal.step(eng.room, eng.reader_of, [])
            self.assertIsNotNone(eng.cal.task)                                  # waits for B a while
            time.sleep(0.4)
            eng.cal.step(eng.room, eng.reader_of, [])
        self.assertIsNone(eng.cal.task)
        self.assertTrue(eng.room.station('A').bg.ok)
        self.assertFalse(eng.room.station('B').bg.ok)
        self.assertEqual(eng.message[1], 'error')
        self.assertIn('Not learned at B', eng.message[0])

    def test_no_sensor_no_measurement(self):
        eng, _ = engine_with([Station('A', 'A')])
        self.assertFalse(eng.request('background'))
        self.assertIn('Detect sensors', eng.message[0])

    def test_learning_again_keeps_a_placement_that_fits(self):
        eng = self._two_sensor_room()
        b = eng.room.station('B')
        b.x, b.y, b.rot = 1210.0, 895.0, -115.9                                 # aligned before
        self._measure(eng)
        eng._align_thread.join()
        self.assertIn('B already aligned', eng.message[0])
        self.assertEqual((b.x, b.y, b.rot), (1210.0, 895.0, -115.9))


class Venues(SetupBase):
    def test_reset_keeps_only_the_sensors(self):
        eng = self._two_sensor_room()
        self._measure(eng)
        eng._align_thread.join()
        eng.room.area, eng.room.base = [[0, 0], [1000, 0], [1000, 1000]], 0
        eng.room.hints.append({'x': 0.0, 'y': 0.0, 'r': 500.0, 'sid': 'B'})
        eng.room.primary = 'B'
        eng.reset_room()
        r = eng.room
        self.assertEqual([(s.sid, s.port, s.x, s.rot) for s in r.stations],
                         [('A', 'usb@1-1.2', 0.0, 0.0), ('B', 'usb@1-1.1', 1000.0, 0.0)])
        self.assertTrue(all(s.bg is None or not s.bg.ok for s in r.stations))
        self.assertFalse(any(os.path.exists(r.scan_path(s.sid)) for s in r.stations))
        self.assertEqual((r.area, r.hints, r.primary), (None, [], None))
        self.assertFalse(eng.undo())

    def test_deleting_the_current_venue_moves_to_another(self):
        eng = self._two_sensor_room()
        first = eng.room.name
        self.assertTrue(eng.new_room('Second'))
        self.assertTrue(eng.delete_room('Second'))
        self.assertEqual(eng.room.name, first)
        self.assertNotIn('Second', os.listdir(eng.rooms_dir))
        self.assertTrue(eng.delete_room(first))                                 # the last one: a new one instead
        self.assertEqual(eng.room.name, 'Default')
        self.assertEqual([s.port for s in eng.room.stations], ['usb@1-1.2', 'usb@1-1.1'])
        self.assertFalse(eng.delete_room('nothing'))


class KeepsCurrent(unittest.TestCase):
    def test_a_regular_room_keeps_the_placement_that_was_right(self):
        # A plain rectangle looks the same turned by 180 degrees: from A at (-500, 0), B at (500, 300) turned
        # by 20 degrees fits at (1000, 300, 20) and at (0, -300, -160) in A's frame. Whichever is set stays.
        rng = np.random.default_rng(3)
        fixed = scan([RECT], -500, 0, 0, rng)
        moving = scan([RECT], 500, 300, 20.0, rng)
        for guess, want in (((20.3, 1020.0, 290.0), (20.0, 1000.0, 300.0)),
                             ((-159.7, 15.0, -290.0), (-160.0, 0.0, -300.0))):
            r = align.align(moving, fixed, guess=guess)
            self.assertTrue(r.ambiguous)
            self.assertLess(abs((r.rot - want[0] + 180) % 360 - 180), 0.3)
            self.assertLess(np.hypot(r.x - want[1], r.y - want[2]), 20.0)

    def test_a_wrong_guess_does_not_hold_it_back(self):
        rng = np.random.default_rng(1)
        fixed = scan([ROOM, PILLAR], 0, 0, 0, rng)
        moving = scan([ROOM, PILLAR], 1200, 900, -115.8, rng)
        r = align.align(moving, fixed, guess=(0.0, 1000.0, 0.0))
        self.assertLess(np.hypot(r.x - 1200, r.y - 900), 20.0)
        self.assertLess(abs(r.rot + 115.8), 0.3)



class Hints(unittest.TestCase):
    """Circles where a sensor stands: the search stays inside them."""

    def test_a_circle_picks_the_right_one_of_two_mirror_images(self):
        rng = np.random.default_rng(3)
        fixed = scan([RECT], -500, 0, 0, rng)
        moving = scan([RECT], 500, 300, 20.0, rng)
        for region, want in (((1000.0, 300.0, 500.0), (20.0, 1000.0, 300.0)),
                             ((0.0, -300.0, 500.0), (-160.0, 0.0, -300.0))):
            r = align.align(moving, fixed, region=region)
            self.assertLess(abs((r.rot - want[0] + 180) % 360 - 180), 0.3)
            self.assertLess(np.hypot(r.x - want[1], r.y - want[2]), 20.0)

    def test_nothing_fits_in_a_wrong_circle(self):
        rng = np.random.default_rng(1)
        fixed = scan([ROOM, PILLAR], 0, 0, 0, rng)
        moving = scan([ROOM, PILLAR], 1200, 900, -115.8, rng)
        r = align.align(moving, fixed, region=(-2000.0, -1000.0, 400.0))
        self.assertTrue(r is None or not r.ok)


class Reference(SetupBase):
    def test_the_reference_stays_and_the_circle_learns_its_sensor(self):
        eng = self._two_sensor_room()
        eng.room.primary = 'B'                                                  # B is the reference now
        eng.room.hints.append({'x': 2333.0, 'y': -688.0, 'r': 600.0, 'sid': None})     # where A is, seen from B
        self._measure(eng)
        eng._align_thread.join()
        a, b = eng.room.station('A'), eng.room.station('B')
        self.assertEqual((b.x, b.y, b.rot), (1000.0, 0.0, 0.0))                 # the reference did not move
        self.assertEqual(eng.room.hints[0]['sid'], 'A')
        # A as seen from B: B stands at (1000, 0) unturned, but really at (1200, 900) turned by -115.8
        self.assertLess(abs((a.rot - 115.8 + 180) % 360 - 180), 0.5)
        self.assertLess(np.hypot(a.x - 2333.0, a.y + 688.0), 30.0)
        self.assertEqual(eng.message[1], 'ok')

    def test_a_wrong_circle_is_reported_and_nothing_moves(self):
        eng = self._two_sensor_room()
        eng.room.hints.append({'x': -2500.0, 'y': 1500.0, 'r': 400.0, 'sid': 'B'})
        self._measure(eng)
        eng._align_thread.join()
        b = eng.room.station('B')
        self.assertEqual((b.x, b.y, b.rot), (1000.0, 0.0, 0.0))
        self.assertEqual(eng.message[1], 'error')
        self.assertIn('inside its circle', eng.message[0])


if __name__ == '__main__':
    unittest.main()
