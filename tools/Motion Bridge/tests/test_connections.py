"""Connections: positions hold the USB socket of their sensor, not the COM number. No hardware."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import connections  # noqa: E402
import engine  # noqa: E402
import lidar  # noqa: E402
from room import Station  # noqa: E402


class Port:
    """Stands in for an entry of serial.tools.list_ports.comports()."""

    def __init__(self, device, location=None):
        self.device, self.location = device, location


BEFORE = [Port('COM11'), Port('COM19', '1-1.2'), Port('COM20', '1-1.1')]
AFTER = [Port('COM11'), Port('COM19', '1-1.1'), Port('COM20', '1-1.2')]    # replugged: numbers swapped


class Connections(unittest.TestCase):
    def test_usb_ports_are_held_by_socket(self):
        self.assertEqual(connections.of_device('COM19', BEFORE), 'usb@1-1.2')
        self.assertEqual(connections.of_device('COM11', BEFORE), 'COM11')          # no USB location
        self.assertEqual(connections.of_device('COM7', BEFORE), 'COM7')            # not plugged in

    def test_swapped_numbers_are_followed(self):
        self.assertEqual(connections.resolve('usb@1-1.2', BEFORE), 'COM19')
        self.assertEqual(connections.resolve('usb@1-1.2', AFTER), 'COM20')
        self.assertIsNone(connections.resolve('usb@1-3', AFTER))                   # nothing in that socket
        self.assertEqual(connections.resolve('COM11', AFTER), 'COM11')

    def test_describe(self):
        self.assertEqual(connections.describe('usb@1-1.2', 'COM20'), 'USB 1-1.2 (COM20)')
        self.assertEqual(connections.describe('usb@1-3'), 'USB 1-3 (not plugged in)')
        self.assertEqual(connections.describe('COM11', 'COM11'), 'COM11')


class ReaderOpensTheSocket(unittest.TestCase):
    def test_reader_resolves_each_time_it_connects(self):
        opened = []
        with mock.patch.object(connections, '_comports', return_value=BEFORE), \
                mock.patch.object(lidar.serial, 'Serial', side_effect=lambda dev, *a, **k: opened.append(dev)):
            rd = lidar.LidarReader('usb@1-1.2')
            rd._open()
            with mock.patch.object(connections, '_comports', return_value=AFTER):
                rd._open()
        self.assertEqual(opened, ['COM19', 'COM20'])
        self.assertEqual(rd.device, 'COM20')

    def test_empty_socket_is_an_error_the_reader_retries(self):
        with mock.patch.object(connections, '_comports', return_value=AFTER):
            with self.assertRaises(lidar.serial.SerialException):
                lidar.LidarReader('usb@1-3')._open()


class FakeReader:
    def __init__(self, port, model='', device=None):
        self.port, self.model, self.device = port, model, device

    def start(self):
        pass

    def stop(self):
        pass


def engine_with(stations):
    folder = tempfile.mkdtemp()
    room_dir = os.path.join(folder, 'rooms', 'T')
    os.makedirs(room_dir)
    with open(os.path.join(room_dir, 'room.json'), 'w') as f:
        json.dump({'stations': [s.to_dict() for s in stations], 'area': [], 'base': 0,
                   'exclusions': [], 'barriers': [], 'ref': None}, f)
    with open(os.path.join(folder, 'settings.json'), 'w') as f:
        json.dump({'room': 'T'}, f)
    return engine.Engine(folder), room_dir


class EnginePositions(unittest.TestCase):
    def setUp(self):
        self.patches = [mock.patch.object(engine, 'LidarReader', FakeReader),
                        mock.patch.object(connections, '_comports', return_value=BEFORE)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_older_rooms_keep_their_sensor_by_socket(self):
        eng, room_dir = engine_with([Station('A', 'A', port='COM19'), Station('B', 'B', x=200.0, port='COM20')])
        self.assertEqual([s.port for s in eng.room.stations], ['usb@1-1.2', 'usb@1-1.1'])
        with open(os.path.join(room_dir, 'room.json')) as f:
            self.assertEqual([s['port'] for s in json.load(f)['stations']], ['usb@1-1.2', 'usb@1-1.1'])
        self.assertEqual(sorted(eng.readers), ['usb@1-1.1', 'usb@1-1.2'])

    def test_assigning_a_port_stores_its_socket(self):
        eng, _ = engine_with([Station('A', 'A'), Station('B', 'B', x=200.0)])
        eng.set_port('B', 'COM20')
        eng.set_port('A', 'COM19')
        self.assertEqual(eng.room.station('A').port, 'usb@1-1.2')
        self.assertEqual(eng.room.station('B').port, 'usb@1-1.1')

    def test_a_second_sensor_gets_its_own_position(self):
        eng, _ = engine_with([Station('A', 'A', port='usb@1-1.2')])
        done = eng.assign_sensors([('COM19', 'STL-19P'), ('COM20', 'STL-27L')])
        self.assertEqual(done, [('B', 'usb@1-1.1', True)])                     # COM19 is A's already
        self.assertEqual([s.port for s in eng.room.stations], ['usb@1-1.2', 'usb@1-1.1'])
        self.assertEqual(eng.room.station('B').model, 'STL-27L')
        self.assertEqual(sorted(eng.readers), ['usb@1-1.1', 'usb@1-1.2'])       # both read at once

    def test_model_is_learned_and_a_swap_reported_once(self):
        eng, _ = engine_with([Station('A', 'A', port='usb@1-1.2')])
        st = eng.room.station('A')
        eng.check_models([(st, FakeReader('usb@1-1.2', 'STL-19P', 'COM19'))])
        self.assertEqual(st.model, 'STL-19P')
        swapped = FakeReader('usb@1-1.2', 'STL-27L', 'COM19')
        eng.check_models([(st, swapped)])
        text, level, _ = eng.message
        self.assertEqual(level, 'warn')
        self.assertIn('expects a STL-19P', text)
        eng.message = ('', 'info', 0.0)
        eng.check_models([(st, swapped)])
        self.assertEqual(eng.message[0], '')                                     # reported once
        self.assertEqual(st.model, 'STL-19P')                                   # not corrected silently


if __name__ == '__main__':
    unittest.main()
