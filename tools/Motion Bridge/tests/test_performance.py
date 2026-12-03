"""Start and stop of a performance: the check list and the summary, with a stand-in engine. No hardware."""
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import performance  # noqa: E402
from room import Room, Station  # noqa: E402


class Rev:
    def __init__(self, t):
        self.t = t


class Reader:
    def __init__(self, t):
        self.connected, self.drops, self.crc_bad, self.rev_count, self._t = True, 0, 0, 0, t

    def latest(self, n=1):
        return [Rev(self._t)]


class Bg:
    ok = True


class Spout:
    frames, recreations = 0, 0


class Eng:
    """What performance.py reads from the engine."""

    def __init__(self, now):
        self.room = Room('x', 'T')
        self.room.stations = [Station('A', 'A', port='usb@1'), Station('B', 'B', port='usb@2')]
        for st in self.room.stations:
            st.bg = Bg()
        self.room.area, self.room.base = [[0, 0], [3000, 0], [3000, 3000], [0, 3000]], 0
        self.readers = {'usb@1': Reader(now), 'usb@2': Reader(now)}
        self.align_info = {'B': ('aligned', 'ok')}
        self.spout, self.loop_errors = Spout(), 0
        self.output = (True, 'Output: ok')
        self.drift = types.SimpleNamespace(moved={}, lost=set(), rev={})
        self.moves = {}
        self.auto_corrections = {}
        self.lost_count = {}
        self.lost_s = {}
        self._lost_t = {}
        self.relocations = {}

    def output_status(self):
        return self.output


class Check(unittest.TestCase):
    def test_all_there(self):
        eng = Eng(100.0)
        lines = performance.check(eng, now=100.2)
        self.assertEqual([lv for lv, _ in lines], ['ok'])
        self.assertIn('2 sensors with data', lines[0][1])

    def test_what_is_missing_is_named(self):
        eng = Eng(100.0)
        eng.readers['usb@2'].connected = False
        eng.room.station('A').bg = None
        eng.room.area = None
        eng.align_info = {'B': ('not aligned: its walls match none of the others', 'error')}
        eng.output = (False, 'Output STOPPED: no frame for 5 s')
        text = ' '.join(t for _, t in performance.check(eng, now=100.2))
        for part in ('Sensor B: no data', 'not measured at A', 'Sensor B not aligned', 'No area', 'STOPPED'):
            self.assertIn(part, text)
        self.assertNotIn('ok', [lv for lv, _ in performance.check(eng, now=100.2)])

    def test_a_moved_sensor_is_named(self):
        eng = Eng(100.0)
        eng.drift.moved['B'] = (3.0, 0.0, 0.0)
        lines = performance.check(eng, now=100.2)
        self.assertIn(('warn', 'Sensor B was moved (turned 3.0 degrees to the left): correct it in the status at '
                               'the top.'), lines)

    def test_no_sensor(self):
        eng = Eng(100.0)
        for st in eng.room.stations:
            st.port = None
        self.assertEqual(performance.check(eng, now=100.0), [('bad', 'No sensor: step 1, Detect sensors.')])


class Summary(unittest.TestCase):
    def test_a_quiet_performance(self):
        eng = Eng(0.0)
        perf = performance.Performance()
        perf.start(eng, now=0.0)
        for t in range(1, 601):                         # 10 minutes, data all the time
            for rd in eng.readers.values():
                rd._t, rd.rev_count = float(t), rd.rev_count + 10
            eng.spout.frames += 30
            perf.tick(eng, now=float(t))
        lines = perf.stop(eng, now=600.0)
        self.assertEqual({lv for lv, _ in lines}, {'ok'})
        self.assertIn('10:00 min, 18000 frames sent (30/s)', lines[0][1])
        self.assertFalse(perf.running)

    def test_what_stood_out(self):
        eng = Eng(0.0)
        perf = performance.Performance()
        perf.start(eng, now=0.0)
        b = eng.readers['usb@2']
        for t in range(1, 121):
            eng.readers['usb@1']._t = float(t)
            if not 30 <= t < 45:                         # B has no data for 15 s
                b._t = float(t)
            eng.output = (False, 'Output NOT READABLE') if 60 <= t < 70 else (True, 'Output: ok')
            perf.tick(eng, now=float(t))
        b.drops, b.crc_bad = 1, 40
        eng.moves['B'] = 1
        eng.drift.moved['B'] = (3.0, 0.0, 0.0)
        eng.lost_count['A'], eng.lost_s['A'] = 1, 4.0
        eng.relocations['A'] = 1
        eng.drift.rev['A'] = types.SimpleNamespace(dropped=40)
        eng.spout.recreations, eng.loop_errors = 1, 2
        text = ' '.join(t for _, t in perf.stop(eng, now=120.0))
        for part in ('Sensor A: lost 1x for 4 s in all (left out of the field), found again 1x by a search of the '
                     'room map, 40 turns left out (its view changed at once)',
                     'Sensor B: dropped out 1x, no data for 15 s, 40 CRC errors (check the cable), moved 1x, not corrected',
                     'did not reach Arena for 10 s, sender recreated 1x', '2 errors in the processing'):
            self.assertIn(part, text)


if __name__ == '__main__':
    unittest.main()
