"""The control panel on the right, along the work at a venue: 1 sensors, 2 venue, 3 measure the room,
4 set it up, 5 performance; below, advanced settings and tests."""
import time
import contextlib
import logging
import os

import dearpygui.dearpygui as dpg
import numpy as np

import connections
import port_scan
from room import Room
from settings import ADVANCED, FIELD, LIMITS

from .help import tip
from .theme import BAD, BAR_C, DIM, EXCL_C, OK, WARN

log = logging.getLogger(__name__)

ADVANCED_SLIDERS = [('tol_mm', 'Tolerance', '%.0f mm'), ('gap_mm', 'Blob gap', '%.0f mm'),
                    ('merge_mm', 'Merge distance', '%.0f mm')]
FIELD_SLIDERS = [('cell_mm', 'Cell size', '%.0f mm'),
                 ('field_fade_s', 'Motion fade', '%.2f s'), ('field_threshold', 'Motion threshold', '%.2f')]
NUDGES = (-5.0, -1.0, -0.1, 0.1, 1.0, 5.0)
MAIN_C, MAIN_HOVER_C, MAIN_ACTIVE_C = (40, 100, 180), (55, 125, 215), (30, 80, 150)   # main buttons
STOP_C, STOP_HOVER_C, STOP_ACTIVE_C = (170, 50, 45), (200, 65, 55), (140, 40, 35)    # Stop performance
AUTO_DETECT_S = 3.0         # after start, the sensors are detected once the readers had time to open their ports
CONFIRM_S = 4.0             # a delete or reset waits this long for the second click
SLIDER_LABEL_W = 150        # room right of a slider for its label
PREVIEW_MAX_H = 260         # pixels: the texture preview is at most this high


