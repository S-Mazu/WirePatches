"""Reader for the LDROBOT STL-27L and STL-19P 2D lidars (datasheets STL-27L V0.3, STL-19P).

Both stream the same 47-byte packets from power-on and take no commands; only the baud rate and the
number of measurements differ (MODELS). The reader finds the model by listening at each baud rate,
so a port works with either sensor and the sensor can be swapped while the bridge runs.
Packet: 0x54 0x2C, speed (deg/s), start angle (0.01 deg), 12 x (distance mm, intensity),
end angle (0.01 deg), timestamp (ms), CRC8 (polynomial 0x4D).
Angles: 0 = sensor front, increasing clockwise.
"""
import logging
import statistics
import struct
import threading
import time
from collections import deque

import numpy as np
import serial

import connections

log = logging.getLogger(__name__)

PKT_LEN = 47
POINTS_PER_PKT = 12
MODELS = (                  # name, baud rate, measurements per second (datasheets)
    ('STL-27L', 921600, 21600),
    ('STL-19P', 230400, 5000),
)
RATE = {name: rate for name, _, rate in MODELS}

# What the datasheets say about each model (STL-27L V0.3, STL-19P V1.0, section 4.1 and remark 7.2). The
# accuracy is the mean error and STD the standard deviation (1 sigma) of a distance, per range band:
# (up to mm, mean error mm, STD mm). The thresholds of the bridge are taken from these, not guessed.
SPECS = {
    'STL-27L': {'step_deg': 0.167, 'yaw_deg': 1.0, 'min_mm': 30.0, 'black_mm': 10000.0, 'white_mm': 25000.0,
                'bands': ((2000.0, 15.0, 5.0), (8000.0, 20.0, 15.0), (float('inf'), 30.0, 25.0))},
    'STL-19P': {'step_deg': 0.72, 'yaw_deg': 1.0, 'min_mm': 30.0, 'black_mm': 8000.0, 'white_mm': 12000.0,
                'bands': ((500.0, 10.0, 2.0), (2000.0, 20.0, 4.0), (float('inf'), 30.0, 15.0))},
}
TURNS_HZ = 10.0             # typical turns per second of both models (datasheets)
DEFAULT_SPEC = SPECS['STL-19P']     # model not known yet: the coarser of the two


def spec(model):
    """The datasheet values of a model (the coarser model's while it is not known)."""
    return SPECS.get(model, DEFAULT_SPEC)


def std_mm(model, dist):
    """Standard deviation (1 sigma, mm) of measured distances (mm, array) by the datasheet's range bands."""
    d = np.asarray(dist, float)
    out = np.empty(d.shape, float)
    lo = -np.inf
    for upto, _, std in spec(model)['bands']:
        out[(d > lo) & (d <= upto)] = std
        lo = upto
    out[d <= 0] = spec(model)['bands'][0][2]
    return out
DETECT_S = 0.3              # listening time per baud rate when finding the model
MIN_PACKETS = 5             # valid packets that identify a model (STL-19P: about 125 in 0.3 s)
SILENT_S = 2.0              # no valid packet for this long: find the model again (sensor swapped or off)


def _crc_table(poly=0x4D):
    table = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = ((c << 1) ^ poly) & 0xFF if c & 0x80 else (c << 1) & 0xFF
        table.append(c)
    return bytes(table)


CRC_TABLE = _crc_table()
_POINTS = struct.Struct('<' + 'HB' * POINTS_PER_PKT)


def crc8(data):
    c = 0
    for b in data:
        c = CRC_TABLE[c ^ b]
    return c


def count_packets(data: bytes) -> tuple:
    """(valid packets, rotation in turns per second or 0) found in raw bytes."""
    i, n, good, speeds = 0, len(data), 0, []
    while n - i >= PKT_LEN:
        if data[i] == 0x54 and data[i + 1] == 0x2C and crc8(data[i:i + PKT_LEN - 1]) == data[i + PKT_LEN - 1]:
            good += 1
            speeds.append(struct.unpack_from('<H', data, i + 2)[0])
            i += PKT_LEN
        else:
            i += 1
    hz = statistics.median(speeds) / 360.0 if speeds else 0.0
    return good, hz


def detect(s, listen_s=DETECT_S, models=MODELS) -> tuple:
    """Listens on an open port at each model's baud rate. Returns (model name or '', packets, turns/s).

    At the wrong baud rate the bytes are garbage and no packet passes the CRC, so the first rate
    that delivers MIN_PACKETS valid packets names the model. The port is left at that rate.
    """
    for name, baud, _ in models:
        s.baudrate = baud
        s.reset_input_buffer()
        data = bytearray()
        end = time.monotonic() + listen_s
        while time.monotonic() < end:
            data += s.read(4096)
        good, hz = count_packets(bytes(data))
        if good >= MIN_PACKETS:
            return name, good, hz
    return '', 0, 0.0


class Revolution:
    """One full turn of the sensor."""

    __slots__ = ('t', 'angle', 'dist', 'intensity', 'hz')

    def __init__(self, t, angle, dist, intensity, hz):
        self.t = t                  # time.time() when the turn was complete
        self.angle = angle          # float32 degrees, 0 = front, clockwise
        self.dist = dist            # float32 mm, 0 = no return
        self.intensity = intensity  # uint8
        self.hz = hz                # rotation speed reported by the sensor


