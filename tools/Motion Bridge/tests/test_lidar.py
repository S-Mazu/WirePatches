"""Lidar reader: finding the model by baud rate, revolutions of both models, finding it again. No hardware."""
import os
import struct
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import lidar  # noqa: E402
from lidar import LidarReader, crc8  # noqa: E402


def stream(points_per_turn, turns, dist=2000):
    """Packets of a sensor turning at 10 turns/s with `points_per_turn` measurements per turn."""
    out, step = bytearray(), 360.0 / points_per_turn
    for k in range(0, points_per_turn * turns, 12):
        start, end = (k * step) % 360.0, ((k + 11) * step) % 360.0
        body = bytes([0x54, 0x2C]) + struct.pack('<HH', 3600, int(start * 100))
        body += struct.pack('<' + 'HB' * 12, *([dist, 200] * 12)) + struct.pack('<HH', int(end * 100), 0)
        out += body + bytes([crc8(body)])
    return bytes(out)


class FakePort:
    """An open serial port with a sensor that streams `data` over and over at baud rate `baud`;
    at another baud rate it delivers garbage. `feed` swaps the sensor."""

    def __init__(self):
        self.baudrate, self.baud, self.data, self.pos = None, None, b'', 0
        self.lock = threading.Lock()

    def feed(self, baud, data):
        with self.lock:
            self.baud, self.data, self.pos = baud, data, 0

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def reset_input_buffer(self):
        pass

    def read(self, n):
        time.sleep(0.002)
        with self.lock:
            if self.baud is None or self.baudrate != self.baud:
                return bytes(range(256))[:min(n, 64)]
            n = min(n, 2048)
            chunk = (self.data[self.pos:] + self.data)[:n]
            self.pos = (self.pos + n) % len(self.data)
            return chunk


class Reader(unittest.TestCase):
    def setUp(self):
        self.saved = lidar.DETECT_S, lidar.SILENT_S
        lidar.DETECT_S, lidar.SILENT_S = 0.05, 0.3

    def tearDown(self):
        lidar.DETECT_S, lidar.SILENT_S = self.saved

    def run_reader(self, port, wait_for):
        rd = LidarReader('COM5', opener=lambda: port)
        rd.start()
        end = time.monotonic() + 5.0
        while time.monotonic() < end and not wait_for(rd):
            time.sleep(0.02)
        return rd

    def test_stl19p(self):
        port = FakePort()
        port.feed(230400, stream(504, 1))
        rd = self.run_reader(port, lambda r: r.rev_count >= 4)
        rd.stop()
        self.assertEqual(rd.model, 'STL-19P')
        self.assertEqual(port.baudrate, 230400)
        self.assertEqual(rd.crc_bad, 0)
        rev = rd.latest(1)[0]
        self.assertAlmostEqual(len(rev.angle), 504, delta=12)
        self.assertAlmostEqual(rev.hz, 10.0)

    def test_stl27l(self):
        port = FakePort()
        port.feed(921600, stream(2160, 1))
        rd = self.run_reader(port, lambda r: r.rev_count >= 2)
        rd.stop()
        self.assertEqual(rd.model, 'STL-27L')
        self.assertAlmostEqual(len(rd.latest(1)[0].angle), 2160, delta=12)

    def test_sensor_swapped_while_running(self):
        port = FakePort()
        port.feed(921600, stream(2160, 1))
        rd = self.run_reader(port, lambda r: r.model == 'STL-27L')
        port.feed(230400, stream(504, 1))            # other sensor on the same port: STL-27L data stops
        end = time.monotonic() + 5.0
        while time.monotonic() < end and rd.model != 'STL-19P':
            time.sleep(0.02)
        rd.stop()
        self.assertEqual(rd.model, 'STL-19P')
        self.assertTrue(rd.connected)


if __name__ == '__main__':
    unittest.main()
