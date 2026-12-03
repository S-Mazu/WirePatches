"""The room map: the measured room, the live scan, the field, area and base line, shapes, drag handles,
drafts and simulated objects.

Everything here is in map millimetres on the engine side and metres on the plot. The view
changes the room only through Engine.edit().
"""
import math
import time

import dearpygui.dearpygui as dpg
import numpy as np

import connections
from field import Grid
from simpath import path_position
from visibility import seen

from .drafting import toggle_corner
from .theme import (AREA_C, BAR_C, BASE_C, DRAFT_C, EXCL_C, FG_C, FG_OUT_C, FIELD_C, OBJ_C, OUT_C, REF_C, SCAN_C,
                    SIM_C, station_color)

FAN_HANDLE_MM = 1200.0      # distance of the fan handle from the sensor
FAN_RING_MM = 400.0         # radius of the circle drawn for a position that looks all around
HEAD_MM = 600.0             # length of the line that shows where a sensor looks
ARROW_MM, WING_MM = 700.0, 180.0    # the arrow from the base line into the area
SIM_AHEAD_MM = 1500.0       # a new simulated object is put this far into the area from the base line (or the sensor)
SIM_PATH_MM = 2000.0        # its second point B lies this far to the right of A, along the base line
CLICK_PX = 5                # press and release closer than this is a click, not a drag
PICK_PX = 14                # a double click this close to a corner or an edge (screen pixels) edits it
SENSOR_PX = 30              # the mouse this close to a sensor (screen pixels) names it; a click shows it alone
OVERLAY_PX = 240            # resolution of the seen and field images over the visible part of the map
SEEN_RGBA = (0.55, 0.75, 1.0, 0.16)     # tint of what the sensors see; shadows stay dark
FIELD_ALPHA = 0.8           # opacity of the field image where a cell is fully taken or moving
MAP_C = (205, 205, 215)     # the room map
SCAN_GAP_MM, SCAN_GAP_SHARE = 200.0, 0.035  # the room line breaks where neighbouring scan points lie further apart
HINT_C = (200, 200, 210)    # a circle where a sensor stands, not yet known which


def circle(x, y, r, n=48):
    """Outline of a circle in metres from map millimetres."""
    a = np.linspace(0.0, 2.0 * np.pi, n + 1)
    return [list((x + r * np.cos(a)) / 1000.0), list((y + r * np.sin(a)) / 1000.0)]


def scan_line(mx, my, sx, sy):
    """The empty-room scan as a line (metres): neighbouring points are joined, gaps (open sides, jumps between
    objects at different distances) break it with NaN. sx, sy: the sensor in the map (mm)."""
    if len(mx) < 2:
        return [list(mx / 1000.0), list(my / 1000.0)]
    step = np.hypot(np.diff(mx, append=mx[:1]), np.diff(my, append=my[:1]))     # to the next point, wrapping
    r = np.hypot(mx - sx, my - sy)
    brk = step > np.maximum(SCAN_GAP_MM, r * SCAN_GAP_SHARE)
    xs, ys = [], []
    for k in range(len(mx)):
        xs.append(mx[k] / 1000.0)
        ys.append(my[k] / 1000.0)
        if brk[k]:
            xs.append(math.nan)
            ys.append(math.nan)
    if not brk[-1]:                                     # closed all around: back to the first point
        xs.append(xs[0])
        ys.append(ys[0])
    return [xs, ys]


