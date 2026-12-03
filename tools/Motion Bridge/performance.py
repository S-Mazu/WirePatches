"""A performance: the check before it starts, what happens while it runs, and a summary at the end.

Start performance checks that everything a performance needs is there (check()) and starts counting;
the setup is locked in the window while it runs. Stop performance ends the count and says in a few
lines what stood out: sensors that dropped out or had no data, CRC errors, output that did not reach
Arena, errors in the processing. The same lines go into logs/bridge.log.

No dearpygui here, so it can be tested with a stand-in engine.
"""
import logging
import time

import drift

log = logging.getLogger(__name__)

LIVE_S = 1.0                # a sensor whose newest turn is older than this has no data
CRC_NOTE = 20               # CRC errors in a performance from this many on are pointed out


def _live(rd, now):
    rev = rd.latest(1) if rd is not None else []
    return bool(rd is not None and rd.connected and rev and now - rev[0].t < LIVE_S)


def check(eng, now=None):
    """[(level, text)] of what a performance needs: 'ok', 'warn' (it runs, but look at it) or 'bad'."""
    now = time.time() if now is None else now
    room = eng.room
    out = []
    sensors = [s for s in room.stations if s.port]
    if not sensors:
        return [('bad', 'No sensor: step 1, Detect sensors.')]
    for st in sensors:
        rd = eng.readers.get(st.port)
        if not _live(rd, now):
            out.append(('bad', f'Sensor {st.sid}: no data. Check its cable and that it spins.'))
    missing = [s.sid for s in sensors if s.bg is None or not s.bg.ok]
    if missing:
        out.append(('bad', f'Room not measured at {", ".join(missing)}: step 3, Measure room.'))
    primary = room.primary_sid()
    for st in sensors:
        if st.sid != primary and st.sid not in missing:
            text, level = eng.align_info.get(st.sid, ('', 'ok'))
            if level == 'error':
                out.append(('bad', f'Sensor {st.sid} {text}: step 3.'))
            elif level == 'warn':
                out.append(('warn', f'Sensor {st.sid} {text}.'))
    for sid in sorted(eng.drift.lost):
        out.append(('bad', f'Sensor {sid} is lost: covered, fallen or carried away? Its data are left out until it '
                           'sees the room again.'))
    for sid, est in sorted(eng.drift.moved.items()):
        out.append(('warn', f'Sensor {sid} was moved ({drift.describe(*est[:3])}): correct it in the status at the top.'))
    if not room.ready():
        out.append(('bad', 'No area or no base line: a black field is sent (step 4).'))
    ok, text = eng.output_status()
    if not ok and text != 'Output: starting':
        out.append(('bad', text))
    if not any(level == 'bad' for level, _ in out):
        n = len(sensors)
        out.insert(0, ('ok', f'{n} sensor{"" if n == 1 else "s"} with data, room measured, area set, output '
                             'reaching Arena.'))
    return out


