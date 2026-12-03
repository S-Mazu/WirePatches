"""Motion Bridge engine: sensors -> room map -> foreground -> field -> Spout texture.

Threads:
- One LidarReader per sensor connection (a USB socket, connections.py) finds the sensor model and
  collects revolutions (lidar.py).
- The Engine thread (this module) takes the newest revolution of every position, builds
  the foreground, the objects and the field (10 Hz, with the sensor), renders the field
  texture at FRAME_HZ and sends it over Spout (spout_out.py), and keeps a snapshot for
  the window.
- The window thread (ui) reads `snapshot()` and the room, and changes the room only
  through `edit()`; settings through `set()` and `reset()`; measurements through
  `request()` and `cancel()`.

`lock` guards the room, the readers, the field and the snapshot. Settings are plain values
that are replaced, not mutated, so reading them needs no lock.
"""
import copy
import logging
import math
import os
import shutil
import threading
import time

import numpy as np

import align
import connections
import drift
import localize
from calibration import Calibration
from field import Field
from performance import Performance
from quality import Quality
from room import Room, create_default
from roommap import RoomMap
from scene import MIN_MM, blobs, foreground, merge, to_xy
from settings import DEFAULT_PORT, Settings
from spout_check import SpoutCheck
from spout_out import SpoutOut
from lidar import LidarReader
from visibility import field_visibility, reach

log = logging.getLogger(__name__)

TICK_S = 0.1                 # without sensor data (simulation only) the field is still measured at 10 Hz
FRAME_HZ = 30.0              # texture frames per second; motion fades between measurements
STALE_S = 0.5                # a revolution older than this is not used
HEAL_S = 2.0                 # sending or the check failing this long: the sender is recreated
HEAL_GAP_S = 5.0             # at most one recreation per this time
STOP_S = 1.0                 # no frame for this long: the output counts as stopped
SAVE_DELAY_S = 1.0           # the room is written at most once per second while it is edited
MOVED_MM, MOVED_DEG = 30.0, 0.5  # an alignment that changes less leaves the position as it is (the scans' 0.5 deg bins)
UNDO_STEPS = 50              # shape edits that can be undone