class LidarReader(threading.Thread):
    """Reads the serial port in the background and collects full revolutions.

    `port` is a connection (connections.py): a USB socket or a port name. It is resolved to the
    COM port it has now each time the reader (re)connects, so renumbered ports are followed.
    Finds the model first (detect) and finds it again when no valid packet arrives for SILENT_S.
    Reconnects on its own when the port disappears (cable pulled, adapter reset).
    """

    def __init__(self, port, keep=200, models=MODELS, opener=None):
        super().__init__(daemon=True)
        self.port, self.models = port, models
        self.opener = opener or self._open
        self.device = None          # COM port the connection had when last opened
        self.model = ''             # name of the sensor found on the port, '' while unknown
        self.revs = deque(maxlen=keep)
        self.lock = threading.Lock()
        self.running = True
        self.connected = False      # port open (the model may still be unknown)
        self.last_error = ''
        self.packets = 0
        self.crc_bad = 0
        self.bytes = 0
        self.rev_count = 0
        self.drops = 0              # times the data stopped: port lost, or no valid packet for SILENT_S
        self.raw_sink = None        # open binary file: raw serial bytes are written to it
        self._a, self._d, self._i, self._spd = [], [], [], []
        self._last_angle = None

    def _open(self):
        device = connections.resolve(self.port)
        if device is None:
            raise serial.SerialException(f'{connections.describe(self.port)}: no adapter there')
        self.device = device
        return serial.Serial(device, self.models[0][1], timeout=0.1)

    def stop(self):
        self.running = False

    def latest(self, n=1):
        with self.lock:
            return list(self.revs)[-n:]

    def run(self):
        while self.running:
            try:
                with self.opener() as s:
                    log.info('sensor on %s connected (%s)', self.port, self.device or self.port)
                    self.connected, self.last_error = True, ''
                    while self.running:
                        self._find_model(s)
                        if self.running:
                            self._read(s)
            except (serial.SerialException, OSError) as e:
                if self.connected and self.model:
                    self.drops += 1
                if self.connected or self.last_error != str(e):     # each new state once, not every second
                    log.warning('sensor on %s lost: %s', self.port, e)
                self.connected, self.last_error, self.model = False, str(e), ''
                time.sleep(1.0)

    def _find_model(self, s):
        """Listens at each baud rate until a model answers (the sensor may still be off)."""
        quiet = False
        while self.running:
            name, _, hz = detect(s, models=self.models)
            if name:
                self.model = name
                self._a, self._d, self._i, self._spd, self._last_angle = [], [], [], [], None
                log.info('sensor on %s: %s, %.1f turns/s', self.port, name, hz)
                return
            if not quiet:
                log.warning('sensor on %s: no lidar data at any baud rate, still listening', self.port)
                quiet = True

    def _read(self, s):
        """Reads packets until no valid one arrives for SILENT_S."""
        buf = bytearray()
        last_ok, seen = time.monotonic(), self.packets
        while self.running:
            chunk = s.read(8192)
            now = time.monotonic()
            if chunk:
                self.bytes += len(chunk)
                if self.raw_sink:
                    self.raw_sink.write(chunk)
                buf += chunk
                buf = self._parse(buf)
            if self.packets != seen:
                last_ok, seen = now, self.packets
            elif now - last_ok > SILENT_S:
                log.warning('sensor on %s: no valid %s data for %.1f s, finding the model again',
                            self.port, self.model, SILENT_S)
                self.drops += 1
                self.model = ''
                return

    def _parse(self, buf):
        i, n = 0, len(buf)
        while n - i >= PKT_LEN:
            if buf[i] == 0x54 and buf[i + 1] == 0x2C:
                pkt = bytes(buf[i:i + PKT_LEN])
                if crc8(pkt[:46]) == pkt[46]:
                    self._on_packet(pkt)
                    i += PKT_LEN
                    continue
                self.crc_bad += 1
            i += 1
        return buf[i:]

    def _on_packet(self, pkt):
        self.packets += 1
        speed, start = struct.unpack_from('<HH', pkt, 2)
        end = struct.unpack_from('<H', pkt, 42)[0]
        start, end = start / 100.0, end / 100.0
        step = ((end - start) % 360.0) / (POINTS_PER_PKT - 1)
        vals = _POINTS.unpack_from(pkt, 6)
        self._spd.append(speed)
        for k in range(POINTS_PER_PKT):
            a = (start + step * k) % 360.0
            if self._last_angle is not None and a < self._last_angle - 180.0:
                self._emit()
            self._last_angle = a
            self._a.append(a)
            self._d.append(vals[2 * k])
            self._i.append(vals[2 * k + 1])

    def _emit(self):
        if len(self._a) > 100:
            rev = Revolution(time.time(), np.asarray(self._a, np.float32), np.asarray(self._d, np.float32),
                             np.asarray(self._i, np.uint8), float(np.median(self._spd)) / 360.0)
            with self.lock:
                self.revs.append(rev)
            self.rev_count += 1
        self._a, self._d, self._i, self._spd = [], [], [], []