class RoomView:
    def __init__(self, eng, state, draft, themes, width):
        self.eng, self.state, self.draft, self.themes = eng, state, draft, themes
        self.handles = {}           # tag -> (get(room) -> (x, y) m, set(room, x, y))
        self.last_set = {}          # tag -> last value given to or read from dearpygui
        self.dynamic = []           # item tags that are rebuilt with the room
        self.built = None           # what the plot items were built for (_layout)
        self.sim_points = []        # (tag of A, tag of B) per simulated object
        self.sim_move = False       # objects walk between A and B
        self.sim_speed_mps = 1.0
        self.sim_pause_s = 5.0
        self.sim_t0 = time.monotonic()
        self.unlock = 2             # frames until the axis limits are released after a fit
        self.press = None           # (screen pos, plot pos) of the last mouse press on the plot
        self.before = None          # shapes at the last mouse press, for Undo
        self.check_undo = False     # the mouse was released: compare the shapes in the next frame
        self._scans = {}            # sid -> (key, line): scan lines in metres, converted once
        self._map_drawn = None      # the room map last drawn
        self.handles_for_draft = False  # the handles were built while a draft was active (then there are none)
        self._build(width)

    # ------------------------------------------------ build
    def _build(self, width):
        blank = [0.0] * (OVERLAY_PX * OVERLAY_PX * 4)
        with dpg.texture_registry():
            dpg.add_dynamic_texture(OVERLAY_PX, OVERLAY_PX, blank, tag='seen_tex')
            dpg.add_dynamic_texture(OVERLAY_PX, OVERLAY_PX, blank, tag='field_tex')
        with dpg.plot(tag='plot', width=width, height=-1, equal_aspects=True, no_menus=True,
                      no_box_select=True, pan_button=dpg.mvMouseButton_Right,
                      fit_button=dpg.mvMouseButton_Middle):
            dpg.add_plot_axis(dpg.mvXAxis, label='x (m)', tag='xaxis')
            with dpg.plot_axis(dpg.mvYAxis, label='y (m)', tag='yaxis'):
                dpg.add_image_series('seen_tex', (0.0, 0.0), (0.0, 0.0), tag='seen_img')     # under everything
                dpg.add_image_series('field_tex', (0.0, 0.0), (0.0, 0.0), tag='field_img')
                dpg.add_line_series([], [], tag='l_field')
                dpg.add_scatter_series([], [], tag='s_map')            # the room map: walls of the venue
                dpg.add_scatter_series([], [], tag='s_out')
                dpg.add_scatter_series([], [], tag='s_pts')
                dpg.add_scatter_series([], [], tag='s_fg_out')
                dpg.add_scatter_series([], [], tag='s_fg')
                dpg.add_line_series([], [], tag='l_base')
                dpg.add_line_series([], [], tag='l_arrow')
                dpg.add_line_series([], [], tag='l_draft')
                dpg.add_scatter_series([], [], tag='s_draft')
                dpg.add_scatter_series([], [], tag='s_obj')
                dpg.add_line_series([], [], tag='l_sim')
                dpg.add_scatter_series([], [], tag='s_sim')
        dpg.add_plot_annotation(tag='ann_output', parent='plot', default_value=(0.0, 0.0), label='',
                                offset=(10, 10), color=(200, 40, 40, 255), clamped=True, show=False)
        dpg.add_plot_annotation(tag='ann_hover', parent='plot', default_value=(0.0, 0.0), label='',
                                offset=(16, 16), color=(40, 40, 50, 235), show=False)
        dpg.add_plot_annotation(tag='ann_perf', parent='plot', default_value=(0.0, 0.0), label='',
                                offset=(10, 58), color=(150, 45, 40, 255), clamped=True, show=False)
        dpg.add_plot_annotation(tag='ann_solo', parent='plot', default_value=(0.0, 0.0), label='',
                                offset=(10, 34), color=(60, 60, 75, 255), clamped=True, show=False)
        dpg.add_plot_annotation(tag='ann_left', parent='plot', default_value=(0.0, 0.0), label='0',
                                offset=(-12, 12), color=BASE_C + (255,), show=False)
        for tag, color, size in [('s_map', MAP_C, 1.2), ('s_out', OUT_C, 1.5), ('s_pts', SCAN_C, 1.5), ('s_fg', FG_C, 2.5),
                                 ('s_fg_out', FG_OUT_C, 2.0), ('l_base', BASE_C, 4.0), ('l_arrow', BASE_C, 2.0),
                                 ('l_field', FIELD_C, 1.0), ('l_draft', DRAFT_C, 2.0), ('s_draft', DRAFT_C, 5.0)]:
            dpg.bind_item_theme(tag, self.themes.series(color, size))
        dpg.bind_item_theme('s_obj', self.themes.series(OBJ_C, 16, dpg.mvPlotMarker_Circle, ring=True))
        dpg.bind_item_theme('l_sim', self.themes.series(tuple(int(v * 0.6) for v in SIM_C), 1.0))
        dpg.bind_item_theme('s_sim', self.themes.series(SIM_C, 6.0))

    # ------------------------------------------------ items that depend on the room
    def _add_series(self, tag, kind, color, size, before=None):
        fn = dpg.add_scatter_series if kind == 'scatter' else dpg.add_line_series
        if before:
            fn([], [], tag=tag, parent='yaxis', before=before)
        else:
            fn([], [], tag=tag, parent='yaxis')
        dpg.bind_item_theme(tag, self.themes.series(color, size))
        self.dynamic.append(tag)

    def _add_handle(self, tag, get, setf, color, label, select=None):
        """A drag point. get(room) -> (x, y) in metres; setf(room, x, y) in metres."""
        dpg.add_drag_point(tag=tag, parent='plot', default_value=get(self.eng.room), color=color + (255,), thickness=2,
                           show_label=False,
                           callback=(lambda s, a, u: setattr(self.state, 'sel', u)) if select else None, user_data=select)
        self.dynamic.append(tag)
        if label:                       # drag points draw no label; an annotation follows the handle
            dpg.add_plot_annotation(tag=f'ann_{tag}', parent='plot', default_value=get(self.eng.room), label=label,
                                    offset=(14, -14), color=tuple(int(v * 0.6) for v in color) + (255,))
            self.dynamic.append(f'ann_{tag}')
        self.handles[tag] = (get, setf)
        self.last_set[tag] = None

    @staticmethod
    def _m(p):
        return p[0] / 1000.0, p[1] / 1000.0

    def rebuild(self):
        for tag in self.dynamic:
            if dpg.does_item_exist(tag):
                dpg.delete_item(tag)
        self.dynamic, self.handles, self.last_set = [], {}, {}
        r = self.eng.room
        self.built = self._layout(r)
        self.handles_for_draft = self.draft.active
        locked = self.eng.performance.running                            # the setup is locked during a performance
        edit = dpg.get_value('edit_points') and not self.draft.active and not locked  # handles would take a draft's clicks
        self._add_series('s_corners', 'scatter', AREA_C, 3.0)
        if r.has_area():
            self._add_series('l_area', 'line', AREA_C, 2.0)
            if edit:
                for j in range(len(r.area)):
                    self._add_handle(f'h_a_{j}', lambda room, j=j: self._m(room.area[j]),
                                     lambda room, x, y, j=j: room.area.__setitem__(j, [x * 1000.0, y * 1000.0]),
                                     AREA_C, '')
        for i, e in enumerate(r.exclusions):
            self._add_series(f'excl_{i}', 'line', EXCL_C, 2.0)
            if edit:
                for j in range(len(e)):
                    self._add_handle(f'h_e_{i}_{j}', lambda room, i=i, j=j: self._m(room.exclusions[i][j]),
                                     lambda room, x, y, i=i, j=j: room.exclusions[i].__setitem__(j, [x * 1000.0, y * 1000.0]),
                                     EXCL_C, '')
        for i in range(len(r.barriers)):
            self._add_series(f'bar_{i}', 'line', BAR_C, 4.0)
            if edit:
                for j in (0, 1):
                    self._add_handle(f'h_b_{i}_{j}', lambda room, i=i, j=j: self._m(room.barriers[i][j]),
                                     lambda room, x, y, i=i, j=j: room.barriers[i].__setitem__(j, [x * 1000.0, y * 1000.0]),
                                     BAR_C, '')
        for st in r.stations:
            c = station_color(r, st.sid)
            self._add_series(f'scan_{st.sid}', 'line', c, 1.5, before='s_out')     # the room, under the live points
            self._add_series(f'fan_{st.sid}', 'line', tuple(int(v * 0.7) for v in c), 1.0)
            self._add_series(f'head_{st.sid}', 'line', c, 3.0)
            if locked:
                continue
            self._add_handle(f'h_st_{st.sid}',
                             lambda room, sid=st.sid: (room.station(sid).x / 1000.0, room.station(sid).y / 1000.0),
                             lambda room, x, y, sid=st.sid: (setattr(room.station(sid), 'x', x * 1000.0),
                                                             setattr(room.station(sid), 'y', y * 1000.0)),
                             c, st.sid, select=st.sid)
            if st.fan_span < 360.0:
                self._add_handle(f'h_fan_{st.sid}',
                                 lambda room, sid=st.sid: self._m(room.station(sid).fan_handle(FAN_HANDLE_MM)),
                                 lambda room, x, y, sid=st.sid: room.station(sid).set_fan_towards(x * 1000.0, y * 1000.0),
                                 c, '', select=st.sid)
        if r.ref:
            self._add_handle('h_ref', lambda room: self._m(room.ref),
                             lambda room, x, y: setattr(room, 'ref', [x * 1000.0, y * 1000.0]), REF_C, 'ref')
        for i, h in enumerate(r.hints):
            c = station_color(r, h['sid']) if r.station(h.get('sid')) else HINT_C
            self._add_series(f'hint_{i}', 'line', c, 1.5)
            if edit:
                self._add_handle(f'h_hint_{i}', lambda room, i=i: self._m((room.hints[i]['x'], room.hints[i]['y'])),
                                 lambda room, x, y, i=i: room.hints[i].update(x=x * 1000.0, y=y * 1000.0),
                                 c, f'sensor {h["sid"]} here' if h.get('sid') else 'a sensor here')

    # ------------------------------------------------ every frame
    @staticmethod
    def _layout(r):
        """What the plot items were built for: the room, its positions, circles and shapes."""
        return (r.name, tuple(s.sid for s in r.stations), len(r.hints), len(r.exclusions), len(r.barriers),
                r.has_area() and len(r.area))

    def stale(self):
        """The room changed since the plot items were built (a callback of the window runs in its own thread:
        a venue may be loaded in the middle of a frame); then nothing is drawn until they are rebuilt."""
        return self._layout(self.eng.room) != self.built

    def frame(self):
        if self.stale():
            self.state.rebuild = True
            return
        if self.unlock > 0:
            self.unlock -= 1
            if self.unlock == 0:
                dpg.set_axis_limits_auto('xaxis')
                dpg.set_axis_limits_auto('yaxis')
        if self.draft.active != self.handles_for_draft:
            self.state.rebuild = True                   # handles off while a draft takes clicks, on again after
        self._sync_handles()
        if self.check_undo:
            self.check_undo = False
            self.eng.push_undo(self.before)
            self.before = None
        self._draw_room()
        self._draw_draft()
        self._move_sim()
        self._draw_output_warning()
        self._draw_hover()

    # ------------------------------------------------ sensors under the mouse, one sensor alone
    def _sensor_at(self, px, py):
        """The position whose sensor is within SENSOR_PX of the plot point (metres), or None."""
        (x0, x1), w = dpg.get_axis_limits('xaxis'), max(dpg.get_item_rect_size('plot')[0], 1.0)
        pick = SENSOR_PX * (x1 - x0) / w
        best = min(self.eng.room.stations, key=lambda s: math.hypot(s.x / 1000.0 - px, s.y / 1000.0 - py),
                   default=None)
        if best is not None and math.hypot(best.x / 1000.0 - px, best.y / 1000.0 - py) <= pick:
            return best
        return None

    def describe(self, st):
        """'A: STL-27L on USB 1-3 (COM19), reference' for the label under the mouse."""
        rd = self.eng.readers.get(st.port) if st.port else None
        where = connections.describe(st.port, rd.device if rd and rd.connected else 'not connected') if st.port else 'no sensor'
        extra = ', reference' if st.sid == self.eng.room.primary_sid() else ''
        return f'{st.sid}: {st.model or "sensor"} on {where}{extra}' if st.port else f'{st.sid}: {where}{extra}'

    def _draw_hover(self):
        st = self._sensor_at(*dpg.get_plot_mouse_pos()) if self._over_plot() else None
        if st is None:
            dpg.configure_item('ann_hover', show=False)
        else:
            dpg.configure_item('ann_hover', default_value=(st.x / 1000.0, st.y / 1000.0), label=self.describe(st),
                               show=True)
        perf = self.eng.performance
        if perf.running:                                # seen also with the settings column closed
            x0, _ = dpg.get_axis_limits('xaxis')
            _, y1 = dpg.get_axis_limits('yaxis')
            secs = int(time.time() - perf.t0)
            dpg.configure_item('ann_perf', default_value=(x0, y1), show=True,
                               label=f'Performance {secs // 60}:{secs % 60:02d}')
        else:
            dpg.configure_item('ann_perf', show=False)
        solo = self.eng.room.station(self.state.solo)
        if solo is None:
            self.state.solo = None
            dpg.configure_item('ann_solo', show=False)
        else:
            x0, _ = dpg.get_axis_limits('xaxis')
            _, y1 = dpg.get_axis_limits('yaxis')
            dpg.configure_item('ann_solo', default_value=(x0, y1), show=True,
                               label=f'Only {solo.sid} shown: click an empty spot to show all')

    def _shown(self, sid):
        return self.state.solo is None or sid == self.state.solo

    def _draw_output_warning(self):
        """A red line in the top left corner of the map when the output is not reaching receivers, so it is seen
        also with the settings column closed (performance)."""
        ok, text = self.eng.output_status()
        if ok or text == 'Output: starting':
            dpg.configure_item('ann_output', show=False)
            return
        x0, _ = dpg.get_axis_limits('xaxis')
        _, y1 = dpg.get_axis_limits('yaxis')
        dpg.configure_item('ann_output', default_value=(x0, y1), label=text, show=True)

    def _move_sim(self):
        """Hands the simulated objects to the engine: at A, or on their way between A and B."""
        t = time.monotonic() - self.sim_t0
        pos, lx, ly = [], [], []
        for ta, tb in self.sim_points:
            a = [v * 1000.0 for v in dpg.get_value(ta)[:2]]
            if self.sim_move:
                b = [v * 1000.0 for v in dpg.get_value(tb)[:2]]
                pos.append(list(path_position(a, b, self.sim_speed_mps * 1000.0, self.sim_pause_s, t)))
                lx += [a[0] / 1000.0, b[0] / 1000.0, float('nan')]
                ly += [a[1] / 1000.0, b[1] / 1000.0, float('nan')]
            else:
                pos.append(a)
        self.eng.sim = pos
        moving = self.sim_move and pos
        dpg.set_value('l_sim', [lx, ly] if moving else [[], []])
        dpg.set_value('s_sim', [[p[0] / 1000.0 for p in pos], [p[1] / 1000.0 for p in pos]] if moving else [[], []])

    def _sync_handles(self):
        """Handles the user dragged go into the room; handles the room moved go into the plot."""
        moved = []
        for tag, (get, setf) in self.handles.items():
            cur = tuple(dpg.get_value(tag)[:2])
            last = self.last_set.get(tag)
            if last is not None and (abs(cur[0] - last[0]) > 1e-7 or abs(cur[1] - last[1]) > 1e-7):
                moved.append((setf, cur))
                self.last_set[tag] = cur
            else:
                m = get(self.eng.room)
                if last is None or abs(m[0] - last[0]) > 1e-7 or abs(m[1] - last[1]) > 1e-7:
                    dpg.set_value(tag, m)
                    self.last_set[tag] = m
            if dpg.does_item_exist(f'ann_{tag}'):
                dpg.configure_item(f'ann_{tag}', default_value=self.last_set[tag])
        if moved:
            def apply(room):
                for setf, (x, y) in moved:
                    setf(room, x, y)
            self.eng.edit(apply)

    def _scan_lines(self, r, st):
        key = (st.x, st.y, st.rot, st.flip, st.bg.learned_at if st.bg else None)
        cached = self._scans.get(st.sid)
        if cached is None or cached[0] != key:
            mx, my = r.scan_map(st)
            self._scans[st.sid] = (key, scan_line(mx, my, st.x, st.y))
        return self._scans[st.sid][1]

    def _draw_room(self):
        r = self.eng.room
        cur = self.state.selected(self.eng)
        all_scans = dpg.get_value('show_scans')
        m = self.eng.room_map
        if m is not self._map_drawn:                    # the walls of the venue, drawn when the map changes
            self._map_drawn = m
            mx, my = m.occupied_points() if m is not None else ([], [])
            dpg.set_value('s_map', [list(np.asarray(mx) / 1000.0), list(np.asarray(my) / 1000.0)])
        for st in r.stations:
            shown = self._shown(st.sid)
            if dpg.does_item_exist(f'scan_{st.sid}'):
                own = st.sid == self.state.solo or (m is None and st.sid == cur.sid)
                dpg.set_value(f'scan_{st.sid}', self._scan_lines(r, st) if shown and (all_scans or own) else [[], []])
            fx, fy = st.fan_outline(FAN_HANDLE_MM if st.fan_span < 360.0 else FAN_RING_MM)
            dpg.set_value(f'fan_{st.sid}', [[v / 1000.0 for v in fx], [v / 1000.0 for v in fy]] if shown else [[], []])
            hx, hy = st.to_map(np.array([0.0, 0.0]), np.array([0.0, HEAD_MM]))
            dpg.set_value(f'head_{st.sid}', [list(hx / 1000.0), list(hy / 1000.0)])
        if r.has_area() and dpg.does_item_exist('l_area'):
            pts = r.area + r.area[:1]
            dpg.set_value('l_area', [[p[0] / 1000.0 for p in pts], [p[1] / 1000.0 for p in pts]])
        corners = (r.area or []) + [p for e in r.exclusions for p in e]
        if dpg.does_item_exist('s_corners'):
            dpg.set_value('s_corners', [[p[0] / 1000.0 for p in corners], [p[1] / 1000.0 for p in corners]])
        for i, e in enumerate(r.exclusions):
            if dpg.does_item_exist(f'excl_{i}'):
                pts = e + e[:1]
                dpg.set_value(f'excl_{i}', [[p[0] / 1000.0 for p in pts], [p[1] / 1000.0 for p in pts]])
        for i, h in enumerate(r.hints):
            if dpg.does_item_exist(f'hint_{i}'):
                dpg.set_value(f'hint_{i}', circle(h['x'], h['y'], h['r']))
        for i, b in enumerate(r.barriers):
            if dpg.does_item_exist(f'bar_{i}'):
                dpg.set_value(f'bar_{i}', [[b[0][0] / 1000.0, b[1][0] / 1000.0], [b[0][1] / 1000.0, b[1][1] / 1000.0]])
        if r.ready():
            left, right = r.base_ends()
            _, u, n, _, _ = r.frame()
            dpg.set_value('l_base', [[left[0] / 1000.0, right[0] / 1000.0], [left[1] / 1000.0, right[1] / 1000.0]])
            mid = (left + right) / 2.0
            tipp = mid + n * ARROW_MM
            pts = [mid, tipp, tipp - n * WING_MM + u * WING_MM, tipp, tipp - n * WING_MM - u * WING_MM]
            dpg.set_value('l_arrow', [[p[0] / 1000.0 for p in pts], [p[1] / 1000.0 for p in pts]])
            dpg.configure_item('ann_left', default_value=self._m(left), show=True)
            bx, by = Grid.of(r, self.eng.s['cell_mm'])[0].outline()
            dpg.set_value('l_field', [[v / 1000.0 for v in bx], [v / 1000.0 for v in by]])
        else:
            for tag in ('l_base', 'l_arrow', 'l_field'):
                dpg.set_value(tag, [[], []])
            dpg.configure_item('ann_left', show=False)

    def _draw_draft(self):
        d = self.draft.points
        if self.draft.active and self.draft.needs_finish and d:
            pts = list(d)
            if dpg.is_item_hovered('plot'):
                mp = dpg.get_plot_mouse_pos()
                pts = pts + [[mp[0] * 1000.0, mp[1] * 1000.0]]
            dpg.set_value('l_draft', [[p[0] / 1000.0 for p in pts], [p[1] / 1000.0 for p in pts]])
            dpg.set_value('s_draft', [[p[0] / 1000.0 for p in d], [p[1] / 1000.0 for p in d]])
        elif self.draft.mode == 'hint' and d and dpg.is_item_hovered('plot'):
            mp = dpg.get_plot_mouse_pos()                   # the circle follows the mouse until the second click
            dpg.set_value('l_draft', circle(d[0][0], d[0][1], math.hypot(mp[0] * 1000.0 - d[0][0],
                                                                         mp[1] * 1000.0 - d[0][1])))
            dpg.set_value('s_draft', [[d[0][0] / 1000.0], [d[0][1] / 1000.0]])
        elif self.draft.active and d:
            dpg.set_value('l_draft', [[d[0][0] / 1000.0], [d[0][1] / 1000.0]])
            dpg.set_value('s_draft', [[p[0] / 1000.0 for p in d], [p[1] / 1000.0 for p in d]])
        else:
            dpg.set_value('l_draft', [[], []])
            dpg.set_value('s_draft', [[], []])

    def show(self, snap):
        """Live points of all positions with a sensor, what they see, and the field."""
        if self.stale():
            return
        self._draw_overlays(snap)
        diag = dpg.get_value('show_fg')
        px, py, fx, fy, gx, gy, ox, oy = [], [], [], [], [], [], [], []
        for sid, v in snap['views'].items():
            if not self._shown(sid):
                continue
            ok = v['valid']
            a = ok & ~v['fg'] & v['keep']           # background that counts: grey
            b = ok & v['fg'] & v['keep']            # foreground that counts: red (diagnosis)
            g = ok & v['fg'] & ~v['keep']           # foreground that does not count: dark red (diagnosis)
            c = ok & ~v['fg'] & ~v['keep']          # ignored: dark
            if not diag:                            # foreground is shown as the field; its points join the scan
                a, c = a | b, c | g
            px += list(v['mx'][a] / 1000.0)
            py += list(v['my'][a] / 1000.0)
            ox += list(v['mx'][c] / 1000.0)
            oy += list(v['my'][c] / 1000.0)
            if diag:
                fx += list(v['mx'][b] / 1000.0)
                fy += list(v['my'][b] / 1000.0)
                gx += list(v['mx'][g] / 1000.0)
                gy += list(v['my'][g] / 1000.0)
        dpg.set_value('s_pts', [px, py])
        dpg.set_value('s_fg_out', [gx, gy])
        dpg.set_value('s_fg', [fx, fy])
        dpg.set_value('s_out', [ox, oy])
        objs = snap['objects'] if diag else []
        dpg.set_value('s_obj', [[o['x'] / 1000.0 for o in objs], [o['y'] / 1000.0 for o in objs]])

    def _draw_overlays(self, snap):
        """Two images over the visible part of the map: what the sensors see (shadows stay dark) and the field
        as it is sent, red = occupancy, green = motion (both: yellow)."""
        x0, x1 = dpg.get_axis_limits('xaxis')
        y0, y1 = dpg.get_axis_limits('yaxis')
        xs = (x0 + (np.arange(OVERLAY_PX) + 0.5) * (x1 - x0) / OVERLAY_PX) * 1000.0
        ys = (y0 + (np.arange(OVERLAY_PX) + 0.5) * (y1 - y0) / OVERLAY_PX) * 1000.0
        gx, gy = np.meshgrid(xs, ys[::-1])              # texture row 0 is the top of the image
        room = self.eng.room

        reaches = {sid: v['reach'] for sid, v in snap['views'].items() if 'reach' in v and self._shown(sid)}
        if dpg.get_value('show_seen') and reaches:
            mask = np.zeros(gx.shape, bool)
            for sid, r in reaches.items():
                st = room.station(sid)
                if st is not None:
                    mask |= seen(st, r, gx, gy)
            img = np.zeros(gx.shape + (4,), np.float32)
            img[mask] = SEEN_RGBA
            dpg.set_value('seen_tex', img.ravel())
            dpg.configure_item('seen_img', bounds_min=(x0, y0), bounds_max=(x1, y1))
        else:
            dpg.configure_item('seen_img', bounds_min=(0.0, 0.0), bounds_max=(0.0, 0.0))

        g, occ, mot = snap.get('grid'), snap.get('occ'), snap.get('motion')
        if dpg.get_value('show_field') and g is not None and occ is not None and occ.shape == (g.rows, g.cols):
            cf, rf = g.to_cells(gx, gy)
            inside = (cf >= 0.0) & (cf < g.cols) & (rf >= 0.0) & (rf < g.rows)
            c = np.clip(cf.astype(int), 0, g.cols - 1)
            r = np.clip(rf.astype(int), 0, g.rows - 1)
            o = np.where(inside, occ[r, c], 0.0)
            m = np.where(inside, mot[r, c], 0.0)
            img = np.zeros(gx.shape + (4,), np.float32)
            img[..., 0], img[..., 1] = o, m
            img[..., 3] = np.maximum(o, m) * FIELD_ALPHA
            dpg.set_value('field_tex', img.ravel())
            dpg.configure_item('field_img', bounds_min=(x0, y0), bounds_max=(x1, y1))
        else:
            dpg.configure_item('field_img', bounds_min=(0.0, 0.0), bounds_max=(0.0, 0.0))

    # ------------------------------------------------ mouse
    @staticmethod
    def _over_plot():
        """The mouse is over the plot area, also over a drag handle (a handle takes the plot's hover)."""
        if not dpg.is_item_shown('plot'):
            return False
        (x0, y0), (w, h) = dpg.get_item_rect_min('plot'), dpg.get_item_rect_size('plot')
        mx, my = dpg.get_mouse_pos(local=False)
        return x0 <= mx < x0 + w and y0 <= my < y0 + h

    def on_press(self):
        self.before = self.eng.shapes()             # also on a drag handle, which takes the plot's hover
        if self._over_plot():
            self.press = (dpg.get_mouse_pos(local=False), dpg.get_plot_mouse_pos())
        else:
            self.press = None

    def on_release(self):
        self.check_undo = True                      # a drag may have changed a shape: compared next frame
        pr = self.press
        self.press = None
        if pr is None or not self._over_plot():
            return
        m = dpg.get_mouse_pos(local=False)
        if math.hypot(m[0] - pr[0][0], m[1] - pr[0][1]) < CLICK_PX:
            x_m, y_m = pr[1]
            if self.draft.active:
                if self.draft.click(x_m * 1000.0, y_m * 1000.0):
                    self.finish()
                return
            st = self._sensor_at(x_m, y_m)             # a click on a sensor shows it alone, elsewhere all again
            if st is not None:
                self.state.sel, self.state.solo = st.sid, st.sid
            else:
                self.state.solo = None

    def on_double_click(self):
        """Double click on a corner of the area or an exclusion deletes it; on an edge adds a corner there."""
        if self.draft.active or self.eng.performance.running or not dpg.is_item_shown('plot'):
            return
        (x0, y0), (w, h) = dpg.get_item_rect_min('plot'), dpg.get_item_rect_size('plot')
        mx, my = dpg.get_mouse_pos(local=False)
        if not (x0 <= mx < x0 + w and y0 <= my < y0 + h):
            return
        # The plot position is the last one the plot saw; over a corner handle it stops a few pixels short.
        px, py = dpg.get_plot_mouse_pos()
        ax0, ax1 = dpg.get_axis_limits('xaxis')
        pick = PICK_PX * (ax1 - ax0) * 1000.0 / max(w, 1.0)
        changed, why = self.eng.edit(lambda r: toggle_corner(r, (px * 1000.0, py * 1000.0), pick), undo=True)
        if changed:
            self.state.rebuild = True
        elif why:
            self.eng.notify(why, 'error')

    def finish(self):
        """Ends the draft: writes the shape into the room if it is complete."""
        if self.draft.complete():
            if self.eng.edit(self.draft.apply, undo=True):
                self.state.rebuild = True
            elif self.draft.error:
                self.eng.notify(self.draft.error, 'error')
        else:
            self.draft.cancel()

    # ------------------------------------------------ simulation
    def add_sim(self, a=None, b=None):
        """Adds a simulated object: point A (where it stands) and B (where it walks to with Move on), map mm.
        Without points it goes 1.5 m into the area from the base line (or in front of the sensor), B 2 m to the
        right of A."""
        k = len(self.sim_points)
        r = self.eng.room
        if r.ready():
            left, right = r.base_ends()
            _, u, n, _, _ = r.frame()
            length = float(np.hypot(*(right - left)))
        else:
            st = self.state.selected(self.eng)
            u = np.array(st.to_map(np.array([1.0]), np.array([0.0]))).ravel() - np.array([st.x, st.y])
            n = None
        if a is None:
            if n is not None:
                a = left + u * length * (0.3 + 0.2 * (k % 3)) + n * SIM_AHEAD_MM
            else:
                mx, my = st.to_map(np.array([(k - 1) * 500.0]), np.array([SIM_AHEAD_MM]))
                a = np.array([float(mx[0]), float(my[0])])
        a = np.array(a, float)
        b = a + u / max(float(np.hypot(*u)), 1e-9) * SIM_PATH_MM if b is None else np.array(b, float)
        ta = dpg.add_drag_point(parent='plot', default_value=(a[0] / 1000.0, a[1] / 1000.0), color=SIM_C + (255,),
                                thickness=2, label=f'sim {k + 1}', show_label=True)
        tb = dpg.add_drag_point(parent='plot', default_value=(b[0] / 1000.0, b[1] / 1000.0), color=SIM_C + (255,),
                                thickness=1, label=f'sim {k + 1} B', show_label=True, show=self.sim_move)
        self.sim_points.append((ta, tb))

    def clear_sim(self):
        for ta, tb in self.sim_points:
            dpg.delete_item(ta)
            dpg.delete_item(tb)
        self.sim_points.clear()

    def set_sim_move(self, on):
        """Move on: every object starts at A and walks to B and back; off: it stands at A."""
        self.sim_move = bool(on)
        self.sim_t0 = time.monotonic()
        for _, tb in self.sim_points:
            dpg.configure_item(tb, show=self.sim_move)

    @property
    def sim_count(self):
        return len(self.sim_points)

    # ------------------------------------------------ view
    def fit(self):
        """Shows the whole room: all scans, the positions, the area and the field."""
        r = self.eng.room
        xs, ys = [-3.0, 3.0], [-3.0, 3.0]
        for st in r.stations:
            mx, my = r.scan_map(st)
            if len(mx):
                xs += [float(np.percentile(mx, 2)) / 1000.0, float(np.percentile(mx, 98)) / 1000.0]
                ys += [float(np.percentile(my, 2)) / 1000.0, float(np.percentile(my, 98)) / 1000.0]
            xs.append(st.x / 1000.0)
            ys.append(st.y / 1000.0)
        if r.ready():
            bx, by = Grid.of(r, self.eng.s['cell_mm'])[0].outline()
            xs += [v / 1000.0 for v in bx]
            ys += [v / 1000.0 for v in by]
        if r.has_area():
            xs += [p[0] / 1000.0 for p in r.area]
            ys += [p[1] / 1000.0 for p in r.area]
        pad = 0.5
        dpg.set_axis_limits('xaxis', min(xs) - pad, max(xs) + pad)
        dpg.set_axis_limits('yaxis', min(ys) - pad, max(ys) + pad)
        self.unlock = 2