class Engine(threading.Thread):
    def __init__(self, folder: str, overrides: dict | None = None):
        super().__init__(daemon=True)
        self.folder = folder
        self.rooms_dir = os.path.join(folder, 'rooms')
        overrides = dict(overrides or {})
        port_override = overrides.pop('port', None)
        self.s = Settings(os.path.join(folder, 'settings.json'), overrides)
        self.lock = threading.RLock()
        self.readers: dict = {}             # connection -> LidarReader
        self._dirty_t = None                # time of the first unsaved room edit
        self._undo: list = []               # shapes before each edit, or ('pose', sid, x, y, rot); newest last
        self._align = None                  # running alignment: {'sids', 'progress', 'cancel'}
        self._align_thread = None
        self.align_info = {}                # sid -> (text, level) of its last alignment, for the window
        self._port_override = None          # (position, saved connection) while --port is in effect
        self._model_warned = set()          # (position, model) a mismatch was reported for
        self.room_map = None                # the map of the venue from all measurements (roommap.py)
        self._map_key = None                # the measurements and places the map was made from
        self._map_due = False               # the setup changed: the map is checked in the next loop
        if not Room.names(self.rooms_dir):
            create_default(self.rooms_dir, self.s.raw, os.path.join(folder, 'background.npy'))
        names = Room.names(self.rooms_dir)
        self.room: Room = None
        self.load_room(self.s['room'] if self.s['room'] in names else names[0])
        if port_override:
            live = self.live_station() or self.room.stations[0]
            self._port_override = (live.sid, live.port)
            live.port = connections.of_device(port_override)    # this run only, see save_room
            self.sync_readers()
        self.field = Field()
        self.quality = Quality(os.path.join(folder, 'logs'))
        self.quality.set_logging(self.s['log_quality'])
        self.spout = None                   # created in run(): Spout wants one thread
        self.counter = 0                    # frame counter in the texture, 0..255
        self.last_tex = None                # the texture of the last frame (RGBA uint8, row 0 on the base line)
        self.frame_rate = 0.0               # frames really sent per second, measured
        self._frames, self._frames_t = 0, time.time()
        self.last_frame_t = None            # time of the last texture frame the engine made
        self.check = None                   # SpoutCheck: reads the sender like Arena does
        self.loop_errors = 0
        self.performance = Performance()  # the running performance and the summary of the last one
        self.drift = drift.Watch()          # sensors moved since their empty room was measured
        self.moves = {}                     # sid -> moves noticed since the start (for the performance summary)
        self.auto_corrections = {}          # sid -> moves corrected by Auto-correct since the start
        self.lost_count = {}                # sid -> times it was lost since the start
        self._healed_t = 0.0
        self._minute_t, self._minute_frames = time.time(), 0   # the minute line in the log
        self._minute_revs = {}      # connection: revolutions counted at the last minute line
        self.cal = Calibration(lambda: self.s['countdown_s'], self.notify, self._learned)
        self.sim: list = []                 # simulated objects, [x_mm, y_mm] in the map
        self.running = True
        self.message = ('', 'info', 0.0)
        self.snap: dict | None = None

    # ------------------------------------------------ settings
    def set(self, key: str, value) -> None:
        self.s.set(key, value)
        if key == 'log_quality':
            self.quality.set_logging(bool(value))

    def reset(self, keys) -> None:
        self.s.reset(keys)

    def notify(self, text: str, level: str = 'info') -> None:
        self.message = (text, level, time.time())

    # ------------------------------------------------ room
    def load_room(self, name: str) -> None:
        with self.lock:
            self.flush_room()
            self._port_override = None
            self.room = Room.load(os.path.join(self.rooms_dir, name))
            self._undo = []
            self._model_warned = set()
            self._upgrade_ports()
            self.sync_readers()
            self.room_map = RoomMap.load(self._map_path())
            self._map_key = self._layout_key() if self.room_map is not None else None
            self._map_due = self.room_map is None
        self.s.set('room', name)
        log.info('room %s loaded', name)

    # ------------------------------------------------ the room map (roommap.py)
    def _map_path(self):
        return os.path.join(self.room.folder, 'map.npz')

    def _layout_key(self):
        """The measurements and places of the positions: the map is made again when they change."""
        return tuple((s.sid, round(s.x, 1), round(s.y, 1), round(s.rot, 3), s.flip,
                      s.bg.learned_at if s.bg is not None and s.bg.ok else None) for s in self.room.stations)

    def update_map(self, force=False) -> None:
        """Makes the room map from the measured positions where they stand, if they changed (or force).
        Called after measuring, aligning and changes of the setup; never from a performance, where the map
        stays as it is."""
        with self.lock:
            key = self._layout_key()
            if not force and key == self._map_key:
                return
            m = RoomMap.build(self.room.stations)
            self.room_map, self._map_key = m, key
            path = self._map_path()
        if m is None:
            if os.path.exists(path):
                os.remove(path)
            return
        m.save(path)
        log.info('room map made: %d x %d cells of %.0f mm, %d occupied, %.0f %% known', m.shape[1], m.shape[0],
                 m.cell, int((m.state == 2).sum()), m.coverage() * 100)

    def delete_room(self, name: str) -> bool:
        """Deletes a room with its scans. The current one is replaced by another room (or a new 'Default'
        that takes over the sensors). False if there is no such room."""
        if name not in Room.names(self.rooms_dir):
            return False
        current = name == self.room.name
        if current:
            others = [n for n in Room.names(self.rooms_dir) if n != name]
            if others:
                self.load_room(others[0])
            else:
                self.new_room('Default' if name != 'Default' else 'Room')
        with self.lock:
            shutil.rmtree(os.path.join(self.rooms_dir, name), ignore_errors=True)
        log.info('room %s deleted', name)
        return True

    def reset_room(self) -> None:
        """Starts the room over: one position per sensor at the origin, nothing learned, no area, base line,
        exclusions, barriers, circles or reference. Only which sensor is plugged in where is kept."""
        with self.lock:
            r = self.room
            sensors = [(s.port, s.model) for s in r.stations if s.port]
            for s in r.stations:
                path = r.scan_path(s.sid)
                if os.path.exists(path):
                    os.remove(path)
            r.stations = []
            prev = None
            for port, model in sensors:
                prev = r.add_station(near=prev, port=port)
                prev.model = model
            if not r.stations:
                r.add_station()
            r.area, r.base, r.exclusions, r.barriers, r.ref = None, None, [], [], None
            r.hints, r.primary = [], None
            self._undo = []
            self.align_info = {}
            self.save_room()
            self.sync_readers()
            self._map_due = True
        log.info('room %s reset: %d positions', self.room.name, len(self.room.stations))
        self.notify('Room reset. Next: Measure room (step 3), then set it up (step 4).', 'ok')

    def new_room(self, name: str) -> bool:
        """A new room with one position per sensor of the current room (or one position at the origin);
        the sensors move into it."""
        name = Room.safe_name(name)
        if not name or name in Room.names(self.rooms_dir):
            return False
        sensors = [(s.port, s.model) for s in self.room.stations if s.port] or [(DEFAULT_PORT, '')]
        room = Room(os.path.join(self.rooms_dir, name), name)
        prev = None
        for port, model in sensors:
            prev = room.add_station(near=prev, port=port)
            prev.model = model
        room.save()
        self.load_room(name)
        return True

    def edit(self, fn, undo=False):
        """Runs fn(room) under the lock, schedules the room to be written, returns fn's result.
        undo: the shapes before the edit go onto the undo stack if the edit changed them."""
        with self.lock:
            before = self.shapes() if undo else None
            result = fn(self.room)
            if undo:
                self.push_undo(before)
            self.room_changed()
            self._map_due = True
        return result

    # ------------------------------------------------ undo of shape edits
    def shapes(self):
        """The drawn shapes of the room: area, base line, exclusions, barriers, reference marker, sensor circles."""
        r = self.room
        return copy.deepcopy((r.area, r.base, r.exclusions, r.barriers, r.ref, r.hints))

    def push_undo(self, before) -> None:
        """Keeps `before` for Undo if the shapes differ from it now."""
        with self.lock:
            if before is not None and before != self.shapes() and not (self._undo and self._undo[-1] == before):
                self._undo.append(before)
                del self._undo[:-UNDO_STEPS]

    def undo(self) -> bool:
        """Puts the shapes back to before the last change; False if there is nothing to undo."""
        with self.lock:
            if not self._undo:
                return False
            r = self.room
            entry = self._undo.pop()
            if entry[0] == 'pose':
                st = r.station(entry[1])
                if st:
                    st.x, st.y, st.rot = entry[2:]
            else:
                r.area, r.base, r.exclusions, r.barriers, r.ref, r.hints = entry
            self.room_changed()
        return True

    def save_room(self) -> None:
        """Writes the room; a port given on the command line is not written."""
        with self.lock:
            ov = self._port_override
            st = self.room.station(ov[0]) if ov else None
            if st is None:
                self.room.save()
                return
            cur, st.port = st.port, ov[1]
            try:
                self.room.save()
            finally:
                st.port = cur

    def room_changed(self) -> None:
        """Called after every edit; the room is written at most once per second."""
        if self._dirty_t is None:
            self._dirty_t = time.time()

    def flush_room(self) -> None:
        if self._dirty_t is not None and self.room is not None:
            self._dirty_t = None
            with self.lock:
                self.save_room()

    def _upgrade_ports(self) -> None:
        """Rooms from before 2026-12-01 hold a COM number: it becomes the USB socket that port has now."""
        changed = False
        for st in self.room.stations:
            if st.port and not st.port.startswith(connections.USB):
                conn = connections.of_device(st.port)
                if conn != st.port:
                    log.info('position %s: %s is now held as %s', st.sid, st.port, conn)
                    st.port, changed = conn, True
        if changed:
            self.save_room()

    def check_models(self, pairs) -> None:
        """Each position remembers the model of its sensor; a different model at its connection means
        the sensors were swapped between USB sockets. Reported once, not corrected."""
        for st, rd in pairs:
            if rd is None or not rd.model:
                continue
            if not st.model:
                with self.lock:
                    st.model = rd.model
                    self.room_changed()
            elif st.model != rd.model and (st.sid, rd.model) not in self._model_warned:
                self._model_warned.add((st.sid, rd.model))
                text = (f'Position {st.sid} expects a {st.model} but {connections.describe(st.port, rd.device)} '
                        f'delivers a {rd.model}: were the sensors plugged into other USB sockets?')
                log.warning(text)
                self.notify(text, 'warn')

    def live_station(self):
        return next((s for s in self.room.stations if s.port), None)

    def sync_readers(self) -> None:
        """One reader per port that a position holds."""
        with self.lock:
            want = {s.port for s in self.room.stations if s.port}
            for port in list(self.readers):
                if port not in want:
                    self.readers.pop(port).stop()
                    log.info('reader on %s stopped', port)
            for port in want:
                if port not in self.readers:
                    rd = LidarReader(port)
                    rd.start()
                    self.readers[port] = rd
                    log.info('reader on %s started', port)

    @property
    def reader(self):
        """Reader of the first position with a sensor (status display, quality)."""
        st = self.live_station()
        return self.readers.get(st.port) if st else None

    def reader_of(self, sid):
        """Reader of a position, or None."""
        st = self.room.station(sid) if sid else None
        return self.readers.get(st.port) if st and st.port else None

    def set_port(self, sid, port) -> None:
        """Assigns a serial port to a position, held as its connection (the USB socket); another
        position holding it gives it up. The position learns the model again from the sensor."""
        port = connections.of_device(port) if port else None
        with self.lock:
            self._port_override = None
            for s in self.room.stations:
                if s.port == port or s.sid == sid:
                    s.port = None
            st = self.room.station(sid)
            if st:
                st.port, st.model = port or None, ''
            self.save_room()
            self.sync_readers()

    def assign_sensors(self, found):
        """Gives every sensor found that no position holds a position of its own (Detect sensors).

        found: (port name, model) per sensor. A free sensor goes to the first position that has neither a
        sensor nor a learned empty room (a new room's position, or one whose sensor was taken away before
        it learned); otherwise a new position is made next to the last one. Positions that only keep the
        scan of an earlier place are never given a sensor here: they are where a sensor stood, not where
        one stands. Returns [(position, connection, new position?)] for the sensors assigned.
        """
        done = []
        with self.lock:
            self._port_override = None
            for device, model in found:
                conn = connections.of_device(device)
                if any(s.port == conn for s in self.room.stations):
                    continue
                st = next((s for s in self.room.stations
                           if not s.port and (s.bg is None or not s.bg.ok)), None)
                new = st is None
                if new:
                    st = self.room.add_station(near=self.room.stations[-1] if self.room.stations else None)
                st.port, st.model = conn, model or ''
                done.append((st.sid, conn, new))
                log.info('sensor %s on %s assigned to position %s%s', model or '?', conn, st.sid,
                         ' (new)' if new else '')
            if done:
                self.save_room()
                self.sync_readers()
        return done

    def add_position(self, from_sid):
        """The sensor was moved: a new position takes over its port, then learns the room there."""
        with self.lock:
            self._port_override = None      # moving the sensor makes its port part of the room
            src = self.room.station(from_sid)
            port, model = (src.port, src.model) if src else (None, '')
            if src:
                src.port, src.model = None, ''
            st = self.room.add_station(near=src, port=port)
            st.model = model
            self.save_room()
            self.sync_readers()
        return st

    def remove_position(self, sid) -> bool:
        with self.lock:
            self._port_override = None
            if len(self.room.stations) <= 1:
                return False
            st = self.room.station(sid)
            port, model = (st.port, st.model) if st else (None, '')
            self.room.remove_station(sid)
            if port and not self.live_station():
                self.room.stations[-1].port, self.room.stations[-1].model = port, model
            self.save_room()
            self.sync_readers()
        return True

    # ------------------------------------------------ guided measurements
    def request(self, kind: str, sids=None) -> bool:
        """kind: 'background' (learn the empty room at the positions sids, default: every position with a
        sensor, all at once). Starts the countdown; False if no position has a sensor."""
        with self.lock:
            if sids is None:
                sids = [s.sid for s in self.room.stations if s.port]
            if not sids:
                self.notify('No position has a sensor: Detect sensors (step 1) first.', 'error')
                return False
            self.cal.request(kind, sids)
        return True

    def _learned(self, sids) -> None:
        """After the empty room was learned at sids: save, and align them when there is something to align
        them to (align_positions keeps a placement that already fits)."""
        self.save_room()
        self._map_due = True
        if sum(1 for s in self.room.stations if s.bg is not None and s.bg.ok) >= 2:
            self.align_positions(sids)

    def cancel(self) -> None:
        with self.lock:
            self.cal.cancel()
            if self._align:
                self._align['cancel'] = True

    def task_state(self):
        """(text, progress 0..1) for the window, or None."""
        task = self._align
        if task:
            return f'Aligning {", ".join(task["sids"])} with the other positions', task['progress']
        return self.cal.state(self.room, self.reader_of)

    # ------------------------------------------------ automatic alignment
    def align_positions(self, sids, wait=False) -> bool:
        """Places the positions sids, one after the other, by matching each one's empty-room scan against
        the scans of the positions already placed (align.py), in the background. The primary position
        (room.primary_sid) is the reference and never moves; if it has no scan, the first of sids is.
        False if it cannot start; the result comes as a message."""
        with self.lock:
            if self._align:
                return False
            ok = {s.sid for s in self.room.stations if s.bg is not None and s.bg.ok}
            todo = [sid for sid in sids if sid in ok]
            if not todo:
                self.notify('Measure the room first (step 3).', 'error')
                return False
            primary = self.room.primary_sid()
            ref = primary if primary in ok else todo[0]
            todo = [sid for sid in todo if sid != ref]
            if not todo:
                text = (f'{ref} is the reference: the others are aligned to it.' if ref == primary else
                        'No other position has learned the empty room yet: there is nothing to align to.')
                self.notify(text, 'error')
                return False
            task = self._align = {'sids': todo, 'progress': 0.0, 'cancel': False, 'used': set()}
            self._align_thread = threading.Thread(target=self._run_align, args=(task,), daemon=True)
            self._align_thread.start()
        if wait:
            self._align_thread.join()
        return True

    def align_position(self, sid, wait=False) -> bool:
        return self.align_positions([sid], wait)

    def _regions(self, sid, used):
        """Circles to search position sid in: its own circle if one is assigned to it, else every circle not
        assigned yet (the best one wins), else [None] (anywhere)."""
        hints = self.room.hints
        own = [i for i, h in enumerate(hints) if h.get('sid') == sid]
        if own:
            return own
        free = [i for i, h in enumerate(hints) if not h.get('sid') and i not in used]
        return free or [None]

    def _align_one(self, task, i, sid):
        """Aligns one position of the task. Returns (text for the message, level), or (None, None)."""
        with self.lock:
            st = self.room.station(sid)
            later = set(task['sids'][i + 1:])
            others = [o for o in self.room.stations if o is not st and o.sid not in later
                      and o.bg is not None and o.bg.ok]
            if st is None or not others:
                return None, None
            sx, sy = st.bg.xy()
            moving = np.stack([-sx if st.flip else sx, sy], 1)
            fixed = []                      # each placed scan in the map, without its close range
            for o in others:
                f = align.far(np.stack(o.bg.xy(), 1))
                fixed.append(np.stack(o.to_map(f[:, 0], f[:, 1]), 1))
            guess = (st.rot, st.x, st.y)
            regions = self._regions(sid, task['used'])
            circles = [(i_h, (h['x'], h['y'], h['r'])) for i_h, h in ((i_h, self.room.hints[i_h]) for i_h in regions
                                                                    if i_h is not None)] or [(None, None)]
        n = len(task['sids'])
        best, best_hint = None, None
        for k, (i_h, region) in enumerate(circles):
            try:
                res = align.align(moving, fixed, guess=guess, region=region, cancelled=lambda: task['cancel'],
                                  progress=lambda f: task.__setitem__('progress', (i + (k + f) / len(circles)) / n))
            except Exception:
                log.exception('alignment of %s failed', sid)
                res = None
            if res is not None and (best is None or res.fit > best.fit):
                best, best_hint = res, i_h
        res = best
        names = ', '.join(o.sid for o in others)
        with self.lock:
            st = self.room.station(sid)
            if task['cancel'] or st is None:
                return None, None
            where = ' inside its circle' if circles[0][0] is not None else ''
            if res is None or not res.ok:
                log.info('alignment of %s failed%s (%s)', sid, where, f'{res.fit:.2f} fit' if res else 'no placement')
                self.align_info[sid] = ('not aligned: its walls match none of the others', 'error')
                return (f'{sid}: no placement{where} where its walls lie on those of {names}. Check the circle, '
                        'learn the empty room again with the room clear, or align it by hand.'), 'error'
            if best_hint is not None:
                self.room.hints[best_hint]['sid'] = sid
                task['used'].add(best_hint)
            turned = abs((res.rot - st.rot + 180) % 360 - 180)
            moved = math.hypot(res.x - st.x, res.y - st.y) > MOVED_MM or turned > MOVED_DEG
            if moved:
                self._undo.append(('pose', st.sid, st.x, st.y, st.rot))
                del self._undo[:-UNDO_STEPS]
                st.x, st.y, st.rot = res.x, res.y, res.rot
                task['moved'] = True
            self.room_changed()
            log.info('position %s aligned to %s%s: x %.0f, y %.0f, rotation %.2f, %.0f %% of its view shared, '
                     'shared walls %.1f mm apart%s%s', sid, names, where, res.x, res.y, res.rot, res.shared * 100,
                     res.offset_mm, ', ambiguous' if res.ambiguous else '', '' if moved else ', unchanged')
            what = 'aligned' if moved else 'already aligned'
            self.align_info[sid] = (f'aligned, {res.shared * 100:.0f} % of its view shared, walls {res.offset_mm / 10:.1f} cm '
                                    'apart' + (' (check: the room is very regular)' if res.ambiguous else ''),
                                    'warn' if res.ambiguous else 'ok')
            quality = (f'{res.shared * 100:.0f} % of its view lies on walls {names} sees too, '
                       f'{res.offset_mm / 10:.1f} cm apart')
            if res.ambiguous:
                return (f'{sid} {what} ({quality}), but another placement fits almost as well (a very regular '
                        'room): check that the walls match, or draw a circle where it stands.'), 'warn'
            return f'{sid} {what}: {quality}.', 'ok'

    def _run_align(self, task):
        texts, levels = [], []
        for i, sid in enumerate(task['sids']):
            text, level = self._align_one(task, i, sid)
            if text:
                texts.append(text)
                levels.append(level)
        with self.lock:
            self._align = None
            self._map_due = True
            if task['cancel']:
                self.notify('Alignment cancelled.', 'info')
                return
            level = 'error' if 'error' in levels else ('warn' if 'warn' in levels else 'ok')
            self.notify(' '.join(texts) + (' Ctrl+Z undoes it.' if task.get('moved') else ''), level)

    # ------------------------------------------------ moved sensors (drift.py)
    def _watch_drift(self) -> None:
        """Checks every sensor now and then for a move, in its own thread (a check takes up to a second)."""
        while self.running:
            try:
                self._drift_once(time.time())
            except Exception:
                log.exception('moved-sensor check failed')
            time.sleep(0.5)

    def _drift_once(self, now) -> None:
        if self.cal.task or self._align:
            return                                  # measuring or aligning: the scans are about to change
        with self.lock:
            m = self.room_map
            todo = [(st.sid, st.bg, self.readers.get(st.port), copy.copy(st)) for st in self.room.stations
                    if st.port and st.bg is not None and st.bg.ok and self.drift.due(st.sid, now)]
        for sid, bg, rd, pose in todo:
            if rd is None or not rd.connected:
                continue
            revs = rd.latest(drift.LIVE_REVS)
            live = drift.live_points(revs)
            if revs and drift.covered(revs, live):
                est = drift.BLIND                   # turns arrive, but it sees (almost) nothing: covered, on its nose
            else:
                # with a room map the sensor is located in it (any turn, a push up to 1 m); else against its own
                # measurement (up to about 25 degrees)
                est = localize.estimate(m, live, pose) if m is not None else drift.estimate(live, bg)
            with self.lock:
                st = self.room.station(sid)
                if st is None or st.bg is not bg or (st.x, st.y, st.rot) != (pose.x, pose.y, pose.rot):
                    self.drift.forget(sid)          # measured or moved meanwhile: this check is void
                    continue
                was_lost = sid in self.drift.lost
                if self.drift.update(sid, est, now):
                    self.moves[sid] = self.moves.get(sid, 0) + 1
                    text = drift.describe(*est[:3])
                    log.warning('sensor %s moved: %s (%.0f %% of its live view fits after correcting, %.0f %% '
                                'as it stands)', sid, text, est[3] * 100, est[4] * 100)
                    if not self.s['auto_correct']:
                        self.notify(f'Sensor {sid} was moved: {text}. Correct it in the status at the top.', 'warn')
                if sid in self.drift.lost and not was_lost:
                    self.lost_count[sid] = self.lost_count.get(sid, 0) + 1
                    log.warning('sensor %s lost: its view fits the room nowhere (%.0f %%); left out of the field',
                                sid, max(est[3], est[4]) * 100)
                    self.notify(f'Sensor {sid} lost: its view fits the room nowhere (fallen, laid down, covered?). '
                                'It is left out until it fits again.', 'error')
                elif was_lost and sid not in self.drift.lost:
                    log.info('sensor %s fits the room again', sid)
                    self.notify(f'Sensor {sid} fits the room again.', 'ok')
            if self.s['auto_correct'] and self.drift.sure(sid):
                self.correct_sensor(sid, auto=True)

    def correct_sensor(self, sid, auto=False) -> bool:
        """Follows a moved sensor: its position and its measurement turn and shift with it. auto: done by
        Auto-correct, not by a click."""
        with self.lock:
            est = self.drift.moved.get(sid)
            st = self.room.station(sid)
            if est is None or st is None or st.bg is None:
                return False
            rot, x, y = est[:3]
            st.x, st.y, st.rot = drift.moved_pose(st, rot, x, y)
            st.bg.dist, st.bg.noise = drift.moved_background(st.bg, rot, x, y)
            st.bg._edges = None
            st.bg.save()
            self.drift.forget(sid)
            self.room_changed()
            if auto:
                self.auto_corrections[sid] = self.auto_corrections.get(sid, 0) + 1
        log.info('sensor %s corrected%s: %s; position now x %.0f, y %.0f, rotation %.2f', sid,
                 ' automatically' if auto else '', drift.describe(rot, x, y), st.x, st.y, st.rot)
        self.notify(f'Sensor {sid} {"was moved and corrected automatically" if auto else "corrected"} '
                    f'({drift.describe(rot, x, y)}).', 'warn' if auto else 'ok')
        return True

    def start_performance(self):
        """Checks what a performance needs and starts counting. Returns the check list [(level, text)]."""
        return self.performance.start(self)

    def stop_performance(self):
        """Ends the performance. Returns the summary [(level, text)]."""
        return self.performance.stop(self)

    def set_primary(self, sid) -> None:
        """The position the others are aligned to."""
        with self.lock:
            self.room.primary = sid
            self.room_changed()

    # ------------------------------------------------ main loop
    def run(self) -> None:
        self.spout = SpoutOut()
        self.check = SpoutCheck(self.spout.name)
        self.check.start()
        threading.Thread(target=self._watch_drift, daemon=True).start()     # moved sensors, see drift.py
        self._loop_state = {'seen': {}, 'last_tick': 0.0, 'last_frame': 0.0}
        while self.running:
            try:
                self._loop_once()
            except Exception:                   # a failure here must never stop the output silently
                self.loop_errors += 1
                log.exception('engine loop failed (%d so far)', self.loop_errors)
                time.sleep(0.1)
        self.check.stop()
        if self.performance.running:            # the window was closed during a performance: keep its summary
            self.stop_performance()
        self.spout.close()
        self.flush_room()
        for rd in self.readers.values():
            rd.stop()
        self.quality.set_logging(False)

    def _loop_once(self) -> None:
        """One pass of the main loop: read the sensors, measure, send a frame when due, watch the output."""
        st_ = self._loop_state
        seen = st_['seen']
        frame_s = 1.0 / FRAME_HZ
        now = time.time()
        if self._dirty_t is not None and now - self._dirty_t > SAVE_DELAY_S:
            self.flush_room()
        if self._map_due and not self.performance.running and not self._align and not self.cal.task:
            self._map_due = False
            self.update_map()
        with self.lock:
            pairs = [(st, self.readers.get(st.port)) for st in self.room.stations if st.port]
            primary = self.reader
        self.check_models(pairs)
        new, revs = False, {}
        for st, rd in pairs:
            if rd is None:
                continue
            c = rd.rev_count
            if c != seen.get(rd.port):
                n = max(1, min(c - seen.get(rd.port, c - 1), 50))
                seen[rd.port] = c
                new = True
                if rd is primary:
                    n_objects = len(self.snap['objects']) if self.snap else 0
                    for rev in rd.latest(n):
                        self.quality.add(rev, n_objects, rd.crc_bad)
            latest = rd.latest(1)
            if latest and now - latest[0].t < STALE_S and st.sid not in self.drift.lost:
                revs[st.sid] = latest[0]                # a lost sensor sees nonsense: left out of the field
        if new or (now - st_['last_tick'] >= TICK_S and (self.sim or not revs)):
            self.process(revs)
            st_['last_tick'] = now
        if now - st_['last_frame'] >= frame_s:
            self.frame(now)
            st_['last_frame'] = now
            self.watch(now)
            self.performance.tick(self, now)
        else:
            time.sleep(0.002)

    def watch(self, now: float) -> None:
        """Self-healing and the minute log: recreate the sender when sending or the check has failed for
        HEAL_S, at most every HEAL_GAP_S; one line per minute with what went out."""
        sp, ck = self.spout, self.check
        send_bad = sp.sending is False or (sp.last_ok_t is not None and now - sp.last_ok_t > HEAL_S)
        check_bad = ck is not None and ck.bad_for(now) > HEAL_S
        if (send_bad or check_bad) and now - self._healed_t > HEAL_GAP_S and sp.available:
            log.warning('output not reaching receivers (send %s, check %s for %.1f s): recreating the sender',
                        'failing' if send_bad else 'ok', ck.state if ck else '-', ck.bad_for(now) if ck else 0.0)
            self._healed_t = now
            sp.recreate()
        if now - self._minute_t >= 60.0:
            frames = sp.frames - self._minute_frames
            with self.lock:
                pairs = [(st, self.readers.get(st.port)) for st in self.room.stations if st.port]
            sensors = []
            for st, rd in pairs:
                n = rd.rev_count if rd else 0
                state = 'connected' if rd and rd.connected else 'not connected'
                sensors.append(f'{st.sid} {n - self._minute_revs.get(st.port, n if rd is None else 0)} '
                               f'revolutions ({state})')
                self._minute_revs[st.port] = n
            log.info('minute: %d frames sent (%.1f/s), check %s, sensor %s, %d recreations, %d loop errors',
                     frames, frames / (now - self._minute_t), ck.state if ck else '-',
                     ', '.join(sensors) or 'none', sp.recreations, self.loop_errors)
            self._minute_t, self._minute_frames = now, sp.frames

    def stop(self) -> None:
        self.running = False

    def process(self, revs: dict) -> None:
        """One measurement: the newest revolution per position -> foreground, objects, field."""
        s = self.s
        t = max((r.t for r in revs.values()), default=time.time())
        views, found, reaches = {}, [], {}
        with self.lock:
            room = self.room
            for sid, rev in revs.items():
                st = room.station(sid)
                if st is None:
                    continue
                fg = foreground(rev, st.bg, s['tol_mm'])
                mx, my = st.to_map(*to_xy(rev.angle, rev.dist))
                keep = room.keep_points(st, rev.angle, mx, my)
                for b in blobs(rev, fg & keep, s['gap_mm'], int(s['min_pts'])):
                    b['x'], b['y'] = st.to_map(b['x'], b['y'])
                    found.append(b)
                seen_r = reach(st, rev.angle, rev.dist, room.barriers)
                reaches[sid] = seen_r
                views[sid] = {'mx': mx, 'my': my, 'valid': rev.dist >= MIN_MM, 'fg': fg, 'keep': keep,
                              'dist': rev.dist, 'reach': seen_r}
            objects = merge(found, s['merge_mm'])              # foreground objects: blobs merged, plus simulated ones
            sim = [{'x': float(x), 'y': float(y), 'n': 50, 'sim': True} for x, y in self.sim]
            sim = [o for o in sim if room.counts([o['x']], [o['y']])[0]]
            objects += sim
            self.field.configure_for(room, s['cell_mm'])
            self.field.update(room, list(views.values()), [[o['x'], o['y']] for o in sim], t,
                              s['field_fade_s'], s['field_threshold'])
            self.field.vis = field_visibility(room, reaches, self.field.grid, self.field.cols, self.field.rows)
            self.cal.step(room, self.reader_of, objects)
            self.snap = {
                'views': views, 'objects': objects, 't': t,
                'occ': self.field.occ.copy(), 'motion': self.field.motion.copy(), 'vis': self.field.vis.copy(),
                'grid': self.field.grid, 'band': self.field.band,
            }

    def frame(self, now: float) -> None:
        """One texture frame: motion fades, the counter advances, the image goes out over Spout."""
        with self.lock:
            self.field.configure_for(self.room, self.s['cell_mm'])
            self.field.decay(now, self.s['field_fade_s'])
            tex = self.field.texture(self.counter)
        self.last_tex = tex                 # the window shows it as the preview of what is sent
        self.counter = (self.counter + 1) % 256
        self.spout.send(tex)
        self.last_frame_t = now
        if now - self._frames_t >= 1.0:              # frames that were really sent
            self.frame_rate = (self.spout.frames - self._frames) / (now - self._frames_t)
            self._frames, self._frames_t = self.spout.frames, now

    # ------------------------------------------------ for the user interface
    def snapshot(self):
        with self.lock:
            return self.snap

    def output_status(self):
        """(ok, text) for the status line: what leaves the bridge."""
        sp, ck = self.spout, self.check
        now = time.time()
        if sp is None or self.last_frame_t is None:
            return False, 'Output: starting'
        if now - self.last_frame_t > STOP_S:
            return False, f'Output STOPPED: no frame for {now - self.last_frame_t:.0f} s (see logs/bridge.log)'
        if not sp.sending:
            return False, f'Output: {sp.status}; nothing is sent'
        if sp.last_ok_t is None or now - sp.last_ok_t > STOP_S:
            return False, 'Output STOPPED: frames are made but not sent (see logs/bridge.log)'
        heal = f', sender recreated {sp.recreations}x' if sp.recreations else ''
        if ck is not None and ck.state in ('stalled', 'unreadable'):
            return False, (f'Output NOT READABLE for {ck.bad_for(now):.0f} s: Arena would see '
                           f'{"a frozen" if ck.state == "stalled" else "no"} picture{heal}')
        check = {'ok': 'checked', 'starting': 'check starting'}.get(ck.state if ck else '', 'not checked')
        return True, f'Output: {sp.status}, {self.frame_rate:.0f} frames/s, {check}{heal}'
