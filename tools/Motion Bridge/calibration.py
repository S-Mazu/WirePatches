"""Guided measurement with a countdown and tones: learn the empty room.

A measurement is a task: countdown, then measuring over a number of revolutions or
samples, then done or failed with a message. The engine drives it once per processing
step; the window only shows its state and can cancel it.
"""
import logging
import threading
import time

from scene import Background

log = logging.getLogger(__name__)

CAL_REVS = 50                # revolutions for the empty room (5 s)
CAL_TIMEOUT_S = 15.0         # a sensor that has not delivered CAL_REVS by then is left out


def beep(kind: str) -> None:
    """Short signal tones without blocking (Windows only; silent elsewhere)."""
    def run():
        try:
            import winsound
            seq = {'start': [(880, 150)], 'done': [(988, 120), (1319, 180)], 'fail': [(330, 400)]}[kind]
            for f, d in seq:
                winsound.Beep(f, d)
        except ImportError:
            log.debug('no winsound: tone %s skipped', kind)
        except Exception as e:                  # a tone must never stop a measurement
            log.debug('tone %s failed: %s', kind, e)
    threading.Thread(target=run, daemon=True).start()


class Calibration:
    """One measurement at a time: the empty room, learned at every position with a sensor at once.

    All sensors measure the same 5 seconds, so the room has to be left only once, however many
    sensors there are.
    countdown: callable -> seconds between the request and the measurement.
    notify(text, level): message for the window.
    on_done(sids): called with the positions whose empty room was learned (the engine saves the
    room and aligns them).
    """

    def __init__(self, countdown, notify, on_done):
        self._countdown, self._notify, self._on_done = countdown, notify, on_done
        self.task: dict | None = None

    @property
    def sids(self):
        """Positions of the running task."""
        return list(self.task['sids']) if self.task else []

    def request(self, kind: str, sids) -> None:
        """kind: 'background' (learn the empty room at the positions sids, all at once)."""
        self.task = {'kind': kind, 'sids': list(sids), 'phase': 'countdown',
                     'at': time.time() + float(self._countdown())}

    def cancel(self) -> None:
        self.task = None
        self._notify('Cancelled.')

    def _start(self, reader_of) -> None:
        beep('start')
        task = self.task
        task['phase'], task['t0'] = 'measure', time.time()
        task['rev0'] = {sid: (reader_of(sid).rev_count if reader_of(sid) else 0) for sid in task['sids']}

    def step(self, room, reader_of, objects) -> None:
        """One processing step. reader_of(sid): the reader of a position, or None. objects: what counts now."""
        task = self.task
        if task is None:
            return
        if task['phase'] == 'countdown':
            if time.time() >= task['at']:
                self._start(reader_of)
            return
        self._step_background(room, reader_of)

    def _count(self, sid, reader_of):
        rd = reader_of(sid)
        if rd is None or not rd.connected:
            return None                                 # this sensor is gone
        return rd.rev_count - self.task['rev0'].get(sid, 0)

    def _step_background(self, room, reader_of) -> None:
        task = self.task
        counts = {sid: self._count(sid, reader_of) for sid in task['sids']}
        waiting = [sid for sid, c in counts.items() if c is not None and c < CAL_REVS]
        if waiting and time.time() - task['t0'] < CAL_TIMEOUT_S:
            return
        learned, failed = [], []
        for sid, c in counts.items():
            st = room.station(sid)
            if st is None or c is None or c < CAL_REVS:
                failed.append(sid)
                continue
            bg = Background(room.scan_path(sid))
            bg.learn(reader_of(sid).latest(CAL_REVS), st.near_mm)
            bg.save()
            st.bg = bg
            learned.append(sid)
            log.info('empty room learned at %s: %.0f %% coverage', st.name, bg.stats()[0])
        self.task = None
        beep('done' if learned and not failed else 'fail')
        cover = ', '.join(f'{sid} {room.station(sid).bg.stats()[0]:.0f} %' for sid in learned)
        if failed:
            log.warning('empty room not learned at %s: no data from the sensor', ', '.join(failed))
            text = (f'Empty room learned at {cover}. ' if learned else '') +                    f'Not learned at {", ".join(failed)}: no data from its sensor.'
            self._notify(text, 'error')
        else:
            self._notify(f'Empty room learned at {cover} (coverage).', 'ok')
        if learned:
            self._on_done(learned)

    def state(self, room, reader_of):
        """(text, progress 0..1) for the window, or None."""
        task = self.task
        if task is None:
            return None
        name = f'Learning the empty room at {", ".join(task["sids"])}'
        if task['phase'] == 'countdown':
            left = max(0.0, task['at'] - time.time())
            total = max(float(self._countdown()), 1e-3)
            return f'{name}: leave the scan planes - {left:.0f} s', 1.0 - left / total
        counts = [self._count(sid, reader_of) or 0 for sid in task['sids']]
        return f'{name}: measuring, keep the room still', min(1.0, min(counts) / CAL_REVS)
