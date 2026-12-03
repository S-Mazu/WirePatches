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
import lidar
import localize
import revwatch
from calibration import Calibration
from field import Field
from performance import Performance
from quality import Quality
from room import Room, create_default
from roommap import RoomMap
from scene import blobs, foreground, merge, to_xy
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
        self.drift = drift.Watch()          # each sensor's ring buffer, how it is followed, lost sensors
        self._to_follow = {}                # sid -> newest accepted revolution, not yet placed in the map
        self._fresh = {}                    # sid -> its newest revolution if it was accepted, else None
        self._search = None                 # the running search for a lost sensor: {'sid', 'cancel'}
        self._searched = {}                 # sid -> what was searched last (not searched again unchanged)
        self._lost_t = {}                   # sid -> when it was lost
        self._expected_t = {}               # sid -> when its empty room was last read from the map
        self.moves = {}                     # sid -> moves reported since the start (for the performance summary)
        self.auto_corrections = {}          # sid -> moves corrected by Auto-correct since the start
        self.lost_count = {}                # sid -> times it was lost since the start
        self.lost_s = {}                    # sid -> seconds it was lost since the start (ended spells)
        self.relocations = {}               # sid -> times it was found again by a search since the start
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
            self.drift = drift.Watch()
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
            self.drift = drift.Watch()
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
        """Writes the room; a port given on the command line is not written, and a sensor found elsewhere by a
        search keeps its measured place in the file (it belongs to the measured empty room on disk)."""
        with self.lock:
            ov = self._port_override
            st = self.room.station(ov[0]) if ov else None
            found = [(s, (s.x, s.y, s.rot)) for s in self.room.stations if s.kept is not None]
            cur = st.port if st is not None else None
            try:
                if st is not None:
                    st.port = ov[1]
                for s, _ in found:
                    s.x, s.y, s.rot = s.kept
                self.room.save()
            finally:
                if st is not None:
                    st.port = cur
                for s, pose in found:
                    s.x, s.y, s.rot = pose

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
            self.drift.forget(sid)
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
        for sid in sids:
            self.drift.forget(sid)                  # a new measurement: its ring buffer and follow start over
            st = self.room.station(sid)
            if st is not None:
                st.kept = None                      # measured where it stands now
                st.bg_from_map = False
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

    # ------------------------------------------------ following the sensors (revwatch.py, drift.py, localize.py)
    def sensor_state(self, sid):
        """'ok', 'dropping' (its last revolution was dropped), 'lost', 'searching' (lost, being looked for in
        the room map) or 'new' (no revolution judged yet)."""
        rw = self.drift.rev.get(sid)
        if sid in self.drift.confirming:
            return 'confirming'
        if sid in self.drift.lost:
            return 'searching' if self._search and self._search.get('sid') == sid else 'lost'
        if rw is None or rw.last_t is None:
            return 'new'
        return 'dropping' if rw.dropping else 'ok'

    def _judge(self, st, rd, n, now):
        """Takes the n newest revolutions of a sensor through its ring buffer. Returns its newest revolution
        when that was accepted and is fresh, else None (it stays out of the field)."""
        rw, fol = self.drift.of(st.sid)
        model = rd.model or st.model
        newest = None
        for rev in rd.latest(n):
            if rw.add(rev, st.near_mm, model):
                newest = rev
                self._to_follow[st.sid] = rev
            else:
                newest = None
        self._update_lost(st.sid, rw.lost or not fol.fits or st.sid in self.drift.confirming, now)
        latest = rd.latest(1)
        if newest is None or not latest or latest[0] is not newest or now - newest.t >= STALE_S:
            return None
        return None if st.sid in self.drift.lost else newest

    def _update_lost(self, sid, lost, now):
        was = sid in self.drift.lost
        if lost and not was:
            self.drift.lost.add(sid)
            self.lost_count[sid] = self.lost_count.get(sid, 0) + 1
            self._lost_t[sid] = now
            rw = self.drift.rev.get(sid)
            why = (f'{rw.last_share * 100:.0f} % of its view differs from the last {revwatch.BUFFER_S:.0f} s'
                   if rw is not None and rw.lost else 'its view no longer fits the room map where it stands')
            parts = ', '.join(f'{v} % {k}' for k, v in rw.last_breakdown.items()) if rw is not None else ''
            log.warning('sensor %s lost: %s; left out of the field%s', sid, why,
                        f' (last turn: {parts})' if rw is not None and rw.lost and parts else '')
            self.notify(f'Sensor {sid} lost ({why}): covered, fallen or carried away? Its data are left out until '
                        'it sees the room again.', 'error')
        elif not lost and was:
            self.drift.lost.discard(sid)
            self.lost_s[sid] = self.lost_s.get(sid, 0.0) + now - self._lost_t.pop(sid, now)
            log.info('sensor %s sees the room again', sid)
            self.notify(f'Sensor {sid} sees the room again.', 'ok')

    def _follow_loop(self) -> None:
        """Places each accepted revolution in the room map, in its own thread. Takes at most half of the time
        (it waits as long as it worked), so the field and the output never wait for it."""
        while self.running:
            t0 = time.perf_counter()
            try:
                self._follow_once(time.time())
            except Exception:
                log.exception('following the sensors failed')
            time.sleep(max(time.perf_counter() - t0, 0.01))

    def _follow_once(self, now) -> None:
        if self.cal.task or self._align:
            return                                  # measuring or aligning: the scans are about to change
        with self.lock:
            m = self.room_map
            todo = []
            for st in self.room.stations:
                rev = self._to_follow.pop(st.sid, None)
                rd = self.readers.get(st.port) if st.port else None
                if m is not None and rd is not None and st.bg is not None and st.bg.ok:
                    todo.append((copy.copy(st), rev, rd.model or st.model))
        for st, rev, model in todo:
            rw, fol = self.drift.of(st.sid)
            base = (st.x, st.y, st.rot)
            if fol.w_slow is None:                  # its normal fit: its empty-room measurement where it stands
                bx, by = st.bg.xy()
                bp = localize.thin(np.stack([bx, by], 1))
                fol.start(localize.score(m, bp, localize.sigma(bp, model), base, st.flip))
            confirming = self.drift.confirming.get(st.sid)
            if st.sid in self.drift.lost and confirming is None:
                self._maybe_search(st, model)
                continue
            if rev is None:
                continue
            if fol.est and getattr(fol, 'base', None) != base:
                fol.restart()                       # the position was changed by hand meanwhile
            fol.base = base
            pts = localize.thin(localize.points(rev, st.near_mm))
            if len(pts) < 3:
                continue
            pose, s = localize.track(m, pts, localize.sigma(pts, model), fol.pose or base, st.flip, model)
            fol.add(rev.t, localize.relative(st, pose), pose, s)
            if confirming is not None:
                self._confirm(st.sid, confirming, fol, rev.t, model)
                continue
            if fol.fits and st.sid not in self.drift.moved:     # only a well-placed sensor writes changes
                full = localize.points(rev, st.near_mm)
                q = localize.place(full, *pose, st.flip)
                fsig = localize.sigma(full, model)
                m.note(q[:, 0], q[:, 1], fsig, rev.t)                  # counted in the minute line
                sel = np.linspace(0, len(q) - 1, min(len(q), localize.MAX_POINTS)).astype(int)
                m.carve(pose[0], pose[1], q[sel, 0], q[sel, 1], fsig[sel])
                if st.bg_from_map and rev.t - self._expected_t.get(st.sid, 0.0) >= revwatch.BUFFER_S:
                    self._expected_t[st.sid] = rev.t        # found elsewhere: its empty room grows with what is seen
                    self._refresh_expected(st.sid, model)
            period = 1.0 / rev.hz if rev.hz > 0 else 1.0 / lidar.TURNS_HZ
            state, mv = fol.judge(model, period)
            if state == 'still' and st.sid in self.drift.moved:
                with self.lock:
                    self.drift.moved.pop(st.sid, None)  # put back by hand: the report goes away
                continue
            if mv is None:
                continue
            with self.lock:
                cur = self.room.station(st.sid)
                if cur is None or (cur.x, cur.y, cur.rot) != base:
                    continue
                new = st.sid not in self.drift.moved
                self.drift.moved[st.sid] = mv
            if self.s['auto_correct']:
                self.correct_sensor(st.sid, auto=True)
            elif new:
                self.moves[st.sid] = self.moves.get(st.sid, 0) + 1
                text = drift.describe(*mv)
                log.warning('sensor %s moved: %s', st.sid, text)
                self.notify(f'Sensor {st.sid} was moved: {text}. Correct it in the status at the top.', 'warn')

    def _maybe_search(self, st, model) -> None:
        """Looks for a lost sensor in the whole room map, in its own thread, once it sees something steady
        (revwatch candidate), and again only when what it sees changed."""
        rw, fol = self.drift.of(st.sid)
        revs = rw.candidate() if rw.lost else list(rw.buf)
        if not revs or self._search is not None:
            return
        key = (id(revs[0]), len(revs) if not rw.lost else 0)
        if self._searched.get(st.sid) == key:
            return
        pts = np.concatenate([localize.points(r, st.near_mm) for r in revs[-3:]])
        if len(pts) < 3:
            self._searched[st.sid] = key            # it sees nothing beyond its near field: still covered
            return
        task = self._search = {'sid': st.sid, 'cancel': False}

        def run():
            try:
                res = localize.search(self.room_map, pts, st.flip, model, lambda: task['cancel'] or not self.running)
                self._searched[st.sid] = key
                if res is not None and not task['cancel']:
                    pose, s, other = res
                    normal = s / max(fol.w_slow or s, 1e-9) * 100
                    if not fol.found(s):
                        log.info('sensor %s searched in the room map: best place fits %.0f %% of its normal fit, '
                                 'not found', st.sid, normal)
                    elif other > localize.RATIO * s:
                        log.info('sensor %s searched in the room map: best place fits %.0f %% of its normal fit, but '
                                 'another place fits %.0f %% as well: ambiguous, not found', st.sid, normal,
                                 other / s * 100)
                    else:
                        self.relocate(st.sid, pose, model, from_buffer=not rw.lost)
            except Exception:
                log.exception('search for sensor %s failed', st.sid)
            finally:
                self._search = None

        threading.Thread(target=run, daemon=True).start()

    def relocate(self, sid, pose, model, from_buffer=False) -> None:
        """The lost sensor sid was found at pose (map) by a search. Its position moves there so that it is
        followed from there, but it stays out of the field until the find is confirmed (_confirm)."""
        with self.lock:
            st = self.room.station(sid)
            if st is None or st.bg is None:
                return
            before = (st.x, st.y, st.rot)
            rot, x, y = localize.relative(st, pose)
            st.x, st.y, st.rot = drift.moved_pose(st, rot, x, y)
            st.rot = (st.rot + 180.0) % 360.0 - 180.0
            rw, fol = self.drift.of(sid)
            if not from_buffer:
                rw.adopt()
            fol.found_again()
            self.drift.moved.pop(sid, None)
            self.drift.confirming[sid] = {'t': None, 'before': before, 'move': (rot, x, y)}
        log.info('sensor %s found in the room map: x %.0f, y %.0f, rotation %.2f (%s); confirming for %.0f s', sid,
                 st.x, st.y, st.rot, drift.describe(rot, x, y), revwatch.BUFFER_S)

    def _confirm(self, sid, conf, fol, t, model) -> None:
        """A found sensor is back in the field once it fitted there for BUFFER_S (the user's 3 s); a turn that
        does not fit ends the confirmation and it is searched again. Its empty room then moves with it (near
        where it was) or is read from the room map (elsewhere); the measured one on disk stays as it is."""
        with self.lock:
            st = self.room.station(sid)
            if st is None:
                self.drift.confirming.pop(sid, None)
                return
            if not fol.fits:
                st.x, st.y, st.rot = conf['before']     # not there after all
                self.drift.confirming.pop(sid, None)
                fol.restart()
                log.info('sensor %s: the place found did not fit the following turns; searching again', sid)
                return
            if conf['t'] is None:
                conf['t'] = t
            if t - conf['t'] < revwatch.BUFFER_S:
                return
            rot, x, y = conf['move']
            wdeg, wmm = localize.window(model)
            near = abs(rot) <= wdeg and math.hypot(x, y) <= wmm
            if st.kept is None:
                st.kept = conf['before']            # the room file keeps the measured place and empty room
            if near:
                st.bg.dist, st.bg.noise = drift.moved_background(st.bg, rot, x, y)
            elif self.room_map is not None:
                bg = self.room_map.expected(st, model)
                st.bg.dist, st.bg.noise = bg.dist, bg.noise
                st.bg_from_map = True
            st.bg._edges = None
            self.drift.confirming.pop(sid, None)
            self.drift.found_at[sid] = time.time()
            self.relocations[sid] = self.relocations.get(sid, 0) + 1
            self._map_key = self._layout_key()      # the map stays as measured (it is not made again from this)
        log.info('sensor %s confirmed %s (%s); back in the field', sid,
                 'near where it was' if near else 'at a new place', drift.describe(rot, x, y))
        self.notify(f'Sensor {sid} found {"near where it was" if near else "at a new place"} '
                    f'({drift.describe(rot, x, y)}) and back in the field.', 'warn')

    def _refresh_expected(self, sid, model) -> None:
        """The empty room of a sensor found elsewhere, read again from the map: rays reach further as the
        known free space grows."""
        with self.lock:
            st = self.room.station(sid)
            m = self.room_map
            if st is None or not st.bg_from_map or m is None or st.bg is None:
                return
            bg = m.expected(st, model)
            st.bg.dist, st.bg.noise = bg.dist, bg.noise
            st.bg._edges = None

    def correct_sensor(self, sid, auto=False) -> bool:
        """Follows a moved sensor: its position and its measurement turn and shift with it. auto: done by
        Auto-correct, not by a click."""
        with self.lock:
            mv = self.drift.moved.pop(sid, None)
            st = self.room.station(sid)
            if mv is None or st is None or st.bg is None:
                return False
            rot, x, y = mv
            st.x, st.y, st.rot = drift.moved_pose(st, rot, x, y)
            st.rot = (st.rot + 180.0) % 360.0 - 180.0
            st.bg.dist, st.bg.noise = drift.moved_background(st.bg, rot, x, y)
            st.bg._edges = None
            if st.kept is None:                     # found elsewhere earlier: the file keeps the measured one
                st.bg.save()
            self.drift.of(sid)[1].restart()
            self._map_key = self._layout_key()      # the map stays as measured (it is not made again from this)
            self.room_changed()
            if auto:
                self.auto_corrections[sid] = self.auto_corrections.get(sid, 0) + 1
        log.info('sensor %s corrected%s: %s; position now x %.0f, y %.0f, rotation %.2f', sid,
                 ' automatically' if auto else '', drift.describe(rot, x, y), st.x, st.y, st.rot)
        if not auto:
            self.notify(f'Sensor {sid} corrected ({drift.describe(rot, x, y)}).', 'ok')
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
        threading.Thread(target=self._follow_loop, daemon=True).start()     # following the sensors, see drift.py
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
                if not self.cal.task:               # while the empty room is measured, every turn counts
                    self._fresh[st.sid] = self._judge(st, rd, n, now)
            rev = self._fresh.get(st.sid) if not self.cal.task else (rd.latest(1) or [None])[0]
            if rev is not None and now - rev.t < STALE_S:
                revs[st.sid] = rev                      # dropped or lost: left out of the field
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
            m = self.room_map
            log.info('minute: %d frames sent (%.1f/s), check %s, sensor %s, %d recreations, %d loop errors, %d cells '
                     'in the change layer of the room map', frames, frames / (now - self._minute_t),
                     ck.state if ck else '-', ', '.join(sensors) or 'none', sp.recreations, self.loop_errors,
                     int(m.added.sum()) if m is not None else 0)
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
                fg = foreground(rev, st.bg, s['tol_mm'], st.near_mm)
                mx, my = st.to_map(*to_xy(rev.angle, rev.dist))
                keep = room.keep_points(st, rev.angle, mx, my)
                for b in blobs(rev, fg & keep, s['gap_mm'], int(s['min_pts'])):
                    b['x'], b['y'] = st.to_map(b['x'], b['y'])
                    found.append(b)
                seen_r = reach(st, rev.angle, rev.dist, room.barriers)
                reaches[sid] = seen_r
                views[sid] = {'mx': mx, 'my': my, 'valid': rev.dist >= st.near_mm, 'fg': fg, 'keep': keep,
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