class Performance:
    """Counts what happens between start() and stop()."""

    def __init__(self):
        self.running = False
        self.t0 = None
        self.checked = []           # the check list at the start
        self.summary = []           # [(level, text)] of the last performance
        self._base = {}
        self._dark = {}             # sid -> seconds without data
        self._out_bad = 0.0         # seconds the output did not reach receivers
        self._last = None

    def start(self, eng, now=None):
        now = time.time() if now is None else now
        self.checked = check(eng, now)
        self.running, self.t0, self._last = True, now, now
        self._dark, self._out_bad = {}, 0.0
        sp = eng.spout
        self._base = {'frames': sp.frames if sp else 0, 'recreations': sp.recreations if sp else 0,
                      'moves': dict(eng.moves), 'auto': dict(eng.auto_corrections),
                      'lost': dict(eng.lost_count), 'lost_s': dict(eng.lost_s), 'reloc': dict(eng.relocations),
                      'dropped': {sid: rw.dropped for sid, rw in eng.drift.rev.items()},
                      'loop_errors': eng.loop_errors,
                      'readers': {st.sid: (rd.drops, rd.crc_bad, rd.rev_count)
                                  for st in eng.room.stations if st.port
                                  for rd in [eng.readers.get(st.port)] if rd is not None}}
        log.info('performance started: %s', '; '.join(t for _, t in self.checked))
        return self.checked

    def tick(self, eng, now=None):
        """Once per frame while it runs: time without data per sensor, time the output was not ok."""
        if not self.running:
            return
        now = time.time() if now is None else now
        dt = min(now - self._last, 1.0)         # a stalled window must not count as a long outage
        self._last = now
        for st in eng.room.stations:
            if st.port and not _live(eng.readers.get(st.port), now):
                self._dark[st.sid] = self._dark.get(st.sid, 0.0) + dt
        ok, text = eng.output_status()
        if not ok and text != 'Output: starting':
            self._out_bad += dt

    def stop(self, eng, now=None):
        """Ends the performance; returns and keeps the summary."""
        now = time.time() if now is None else now
        if not self.running:
            return self.summary
        self.running = False
        secs = int(now - self.t0)
        sp = eng.spout
        frames = (sp.frames if sp else 0) - self._base['frames']
        lines = [('ok', f'{secs // 60}:{secs % 60:02d} min, {frames} frames sent '
                        f'({frames / max(now - self.t0, 1e-6):.0f}/s).')]
        for sid, (drops0, crc0, revs0) in self._base['readers'].items():
            st = eng.room.station(sid)
            rd = eng.readers.get(st.port) if st and st.port else None
            if rd is None:
                lines.append(('bad', f'Sensor {sid}: removed during the performance.'))
                continue
            drops, crc = rd.drops - drops0, rd.crc_bad - crc0
            dark = self._dark.get(sid, 0.0)
            notes = []
            if drops:
                notes.append(f'dropped out {drops}x')
            if dark >= 1.0:
                notes.append(f'no data for {dark:.0f} s')
            if crc >= CRC_NOTE:
                notes.append(f'{crc} CRC errors (check the cable)')
            moves = eng.moves.get(sid, 0) - self._base['moves'].get(sid, 0)
            lost = eng.lost_count.get(sid, 0) - self._base['lost'].get(sid, 0)
            if lost:
                secs = eng.lost_s.get(sid, 0.0) - self._base['lost_s'].get(sid, 0.0)
                if sid in eng.drift.lost:
                    secs += now - eng._lost_t.get(sid, now)
                notes.append(f'lost {lost}x for {secs:.0f} s in all (left out of the field)')
            reloc = eng.relocations.get(sid, 0) - self._base['reloc'].get(sid, 0)
            if reloc:
                notes.append(f'found again {reloc}x by a search of the room map')
            rw = eng.drift.rev.get(sid)
            dropped = (rw.dropped if rw else 0) - self._base['dropped'].get(sid, 0)
            if dropped:
                notes.append(f'{dropped} turns left out (its view changed at once)')
            if moves:
                notes.append(f'moved {moves}x' + (', not corrected' if sid in eng.drift.moved else ''))
            auto = eng.auto_corrections.get(sid, 0) - self._base['auto'].get(sid, 0)
            followed = f', its position followed {auto}x' if auto else ''       # normal work, not a problem
            if notes:
                lines.append(('bad' if drops or lost or dark >= 1.0 else 'warn',
                              f'Sensor {sid}: ' + ', '.join(notes) + followed + '.'))
            else:
                lines.append(('ok', f'Sensor {sid}: ran throughout, {rd.rev_count - revs0} turns{followed}.'))
        rec = (sp.recreations if sp else 0) - self._base['recreations']
        if self._out_bad >= 1.0 or rec:
            lines.append(('bad', f'Output did not reach Arena for {self._out_bad:.0f} s'
                                 + (f', sender recreated {rec}x' if rec else '') + '.'))
        else:
            lines.append(('ok', 'Output reached Arena throughout.'))
        errors = eng.loop_errors - self._base['loop_errors']
        if errors:
            lines.append(('bad', f'{errors} errors in the processing (see the log).'))
        self.summary = lines
        log.info('performance stopped: %s', ' '.join(t for _, t in lines))
        return lines
