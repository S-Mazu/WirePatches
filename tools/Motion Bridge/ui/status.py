"""The status lines at the top of the panel: sensor, signal, room, map, OSC, objects; messages, drafts, tasks."""
import os
import time

import dearpygui.dearpygui as dpg

import connections
import drift
from field import Grid
from lidar import RATE

from .help import tip
from .theme import BAD, DIM, OK, WARN

MESSAGE_S = 12.0            # how long a message stays visible
LIVE_S = 1.0                # data younger than this counts as live
HZ_OK, HZ_WARN = (9.0, 11.0), (7.0, 13.0)
VALID_OK, VALID_WARN = 90.0, 70.0
POINTS_OK, POINTS_WARN = 0.93, 0.8
CRC_RISING_S = 5.0        # a CRC error in this time counts as rising


class StatusLines:
    def __init__(self, eng, state, draft, on_finish, panel_w):
        self.eng, self.state, self.draft, self.on_finish = eng, state, draft, on_finish
        self._moved_key = None
        self.panel_w = panel_w
        self._crc = {}              # connection: (CRC errors last seen, time they last rose)
        self._build(panel_w)

    def _build(self, panel_w):
        with dpg.collapsing_header(label='Status', default_open=True):
            for key in ('st_sensor', 'st_signal', 'st_room', 'st_map', 'st_output', 'st_objects'):
                with dpg.group(horizontal=True):
                    tip(dpg.add_text('●', tag=key + '_dot', color=DIM), key)
                    tip(dpg.add_text('', tag=key, wrap=panel_w - 60), key)
                if key == 'st_signal':
                    tip(dpg.add_text('', tag='st_session', color=DIM, indent=22, wrap=panel_w - 60), 'st_signal')
            dpg.add_group(tag='moved_box')          # sensors moved since they were measured, each with Correct
            dpg.add_text('', tag='st_msg', wrap=panel_w - 30)
            with dpg.group(tag='mode_group', show=False):
                dpg.add_text('', tag='mode_text', color=WARN, wrap=panel_w - 30)
                with dpg.group(horizontal=True):
                    tip(dpg.add_button(label='Finish', tag='finish_btn', callback=lambda: self.on_finish()), 'finish')
                    tip(dpg.add_button(label='Cancel drawing', callback=lambda: self.draft.cancel()), 'cancel_draw')
            with dpg.group(tag='task_group', show=False):
                dpg.add_text('', tag='task_text', color=WARN, wrap=panel_w - 30)
                dpg.add_progress_bar(tag='task_bar', width=-1)
                tip(dpg.add_button(label='Cancel', callback=lambda: self.eng.cancel()), 'cancel')

    @staticmethod
    def _set(tag, color, text):
        dpg.set_value(tag, text)
        dpg.configure_item(tag + '_dot', color=color)

    def _moved(self):
        """One line and a Correct button per sensor that was moved since its room was measured. The lines are
        built only when a sensor joins or leaves the list; the text changes in place, so nothing jumps while
        a sensor is being turned."""
        moved = dict(self.eng.drift.moved)
        key = tuple(sorted(moved))
        if key != self._moved_key:
            self._moved_key = key
            dpg.delete_item('moved_box', children_only=True)
            for sid in key:
                with dpg.group(horizontal=True, parent='moved_box'):
                    dpg.add_text('●', color=WARN)
                    dpg.add_text('', tag=f'moved_{sid}', color=WARN, wrap=self.panel_w - 160)
                    tip(dpg.add_button(label=f'Correct {sid}', callback=lambda s, a, u: self.eng.correct_sensor(u),
                                       user_data=sid), 'correct')
        for sid, est in moved.items():
            if dpg.does_item_exist(f'moved_{sid}'):
                dpg.set_value(f'moved_{sid}', f'Sensor {sid} was moved: {drift.describe(*est[:3])}.')

    def frame(self, n_sim, n_objects):
        eng = self.eng
        now = time.time()
        self._moved()
        self._sensor_and_signal()
        self._room()
        self._map()
        ok, text = eng.output_status()
        self._set('st_output', OK if ok else BAD, text)
        self._set('st_objects', OK if n_objects else DIM, f'{n_objects} {"object" if n_objects == 1 else "objects"}'
                  + (f' ({n_sim} simulated)' if n_sim else ''))
        text, level, t_msg = eng.message
        if text and now - t_msg < MESSAGE_S:
            dpg.set_value('st_msg', text)
            dpg.configure_item('st_msg', color={'ok': OK, 'warn': WARN, 'error': BAD}.get(level, (220, 220, 220)))
        else:
            dpg.set_value('st_msg', '')
        dpg.configure_item('mode_group', show=self.draft.active)
        if self.draft.active:
            dpg.set_value('mode_text', self.draft.label)
            dpg.configure_item('finish_btn', show=self.draft.needs_finish)
        ts = eng.task_state()
        dpg.configure_item('task_group', show=ts is not None)
        if ts:
            dpg.set_value('task_text', ts[0])
            dpg.set_value('task_bar', ts[1])

    def _sensor_line(self, st, rd):
        """One line per position with a sensor: where it is plugged in, the model, whether data arrive."""
        where = connections.describe(st.port, rd.device if rd else None)
        if rd is None:
            return f'Sensor at {st.sid}: {where}, not started', BAD
        rev = rd.latest(1)
        state = self.eng.sensor_state(st.sid)
        if state == 'confirming':
            return (f'Sensor at {st.sid}: found in the room map, confirming for 3 s before it is back in the '
                    'field', WARN)
        if state == 'searching':
            return f'Sensor at {st.sid}: LOST, looking for it in the room map; left out of the field', BAD
        if state == 'lost':
            return (f'Sensor at {st.sid}: LOST (covered, fallen, carried away?); left out of the field until it '
                    'sees the room again', BAD)
        if state == 'dropping':
            rw = self.eng.drift.rev.get(st.sid)
            share = f'{rw.last_share * 100:.0f} %' if rw else 'much'
            return (f'Sensor at {st.sid}: {share} of its view changed at once, turns left out (covered, '
                    'someone right in front of it?)', WARN)
        if rd.connected and rev and time.time() - rev[0].t < LIVE_S:
            mismatch = st.model and rd.model and st.model != rd.model
            now = time.time()
            seen, t_rose = self._crc.get(st.port, (rd.crc_bad, 0.0))
            if rd.crc_bad > seen:
                t_rose = now
            self._crc[st.port] = (rd.crc_bad, t_rose)
            rising = now - t_rose < CRC_RISING_S
            text = (f'Sensor at {st.sid}: {rd.model} on {where}, running, {rd.crc_bad} CRC errors'
                    + (' (rising)' if rising else ''))
            if mismatch:
                return text + f' - expected {st.model}', WARN
            return text, WARN if rising else OK
        state = 'connected, no data' if rd.connected else 'not connected'
        err = f' ({rd.last_error[:60]})' if rd.last_error and not rd.connected else ''
        return f'Sensor at {st.sid}: {where}, {state}{err}', BAD

    def _sensor_and_signal(self):
        eng = self.eng
        rd = eng.reader
        rq = eng.quality.recent()
        live = rd is not None and rd.connected and rq and rq['age'] < LIVE_S
        sensors = [(st, eng.readers.get(st.port)) for st in eng.room.stations if st.port]
        empty = [st for st in eng.room.stations if not st.port and (st.bg is None or not st.bg.ok)]
        if not sensors:
            self._set('st_sensor', BAD, 'Sensor: no sensor yet. Step 1: Detect sensors.')
        else:
            lines, cols = [], []
            for st, r in sensors:
                text, col = self._sensor_line(st, r)
                lines.append(text)
                cols.append(col)
            for st in empty:                    # a position that is neither a sensor's place nor a scan
                lines.append(f'Position {st.sid}: no sensor. Step 1: Detect sensors, or remove it.')
                cols.append(WARN)
            self._set('st_sensor', BAD if BAD in cols else (WARN if WARN in cols else OK), '\n'.join(lines))
        if live:
            exp_pts = RATE.get(rd.model, RATE['STL-27L']) / max(rq['hz'], 0.1)   # expected points per turn
            c_hz = OK if HZ_OK[0] <= rq['hz'] <= HZ_OK[1] else (WARN if HZ_WARN[0] <= rq['hz'] <= HZ_WARN[1] else BAD)
            c_val = OK if rq['valid'] >= VALID_OK else (WARN if rq['valid'] >= VALID_WARN else BAD)
            ratio = rq['points'] / exp_pts
            c_pts = OK if ratio >= POINTS_OK else (WARN if ratio >= POINTS_WARN else BAD)
            worst = BAD if BAD in (c_hz, c_val, c_pts) else (WARN if WARN in (c_hz, c_val, c_pts) else OK)
            self._set('st_signal', worst, f"Signal ({eng.live_station().sid}): {rq['hz']:.1f} rev/s, "
                                          f"valid {rq['valid']:.0f} %, {rq['points']:.0f} points/rev")
        else:
            self._set('st_signal', DIM, 'Signal: no data')
        q = eng.quality.summary()
        dpg.set_value('st_session', f"Since start: {q['minutes']:.0f} min, {q['revs']} revolutions, "
                                    f"lowest valid {q['valid_min']:.0f} %" if q else '')
        dpg.set_value('log_path', f"Log: logs/{os.path.basename(eng.quality.log_path)}" if eng.quality.log else '')

    def _room(self):
        """One line per position with a sensor: when its empty room was learned, or that it is missing."""
        stations = [st for st in self.eng.room.stations if st.port] or [self.state.selected(self.eng)]
        lines, missing = [], []
        for st in stations:
            if st.bg is not None and st.bg.ok:
                cover, n_med, _ = st.bg.stats()
                when = time.strftime('%d.%m. %H:%M', time.localtime(st.bg.learned_at)) if st.bg.learned_at else '?'
                lines.append(f'{st.sid}: empty room learned {when}, {cover:.0f} % coverage, noise {n_med:.1f} mm')
            else:
                missing.append(st.sid)
        if missing:
            lines.append(f'Empty room not learned at {", ".join(missing)}. Step 3: Measure room.')
        self._set('st_room', WARN if missing else OK, '\n'.join(lines))

    def _map(self):
        r = self.eng.room
        if r.ready():
            n_e, n_b = len(r.exclusions), len(r.barriers)
            extra = (f', {n_e} exclusion{"" if n_e == 1 else "s"}' if n_e else '') + \
                    (f', {n_b} barrier{"" if n_b == 1 else "s"}' if n_b else '')
            g, band = Grid.of(r, self.eng.s['cell_mm'])
            txt = (f'Area {len(r.area)} corners{extra}. Field {g.cols * g.cell / 1000:.2f} x '
                   f'{g.rows * g.cell / 1000:.2f} m, cells {g.cell / 1000:.2f} m, texture {g.cols} x {g.rows + band}')
            self._set('st_map', OK, txt)
        elif r.has_area():
            self._set('st_map', BAD, 'No base line: a black field is sent (step 4, Choose base line)')
        else:
            self._set('st_map', BAD, 'No area: a black field is sent (step 4)')