class Panel:
    def __init__(self, eng, state, draft, view, panel_w):
        self.eng, self.state, self.draft, self.view = eng, state, draft, view
        self.panel_w = panel_w
        self._ports = port_scan.list_ports()        # PortInfo per serial port
        self._scanner = None                        # port_scan.Scanner while a scan runs
        self._choices = {}                          # sensor choices of the selected position: label -> port
        self._combo_key = None                      # what the sensor choices were built for
        self._hint_key = ()                         # the circles' sensors the list was built for
        self._open_phases = {'ph_sensors'}          # the step that is open (accordion)
        self._t0 = time.monotonic()
        self._auto_detected = False
        self._confirm = {}                          # button tag -> time of the first click
        self._was_running = False                   # the performance state the panel was last set up for
        self._build()

    def _sel(self):
        return self.state.selected(self.eng)

    def _slider(self, key, label, fmt):
        """A slider bound to a setting, with the setting's limits."""
        lo, hi = LIMITS[key]
        if fmt is None:
            return tip(dpg.add_slider_int(label=label, tag=key, min_value=lo, max_value=hi, width=-SLIDER_LABEL_W,
                                          default_value=int(self.eng.s[key]), callback=self._on_setting, user_data=key), key)
        return tip(dpg.add_slider_float(label=label, tag=key, min_value=lo, max_value=hi, width=-SLIDER_LABEL_W,
                                        default_value=float(self.eng.s[key]), format=fmt,
                                        callback=self._on_setting, user_data=key), key)

    # ------------------------------------------------ build
    def _build(self):
        """The steps of setting up a venue, in the order they are done; each one a section, one open at a time.
        A step that is one action has a main button; what is rarely needed sits under Advanced in its step."""
        w = self.panel_w
        eng = self.eng
        self._main_theme = self._make_main_theme()
        self._stop_theme = self._make_main_theme(STOP_C, STOP_HOVER_C, STOP_ACTIVE_C)

        with self._phase('ph_sensors', '1  Sensors', 'Which sensors are plugged in, and whether they run. They are '
                                                     'detected when the bridge starts; detect again after plugging '
                                                     'one in.', open=True):
            self._main_button('Detect sensors', 'find_sensor', self._on_find_sensor, 'find')
            dpg.add_text('', tag='scan_text', wrap=w - 30)
            with self._advanced():
                tip(dpg.add_checkbox(label='Show all ports', tag='show_all', callback=self._fill_ports), 'show_all')
                dpg.add_text('', tag='all_ports', color=DIM, wrap=w - 50, show=False)
                dpg.add_text('', tag='sel_title_s', color=DIM)
                tip(dpg.add_combo([], tag='sensor_of', label='Sensor', width=-70, callback=self._on_sensor_of),
                    'sensor_of')
                tip(dpg.add_checkbox(label='Write quality log (CSV)', default_value=bool(eng.s['log_quality']),
                                     callback=self._on_setting, user_data='log_quality'), 'log')
                dpg.add_text('', tag='log_path', color=DIM, wrap=w - 50)

        with self._phase('ph_venue', '2  Venue', 'Everything below is saved per venue.'):
            tip(dpg.add_combo(Room.names(eng.rooms_dir), tag='room_combo', default_value=eng.room.name,
                              width=-1, callback=self._on_room), 'room')
            with dpg.group(horizontal=True):
                dpg.add_input_text(tag='new_room_name', hint='name of a new venue', width=220)
                tip(dpg.add_button(label='New venue', callback=self._on_new_room), 'new_room')
            with dpg.group(horizontal=True):
                tip(dpg.add_button(label='Reset this venue', tag='reset_room', callback=self._on_reset_room),
                    'reset_room')
                tip(dpg.add_button(label='Delete this venue', tag='delete_room', callback=self._on_delete_room),
                    'delete_room')

        with self._phase('ph_measure', '3  Measure room', 'All sensors measure the empty room at once; then they '
                                                          'are aligned with each other by themselves.'):
            self._slider('countdown_s', 'Countdown', '%.0f s')
            self._main_button('Measure room, then leave it', 'measure', lambda: eng.request('background'), 'learn')
            dpg.add_text('', tag='measure_text', wrap=w - 30)
            tip(dpg.add_button(label='Mark where a sensor stands (optional)', callback=lambda: self.draft.start('hint')),
                'hint')
            dpg.add_group(tag='hints')
            with self._advanced():
                tip(dpg.add_radio_button([], tag='pos_list', callback=self._on_select), 'positions')
                dpg.add_text('', tag='sel_title', color=DIM)
                tip(dpg.add_checkbox(label='Reference: the others are aligned to it', tag='primary',
                                     callback=self._on_primary), 'primary')
                tip(dpg.add_button(label='Align again', width=-1,
                                   callback=lambda: self.eng.align_position(self._sel().sid)), 'align_auto')
                with dpg.group(horizontal=True):
                    tip(dpg.add_input_float(label='X', tag='pos_x', width=110, step=0, format='%.2f m',
                                            on_enter=True, callback=self._on_xy, user_data='x'), 'xy')
                    tip(dpg.add_input_float(label='Y', tag='pos_y', width=110, step=0, format='%.2f m',
                                            on_enter=True, callback=self._on_xy, user_data='y'), 'xy')
                tip(dpg.add_slider_float(label='Rotation', tag='rot', min_value=-180, max_value=180,
                                         format='%.1f deg', callback=lambda s, v: self._set_rotation(v)), 'rotation')
                with dpg.group(horizontal=True):
                    for step in NUDGES:
                        tip(dpg.add_button(label=f'{step:+g}', callback=self._on_nudge, user_data=step), 'nudge')
                with dpg.group(horizontal=True):
                    tip(dpg.add_checkbox(label='Turn around reference', tag='pivot'), 'pivot')
                    tip(dpg.add_checkbox(label='Mirrored', tag='flip', callback=self._on_flip), 'flip')
                dpg.add_text('Reference object (e.g. a pole):', color=DIM)
                with dpg.group(horizontal=True):
                    tip(dpg.add_button(label='Place marker', callback=lambda: self.draft.start('ref')), 'ref_place')
                    tip(dpg.add_button(label='Snap position to marker', callback=self._on_snap), 'ref_snap')
                with dpg.group(horizontal=True):
                    tip(dpg.add_button(label='Sensor moved: new position', callback=self._on_moved), 'moved')
                    tip(dpg.add_button(label='Remove position', callback=self._on_remove_pos), 'remove_pos')

        with self._phase('ph_setup', '4  Set up room', 'Where the sensors look, and the area that goes to Arena.'):
            dpg.add_text('a) Where each sensor looks: click it in the map, then set its fan here and turn it with '
                         'the round handle in the map.', color=DIM, wrap=w - 30)
            dpg.add_text('', tag='fan_title')
            tip(dpg.add_slider_float(label='Fan', tag='fan', min_value=10, max_value=360,
                                     format='%.0f deg', callback=self._on_fan), 'fan')
            tip(dpg.add_slider_float(label='Ignore closer than', tag='near', min_value=3, max_value=200,
                                     format='%.0f cm', callback=self._on_near), 'near')
            dpg.add_text('b) The area that counts, then c) its base line (row 0 of the texture):', color=DIM,
                         wrap=w - 30)
            with dpg.group(horizontal=True):
                tip(dpg.add_button(label='Draw area', callback=lambda: self.draft.start('area')), 'area_draw')
                tip(dpg.add_button(label='Choose base line', callback=lambda: self.draft.start('base')), 'base_pick')
                tip(dpg.add_button(label='Undo (Ctrl+Z)', callback=self.undo), 'undo')
            dpg.add_text('In the map: drag a corner to move it, double-click an edge to add a corner, double-click a '
                         'corner to delete it.', color=DIM, wrap=w - 30)
            with self._advanced():
                with dpg.group(horizontal=True):
                    tip(dpg.add_button(label='Remove area', callback=self._on_area_clear), 'area_clear')
                    tip(dpg.add_checkbox(label='Move corners', tag='edit_points', default_value=True,
                                         callback=lambda: setattr(self.state, 'rebuild', True)), 'edit_points')
                dpg.add_text('Places where nothing counts, and walls the sensors do not look through:', color=DIM,
                             wrap=w - 50)
                with dpg.group(horizontal=True):
                    tip(dpg.add_button(label='Draw exclusion', callback=lambda: self.draft.start('exclude')), 'draw_excl')
                    tip(dpg.add_button(label='Draw barrier', callback=lambda: self.draft.start('barrier')), 'draw_bar')
                dpg.add_group(tag='shapes')
                for key, label, fmt in FIELD_SLIDERS:
                    self._slider(key, label, fmt)
                tip(dpg.add_button(label='Reset to recommended', callback=self._on_reset_fields), 'reset_fields')

        with self._phase('ph_perf', '5  Performance', 'Before the show: the bridge checks everything and locks '
                                                      'the setup. After it: a summary of what stood out.'):
            self._main_button('Start performance', 'perf_btn', self._on_perf, 'perf')
            dpg.add_text('', tag='perf_time', color=DIM)
            dpg.add_group(tag='perf_lines')
            tip(dpg.add_checkbox(label='Auto-correct moved sensors', default_value=bool(eng.s['auto_correct']),
                                 callback=self._on_setting, user_data='auto_correct'), 'auto_correct')
            tip(dpg.add_button(label='Open log folder', callback=self._on_logs), 'logs')
            tip(dpg.add_text('', tag='spout_text', wrap=w - 30), 'spout')
            with self._advanced():
                tip(dpg.add_text('Texture as sent (bottom = base line):', tag='tex_title', color=DIM), 'field')
                with dpg.texture_registry():
                    dpg.add_dynamic_texture(1, 1, [0.0, 0.0, 0.0, 1.0], tag='tex_prev')
                self._prev_size = (1, 1)
                dpg.add_group(tag='tex_holder')
                dpg.add_image('tex_prev', parent='tex_holder', tag='tex_img', width=1, height=1)
        dpg.add_text('The setup is locked during the performance: stop it to change something.', tag='locked_text',
                     color=WARN, wrap=w - 30, show=False)

        dpg.add_spacer(height=6)
        with dpg.collapsing_header(label='Advanced and tests', tag='ph_tests'):
            with dpg.group(indent=8):
                with dpg.tree_node(label='View'):
                    tip(dpg.add_checkbox(label='Show the field', tag='show_field', default_value=True), 'show_field')
                    tip(dpg.add_checkbox(label='Show what the sensors see (shadows stay dark)', tag='show_seen',
                                         default_value=True), 'show_seen')
                    tip(dpg.add_checkbox(label='Show the measurement of each sensor', tag='show_scans', default_value=False),
                        'show_scans')
                    tip(dpg.add_checkbox(label='Foreground points (diagnosis)', tag='show_fg', default_value=False),
                        'show_fg')
                    tip(dpg.add_slider_float(label='UI scale', min_value=LIMITS['ui_scale'][0],
                                             max_value=LIMITS['ui_scale'][1], default_value=float(eng.s['ui_scale']),
                                             format='%.2f', callback=self._on_scale), 'scale')
                with dpg.tree_node(label='Simulation'):
                    tip(dpg.add_text('Objects you drag in the map; they count like real foreground.', color=DIM,
                                     wrap=w - 60), 'sim')
                    with dpg.group(horizontal=True):
                        tip(dpg.add_button(label='Add object', callback=lambda: self.view.add_sim()), 'sim_add')
                        tip(dpg.add_button(label='Remove all', callback=lambda: self.view.clear_sim()), 'sim_clear')
                    tip(dpg.add_checkbox(label='Move between A and B', tag='sim_move', default_value=self.view.sim_move,
                                         callback=lambda s, a: self.view.set_sim_move(a)), 'sim_move')
                    tip(dpg.add_slider_float(label='Speed (m/s)', tag='sim_speed', default_value=self.view.sim_speed_mps,
                                             min_value=0.1, max_value=5.0, format='%.1f', width=200,
                                             callback=lambda s, a: setattr(self.view, 'sim_speed_mps',
                                                                           max(float(a), 0.0))), 'sim_speed')
                    tip(dpg.add_slider_float(label='Pause (s)', tag='sim_pause', default_value=self.view.sim_pause_s,
                                             min_value=0.0, max_value=60.0, format='%.0f', width=200,
                                             callback=lambda s, a: setattr(self.view, 'sim_pause_s',
                                                                           max(float(a), 0.0))), 'sim_pause')
                with dpg.tree_node(label='Detection'):
                    for key, label, fmt in ADVANCED_SLIDERS:
                        self._slider(key, label, fmt)
                    self._slider('min_pts', 'Min points', None)
                    tip(dpg.add_button(label='Reset to defaults', callback=self._on_reset_adv), 'reset_adv')

    PHASES = ('ph_sensors', 'ph_venue', 'ph_measure', 'ph_setup', 'ph_perf')

    @contextlib.contextmanager
    def _phase(self, tag, label, intro, open=False):
        """One step of the setup: a section that starts with one line saying what it is for."""
        with dpg.collapsing_header(label=label, tag=tag, default_open=open):
            with dpg.group(indent=8):
                dpg.add_text(intro, color=DIM, wrap=self.panel_w - 40)
                yield
            dpg.add_spacer(height=6)

    @contextlib.contextmanager
    def _advanced(self):
        """What a step rarely needs, folded away."""
        with dpg.tree_node(label='Advanced', default_open=False):
            yield

    def _main_button(self, label, tag, callback, help_key):
        """The one action of a step: wide, tall and coloured, so it is clear that it wants to be clicked."""
        tip(dpg.add_button(label=label, tag=tag, width=-1, height=38, callback=lambda: callback()), help_key)
        dpg.bind_item_theme(tag, self._main_theme)

    @staticmethod
    def _make_main_theme(c=None, hover=None, active=None):
        with dpg.theme() as th:
            with dpg.theme_component(dpg.mvButton):
                dpg.add_theme_color(dpg.mvThemeCol_Button, c or MAIN_C)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, hover or MAIN_HOVER_C)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, active or MAIN_ACTIVE_C)
                dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 4)
            with dpg.theme_component(dpg.mvButton, enabled_state=False):
                dpg.add_theme_color(dpg.mvThemeCol_Button, (70, 70, 80))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (70, 70, 80))
                dpg.add_theme_color(dpg.mvThemeCol_Text, (150, 150, 160))
        return th

    def _accordion(self):
        """One step open at a time: opening one closes the one that was open."""
        opened = [t for t in self.PHASES if dpg.get_value(t)]
        new = [t for t in opened if t not in self._open_phases]
        if new:
            for t in opened:
                if t != new[0]:
                    dpg.set_value(t, False)
            opened = [new[0]]
        self._open_phases = set(opened)

    # ------------------------------------------------ callbacks: rooms and positions
    def _on_room(self, sender, value):
        self.eng.load_room(value)
        self.state.sel = None
        self.state.rebuild = True
        self.view.fit()

    def _on_new_room(self):
        name = dpg.get_value('new_room_name')
        if self.eng.new_room(name):
            dpg.set_value('new_room_name', '')
            self.state.sel = None
            self.state.rebuild = True
            self.view.fit()
        else:
            self.eng.notify('Room name empty or already used.', 'error')

    CONFIRM_LABELS = {'reset_room': ('Reset this venue', 'Click again: reset everything'),
                      'delete_room': ('Delete this venue', 'Click again: delete it')}

    def _confirmed(self, tag):
        """True on the second click within CONFIRM_S; the first click asks for it on the button."""
        t = self._confirm.get(tag)
        if t is not None and time.monotonic() - t < CONFIRM_S:
            self._confirm.pop(tag)
            dpg.configure_item(tag, label=self.CONFIRM_LABELS[tag][0])
            return True
        self._confirm[tag] = time.monotonic()
        dpg.configure_item(tag, label=self.CONFIRM_LABELS[tag][1])
        return False

    def _confirm_frame(self):
        for tag, t in list(self._confirm.items()):
            if time.monotonic() - t >= CONFIRM_S:
                self._confirm.pop(tag)
                dpg.configure_item(tag, label=self.CONFIRM_LABELS[tag][0])

    def _on_reset_room(self):
        if self._confirmed('reset_room'):
            self.eng.reset_room()
            self.state.sel = None
            self.state.rebuild = True
            self.view.fit()

    def _on_delete_room(self):
        if self._confirmed('delete_room'):
            name = self.eng.room.name
            if self.eng.delete_room(name):
                self.eng.notify(f'Venue {name} deleted; now {self.eng.room.name}.', 'ok')
                self.state.sel = None
                self.state.rebuild = True
                self.view.fit()

    # ------------------------------------------------ the performance
    LOCKED = ('ph_sensors', 'ph_venue', 'ph_measure', 'ph_setup')

    def _on_perf(self):
        perf = self.eng.performance
        if perf.running:
            self._show_lines(self.eng.stop_performance())
        else:
            self.draft.cancel()
            self._show_lines(self.eng.start_performance())
        self._perf_state(force=True)
        self.state.rebuild = True                   # handles off while it runs, on again after

    def _show_lines(self, lines):
        """The check list or the summary, one coloured line each."""
        dpg.delete_item('perf_lines', children_only=True)
        colours = {'ok': OK, 'warn': WARN, 'bad': BAD}
        for level, text in lines:
            dpg.add_text(text, parent='perf_lines', color=colours.get(level, DIM), wrap=self.panel_w - 40)

    def _perf_state(self, force=False):
        """While a performance runs: steps 1 to 4 hidden, step 5 open, the button stops it."""
        running = self.eng.performance.running
        if running:
            secs = int(time.time() - self.eng.performance.t0)
            dpg.set_value('perf_time', f'Running for {secs // 60}:{secs % 60:02d} min.')
        elif force:
            dpg.set_value('perf_time', '')
        if not force and running == self._was_running:
            return
        self._was_running = running
        for tag in self.LOCKED:
            dpg.configure_item(tag, show=not running)
        dpg.configure_item('locked_text', show=running)
        dpg.configure_item('perf_btn', label='Stop performance' if running else 'Start performance')
        dpg.bind_item_theme('perf_btn', self._stop_theme if running else self._main_theme)
        if running:
            dpg.set_value('ph_perf', True)

    def _on_logs(self):
        path = self.eng.quality.log_dir
        try:
            os.startfile(path)                      # Windows: opens the folder in the Explorer
        except (AttributeError, OSError) as e:
            self.eng.notify(f'Cannot open {path}: {e}', 'error')

    def _on_select(self, sender, value):
        self.state.sel = value.split(' ', 1)[0]

    def _on_moved(self):
        new = self.eng.add_position(self._sel().sid)
        self.state.sel = new.sid
        self.state.rebuild = True
        self.eng.notify(f'{new.name} created and holds the sensor. Measure the room again (step 3).', 'ok')

    def _on_remove_pos(self):
        if self.eng.remove_position(self._sel().sid):
            self.state.sel = None
            self.state.rebuild = True
        else:
            self.eng.notify('The last position cannot be removed.', 'error')

    def _on_primary(self, sender, value):
        st = self._sel()
        r = self.eng.room
        if value:
            self.eng.set_primary(st.sid)
        elif r.primary_sid() == st.sid:
            dpg.set_value('primary', True)          # one position is always the reference: choose another one
            self.eng.notify('One position is always the reference: tick it at another position instead.')

    def _on_hint_sensor(self, sender, value, i):
        sid = None if value == 'any' else value
        self.eng.edit(lambda r: r.hints[i].update(sid=sid))
        self.state.rebuild = True

    def _on_remove_hint(self, sender, app_data, i):
        self.eng.edit(lambda r: r.hints.__delitem__(i), undo=True)
        self.state.rebuild = True

    def _on_xy(self, sender, value, axis):
        sid = self._sel().sid
        self.eng.edit(lambda r: setattr(r.station(sid), axis, float(value) * 1000.0))

    def _set_rotation(self, value):
        sid = self._sel().sid
        pivot = self.eng.room.ref if dpg.get_value('pivot') and self.eng.room.ref else None
        self.eng.edit(lambda r: r.rotate_station(r.station(sid), float(value), pivot))

    def _on_nudge(self, sender, app_data, step):
        self._set_rotation(self._sel().rot + step)

    def _on_flip(self, sender, value):
        sid = self._sel().sid
        self.eng.edit(lambda r: setattr(r.station(sid), 'flip', bool(value)))

    def _on_fan(self, sender, value):
        sid = self._sel().sid
        self.eng.edit(lambda r: setattr(r.station(sid), 'fan_span', float(value)))

    def _on_near(self, sender, value):
        sid = self._sel().sid
        self.eng.edit(lambda r: setattr(r.station(sid), 'near_mm', float(value) * 10.0))

    def _on_snap(self):
        st = self._sel()
        if self.eng.room.ref is None:
            self.eng.notify('Place the reference marker first.', 'error')
            return
        if self.eng.edit(lambda r: r.snap_to_reference(r.station(st.sid))):
            self.eng.notify(f'{st.name} snapped to the reference. Now turn it until the walls match.', 'ok')
        else:
            self.eng.notify('No free-standing object found near the marker in this scan. Drag the position '
                            'closer and try again.', 'error')

    # ------------------------------------------------ callbacks: area, base line, shapes
    def _on_area_clear(self):
        self.eng.edit(lambda r: (setattr(r, 'area', None), setattr(r, 'base', None)), undo=True)
        self.state.rebuild = True

    def _on_remove_shape(self, sender, app_data, what):
        kind, i = what
        self.eng.edit(lambda r: (r.exclusions if kind == 'excl' else r.barriers).__delitem__(i), undo=True)
        self.state.rebuild = True

    def undo(self, *_):
        if self.draft.active:
            self.draft.cancel()
            return
        if self.eng.performance.running:
            self.eng.notify('The setup is locked during the performance.')
            return
        if self.eng.undo():
            self.state.rebuild = True
        else:
            self.eng.notify('Nothing to undo.')

    # ------------------------------------------------ callbacks: settings, output, sensor, display
    def _on_setting(self, sender, value, key):
        self.eng.set(key, value)

    def _on_reset_fields(self):
        self.eng.reset(FIELD)
        for k in FIELD:
            dpg.set_value(k, self.eng.s[k])

    def _on_reset_adv(self):
        self.eng.reset(ADVANCED)
        for k in ADVANCED:
            dpg.set_value(k, self.eng.s[k])

    # ------------------------------------------------ the sensors: search, assignment, the sensor of a position
    NONE = 'none'

    @staticmethod
    def _sensor_label(conn, device, model):
        """'STL-27L on USB 1-3 (COM21)': what the sensor is and where it is plugged in."""
        return f'{model or "sensor"} on {connections.describe(conn, device or "not connected")}'

    def _sensor_items(self, st):
        """Choices for the sensor of position st, as {label: port name or None}: none, its own sensor, the
        sensors found by the last search, and every port when Show all ports is ticked."""
        show_all = dpg.does_item_exist('show_all') and dpg.get_value('show_all')
        choices = {self.NONE: None}
        own = self._own_label(st)
        if st.port:
            choices[own] = ''                                   # already its sensor: choosing it changes nothing
        for p in self._ports:
            if p.sensor:
                choices.setdefault(self._sensor_label(connections.of_device(p.device), p.device, p.model), p.device)
            elif show_all:
                choices.setdefault(p.label(), p.device)
        return choices

    def _own_label(self, st):
        if not st.port:
            return self.NONE
        rd = self.eng.readers.get(st.port)
        return self._sensor_label(st.port, rd.device if rd and rd.connected else None, st.model)

    def _on_sensor_of(self, sender, value):
        st = self._sel()
        device = self._choices.get(value)
        if value == self.NONE:
            self.eng.set_port(st.sid, None)
        elif device:
            self.eng.set_port(st.sid, device)
        self.state.rebuild = True

    def _fill_ports(self, *_):
        show = dpg.get_value('show_all')
        dpg.configure_item('all_ports', show=show)
        if show:
            self._ports = self._ports or port_scan.list_ports()
            dpg.set_value('all_ports', '\n'.join(p.label() for p in self._ports) or 'No serial ports.')
        self._sensor_combo(force=True)

    def _on_find_sensor(self):
        if self._scanner and not self._scanner.done:
            return
        self._ports = port_scan.list_ports()
        in_use = {rd.device: rd.model if rd.packets > 0 else '' for rd in list(self.eng.readers.values()) if rd.device}
        self._scanner = port_scan.Scanner(self._ports, in_use)
        self._scanner.start()
        dpg.configure_item('find_sensor', enabled=False)

    def _scan_frame(self):
        sc = self._scanner
        if sc is None:
            return
        if not sc.done:
            dpg.set_value('scan_text', f'Listening on {sc.current or "the ports"} ...')
            return
        self._scanner = None
        dpg.configure_item('find_sensor', enabled=True)
        found = sc.found
        if not found:
            dpg.set_value('scan_text', f'No sensor found on {len(sc.ports)} ports. Check that each sensor has power '
                                       'and spins, and its USB cable (Advanced: Show all ports).')
            dpg.configure_item('scan_text', color=BAD)
            self._fill_ports()
            return
        done = self.eng.assign_sensors([(p.device, p.model) for p in found if p.state == 'sensor'])
        held = {s.port: s.sid for s in self.eng.room.stations if s.port}
        lines = []
        for p in found:
            conn = connections.of_device(p.device)
            new = next((n for _, c, n in done if c == conn), None)
            how = ' (new position)' if new else (' (assigned now)' if new is False else '')
            lines.append(f'{held.get(conn, "?")}: {self._sensor_label(conn, p.device, p.model)}{how}')
        lines.sort()
        dpg.set_value('scan_text', f'{len(found)} sensor{"" if len(found) == 1 else "s"} found:\n' + '\n'.join(lines))
        dpg.configure_item('scan_text', color=OK)
        if done:
            self.state.sel = done[-1][0]
            self.state.rebuild = True
            self.eng.notify(f'{len(done)} sensor{"" if len(done) == 1 else "s"} added. Next: Measure room (step 3).',
                            'ok')
        self._fill_ports()

    def _on_scale(self, sender, value):
        dpg.set_global_font_scale(value)
        self.eng.set('ui_scale', value)

    # ------------------------------------------------ lists that depend on the room
    def rebuild(self):
        r = self.eng.room
        names = [f'{s.sid}  {s.name}' + ('  (sensor)' if s.port else '  (no sensor)') for s in r.stations]
        cur = self._sel()
        dpg.configure_item('pos_list', items=names)
        dpg.set_value('pos_list', next((n for n in names if n.split(' ', 1)[0] == cur.sid), names[0]))
        dpg.delete_item('shapes', children_only=True)
        for i, e in enumerate(r.exclusions):
            with dpg.group(horizontal=True, parent='shapes'):
                dpg.add_text(f'Exclusion {i + 1} ({len(e)} corners)', color=EXCL_C)
                dpg.add_button(label='remove', small=True, callback=self._on_remove_shape, user_data=('excl', i))
        for i in range(len(r.barriers)):
            with dpg.group(horizontal=True, parent='shapes'):
                dpg.add_text(f'Barrier {i + 1}', color=BAR_C)
                dpg.add_button(label='remove', small=True, callback=self._on_remove_shape, user_data=('bar', i))
        dpg.delete_item('hints', children_only=True)
        choices = ['any'] + [s.sid for s in r.stations if s.sid != r.primary_sid()]
        for i, h in enumerate(r.hints):
            with dpg.group(horizontal=True, parent='hints'):
                dpg.add_text(f'Circle {i + 1}: sensor', color=DIM)
                dpg.add_combo(choices, default_value=h.get('sid') or 'any', width=70, callback=self._on_hint_sensor,
                              user_data=i)
                dpg.add_button(label='remove', small=True, callback=self._on_remove_hint, user_data=i)
        self._hint_key = tuple(h.get('sid') for h in r.hints)
        dpg.configure_item('room_combo', items=Room.names(self.eng.rooms_dir))
        dpg.set_value('room_combo', r.name)

    # ------------------------------------------------ every frame
    def frame(self):
        self._perf_state()
        self._accordion()
        self._confirm_frame()
        if not self._auto_detected and time.monotonic() - self._t0 > AUTO_DETECT_S:
            self._auto_detected = True
            self._on_find_sensor()
        self._scan_frame()
        st = self._sel()
        dpg.set_value('sel_title', f'Position {st.sid} (click a sensor in the map to choose another):')
        dpg.set_value('sel_title_s', f'Position {st.sid} (click a sensor in the map to choose another):')
        dpg.set_value('fan_title', f'Sensor {st.sid}:')
        self._measure_text()
        self._sensor_combo()
        dpg.set_value('primary', self.eng.room.primary_sid() == st.sid)
        if tuple(h.get('sid') for h in self.eng.room.hints) != self._hint_key:
            self.state.rebuild = True                   # an alignment found which sensor stands in a circle
        for tag, val in (('pos_x', st.x / 1000.0), ('pos_y', st.y / 1000.0), ('rot', st.rot),
                         ('fan', st.fan_span), ('near', st.near_mm / 10.0), ('flip', st.flip)):
            if not dpg.is_item_active(tag):
                dpg.set_value(tag, val)
        has_handle = f'h_fan_{st.sid}' in self.view.handles
        if (st.fan_span < 360.0) != has_handle:
            self.state.rebuild = True
        sp = self.eng.spout
        ok, text = self.eng.output_status()
        frames = f' {sp.frames} frames sent.' if sp is not None else ''
        dpg.set_value('spout_text', text + '.' + frames)
        dpg.configure_item('spout_text', color=OK if ok else BAD)

    def _measure_text(self):
        """One line per position with a sensor: measured, the reference, aligned and how well."""
        r = self.eng.room
        primary = r.primary_sid()
        lines, worst = [], OK
        for st in r.stations:
            if not st.port and (st.bg is None or not st.bg.ok):
                continue
            if st.bg is None or not st.bg.ok:
                lines.append(f'{st.sid}: not measured yet')
                worst = BAD if worst is BAD else WARN
                continue
            when = time.strftime('%d.%m. %H:%M', time.localtime(st.bg.learned_at)) if st.bg.learned_at else '?'
            text, level = ('reference', 'ok') if st.sid == primary else self.eng.align_info.get(
                st.sid, ('placed as before', 'ok'))
            lines.append(f'{st.sid}: measured {when}, {text}')
            if level == 'error':
                worst = BAD
            elif level == 'warn' and worst is OK:
                worst = WARN
        dpg.set_value('measure_text', '\n'.join(lines) or 'No sensor yet: step 1.')
        dpg.configure_item('measure_text', color=worst if lines else BAD)

    def _sensor_combo(self, force=False):
        """The sensor choice shows the selected position's sensor; rebuilt when the selection or ports change."""
        st = self._sel()
        rd = self.eng.readers.get(st.port) if st.port else None
        key = (st.sid, st.port, st.model, rd.device if rd else None, rd.connected if rd else None,
               tuple(p.label() for p in self._ports),
               bool(dpg.get_value('show_all')))
        if (force or key != self._combo_key) and not dpg.is_item_active('sensor_of'):
            self._combo_key = key
            self._choices = self._sensor_items(st)
            dpg.configure_item('sensor_of', items=list(self._choices))
            dpg.set_value('sensor_of', self._own_label(st))

    def show(self, snap):
        """The texture as it was last sent, row 0 (on the base line) at the bottom, with its true proportions."""
        tex = self.eng.last_tex
        if tex is None:
            return
        h, w = tex.shape[:2]
        if (w, h) != self._prev_size:                   # a new size needs a new texture of that size
            self._prev_size = (w, h)
            scale = min((self.panel_w - 40) / w, PREVIEW_MAX_H / h)
            dw, dh = max(int(w * scale), 1), max(int(h * scale), 1)
            self._prev_idx = ((np.arange(dh) * h // dh)[::-1], np.arange(dw) * w // dw)   # nearest, row 0 at the bottom
            dpg.delete_item('tex_img')
            dpg.delete_item('tex_prev')
            with dpg.texture_registry():
                dpg.add_dynamic_texture(dw, dh, [0.0] * (dw * dh * 4), tag='tex_prev')
            dpg.add_image('tex_prev', parent='tex_holder', tag='tex_img', width=dw, height=dh)
            dpg.set_value('tex_title', f'Texture as sent, {w} x {h} pixels (bottom = base line):')
        rows, cols = self._prev_idx
        dpg.set_value('tex_prev', (tex[rows][:, cols].astype(np.float32) / 255.0).ravel())
