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


class Setup(unittest.TestCase):
    def setUp(self):
        self.patches = [mock.patch.object(engine, 'LidarReader', LiveReader),
                        mock.patch.object(connections, '_comports', return_value=PORTS),
                        mock.patch.object(calibration, 'beep', lambda kind: None)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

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
        self.assertIn('Find and assign sensors', eng.message[0])

    def test_learning_again_keeps_a_placement_that_fits(self):
        eng = self._two_sensor_room()
        b = eng.room.station('B')
        b.x, b.y, b.rot = 1210.0, 895.0, -115.9                                 # aligned before
        self._measure(eng)
        eng._align_thread.join()
        self.assertIn('B already aligned', eng.message[0])
        self.assertEqual((b.x, b.y, b.rot), (1210.0, 895.0, -115.9))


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


if __name__ == '__main__':
    unittest.main()
