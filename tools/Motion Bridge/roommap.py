"""The room map: one map of the venue, made from the empty-room measurements of all sensors together.

Measuring the room gives each sensor a scan of the empty room from where it stands; aligned, these
scans describe the same walls. The room map puts them into one grid in the map frame:

- occupied: a wall, a column, furniture: something one of the sensors saw in the empty room;
- free: a ray of a sensor passed through on its way to a wall, so nothing stands there;
- unknown: no sensor saw it (behind walls, in shadows, outside the reach).

The room map is the fixed part of the setup: it stays as measured until the room is measured again.
What changes in the room during a show (a box put down, a chair moved, someone standing still) goes into a
change layer beside it: a cell that a well-placed sensor sees occupied for ABSORB_S, where the measured map
has no wall, is added; an added cell not seen for ABSORB_S is taken away again. Locating uses both, the
measured walls never move (a fixed base map and a layer of changes, as in long-term mapping: Biber and
Duckett; Lazaro et al.; Dominguez et al. found that fixed structure keeps the map from drifting). Only
sensors that fit the map write to the layer, so a sensor in the wrong place cannot draw the map after it.

The same sensors also carve free space: a cell a ray passed through on its way to what it hit is free
(free-space carving, as change detection against a map does it: Dynablox; KITTI-360). Only free is written,
never occupied, and never over a measured wall. A sensor found at a new place reads its empty room from
the map (expected()): a ray ends at the first cell that is not known to be free, a wall or space nobody
has seen. What lies in known free space is foreground; what lies in unknown space is not decided (as in
change detection against a map: a return in space known to be free is new, one in unknown space is
uncertain), until a ray has passed there.
The sensors are not fixed: a sensor can be located in the map wherever it stands (localization, as a
robot finds itself in a known map), and what it should see from there can be read from the map.

A distance field gives for every cell the distance to the nearest occupied cell (up to DIST_MAX_MM): a
scan lies on the map where its points have small distances, which makes matching a scan to the map one
lookup per point. Between cell centres the distance is interpolated (bilinear), so the cell size does not
limit how exactly a scan can be placed (as in distance-function maps, Hector SLAM).

Each sensor is the authority on its own surroundings: within OWN_MM of a sensor the map takes only what
that sensor sees itself. What the others see there is its housing, its stand, its cables, which move with
it and which they see from another side; taken into the map, they would stand in the sensor's own view.
"""
import math

import numpy as np

CELL_MM = 25.0              # size of a map cell
MARGIN_MM = 1000.0          # the map reaches this far beyond everything seen
DIST_MAX_MM = 500.0         # the distance field counts up to here; farther counts as this
OWN_MM = 700.0              # within this of a sensor the map takes only what that sensor sees itself
FREE_GAP_MM = 0.0           # a ray is free up to the wall it hits (the wall's cell is then marked occupied)
FAR_MM = 8000.0             # a direction without a return is open this far (as scene.FAR_MM)
GAP_PASSES, GAP_NEIGHBOURS = 3, 5               # closing the unknown gaps between far rays
RANGE_MM = 12000.0          # how far expected() follows a ray

ABSORB_S = 10.0             # a change that lasts this long goes into the change layer (set by the user)
HIT_GAP_S = 3.0             # a cell not hit for this long starts counting again (the ring buffer's length)

UNKNOWN, FREE, OCCUPIED = 0, 1, 2


class RoomMap:
    def __init__(self, x0, y0, cell, state):
        self.x0, self.y0, self.cell = float(x0), float(y0), float(cell)
        self.state = state                          # uint8 rows x cols: UNKNOWN, FREE, OCCUPIED
        self._dist = None
        self._base_dist = None
        self.added = np.zeros(state.shape, bool)   # the change layer: cells added during the show
        self.carved = np.zeros(state.shape, bool)  # cells rays passed through during the show (free)
        self._first = np.full(state.shape, np.nan)  # time a cell outside the measured walls was first hit
        self._last = np.full(state.shape, np.nan)   # time it was last hit

    @property
    def shape(self):
        return self.state.shape

    # ------------------------------------------------ making it
    @classmethod
    def build(cls, stations, cell=CELL_MM):
        """The map from the measured stations (their empty-room scans at their places), or None."""
        scans = []
        for st in stations:
            if st.bg is None or not st.bg.ok:
                continue
            ang = (np.arange(len(st.bg.dist)) + 0.5) * (360.0 / len(st.bg.dist))
            scans.append((st, ang, st.bg.dist))
        if not scans:
            return None
        walls, ends = [], []
        for st, ang, dist in scans:
            ok = np.isfinite(dist)
            far = np.where(ok, dist, FAR_MM)            # without a return the room counts as open to FAR_MM
            ex, ey = st.to_map(far * np.sin(np.radians(ang)), far * np.cos(np.radians(ang)))
            ends.append((ex, ey))
            ang, dist = ang[ok], dist[ok]
            sx, sy = dist * np.sin(np.radians(ang)), dist * np.cos(np.radians(ang))
            mx, my = st.to_map(sx, sy)
            keep = np.ones(len(mx), bool)
            for other in stations:
                if other is not st:
                    keep &= np.hypot(mx - other.x, my - other.y) > OWN_MM
            walls.append((mx[keep], my[keep]))
        allx = np.concatenate([w[0] for w in walls] + [e[0] for e in ends] + [np.array([st.x for st, _, _ in scans])])
        ally = np.concatenate([w[1] for w in walls] + [e[1] for e in ends] + [np.array([st.y for st, _, _ in scans])])
        x0, y0 = allx.min() - MARGIN_MM, ally.min() - MARGIN_MM
        cols = int(math.ceil((allx.max() + MARGIN_MM - x0) / cell))
        rows = int(math.ceil((ally.max() + MARGIN_MM - y0) / cell))
        m = cls(x0, y0, cell, np.zeros((rows, cols), np.uint8))
        for st, ang, dist in scans:                 # free first: the rays from each sensor to its walls
            m._mark_free(st, ang, dist)
        for mx, my in walls:                        # then the walls, which win over a ray that grazed them
            c, r, inside = m.cells(mx, my)
            m.state[r[inside], c[inside]] = OCCUPIED
        m._close_gaps()
        return m

    def _mark_free(self, st, ang, dist):
        """Free along each ray up to just short of its wall; a ray without a return is free up to FAR_MM, as
        the measurement treats it (anything there counts as foreground)."""
        step = self.cell / 2.0
        reach = np.where(np.isfinite(dist), dist - FREE_GAP_MM, FAR_MM)
        n = np.maximum((reach / step).astype(int), 0)
        if not n.sum():
            return
        k = np.concatenate([np.arange(v) for v in n]) * step           # distances along each ray
        a = np.repeat(np.radians(ang), n)
        mx, my = st.to_map(k * np.sin(a), k * np.cos(a))
        c, r, inside = self.cells(mx, my)
        self.state[r[inside], c[inside]] = FREE

    def _close_gaps(self):
        """Far from a sensor its rays (every 0.5 degree) lie further apart than a cell: unknown cells between
        free ones would stop a ray from elsewhere. An unknown cell with most of its neighbours free is free."""
        for _ in range(GAP_PASSES):
            free = np.pad(self.state == FREE, 1).astype(np.uint8)
            n = sum(free[1 + dr:1 + dr + self.shape[0], 1 + dc:1 + dc + self.shape[1]]
                    for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc)
            fill = (self.state == UNKNOWN) & (n >= GAP_NEIGHBOURS)
            if not fill.any():
                break
            self.state[fill] = FREE

    def expected(self, st, model=''):
        """What the sensor of position st should see of the empty room from where it stands now: per 0.5 degree
        direction the distance to the first cell that is not free (a wall, or the edge of what is known),
        as a Background (scene.py). Anything at or beyond it is background; only what is closer, in space the
        map knows to be free, can be foreground. The noise per direction is the datasheet's STD of the sensor
        model at that distance."""
        import lidar
        from scene import BINS, Background
        ang = np.radians((np.arange(BINS) + 0.5) * (360.0 / BINS))
        step = self.cell / 2.0
        k = np.arange(1, int(RANGE_MM / step) + 1) * step                  # distances along a ray
        sx, sy = np.outer(np.sin(ang), k), np.outer(np.cos(ang), k)        # BINS x steps, sensor frame
        mx, my = st.to_map(sx, sy)
        c, r, inside = self.cells(mx, my)
        free = np.zeros(c.shape, bool)
        free[inside] = self.known_free()[r[inside], c[inside]]
        stop = ~free
        first = np.where(stop.any(axis=1), stop.argmax(axis=1), len(k) - 1)
        bg = Background('')
        bg.dist = k[first].astype(np.float32)
        bg.noise = lidar.std_mm(model, bg.dist).astype(np.float32)
        bg.learned_at = None
        return bg

    # ------------------------------------------------ reading it
    def cells(self, mx, my):
        """(col, row, inside) of map points (mm)."""
        c = np.floor((np.asarray(mx, float) - self.x0) / self.cell).astype(int)
        r = np.floor((np.asarray(my, float) - self.y0) / self.cell).astype(int)
        inside = (c >= 0) & (c < self.shape[1]) & (r >= 0) & (r < self.shape[0])
        return c, r, inside

    @property
    def dist(self):
        """Distance (mm) of every cell to the nearest occupied cell, measured or added, at most DIST_MAX_MM."""
        if self._dist is None:
            self._dist = distance_field((self.state == OCCUPIED) | self.added, self.cell, DIST_MAX_MM)
        return self._dist

    @property
    def base_dist(self):
        """The distance field of the measured walls alone."""
        if self._base_dist is None:
            self._base_dist = distance_field(self.state == OCCUPIED, self.cell, DIST_MAX_MM)
        return self._base_dist

    def carve(self, sx, sy, mx, my, sig):
        """Marks the cells between a sensor at (sx, sy) and each of its points (map, mm) as free, up to MATCH_SIGMA
        scatters short of the point (the surface it hit is not free). Measured walls stay walls."""
        from revwatch import MATCH_SIGMA
        dx, dy = np.asarray(mx, float) - sx, np.asarray(my, float) - sy
        reach = np.hypot(dx, dy) - MATCH_SIGMA * np.asarray(sig, float)
        step = self.cell / 2.0                      # two samples per cell, as _mark_free: no cell skipped
        n = np.maximum((reach / step).astype(int), 0)
        if not n.sum():
            return
        k = np.concatenate([np.arange(v) for v in n]) * step
        f = np.repeat(1.0 / np.maximum(np.hypot(dx, dy), 1e-9), n)
        px, py = sx + np.repeat(dx, n) * f * k, sy + np.repeat(dy, n) * f * k
        c, r, inside = self.cells(px, py)
        c, r = c[inside], r[inside]
        keep = self.state[r, c] != OCCUPIED
        self.carved[r[keep], c[keep]] = True

    def known_free(self):
        """Cells known to be free: free when measured, or carved since."""
        return ((self.state == FREE) | self.carved) & ~self.added

    def note(self, mx, my, sig, t):
        """Takes the points (map, mm) of a revolution of a well-placed sensor and their scatter sig (mm): points
        off the measured walls (farther than MATCH_SIGMA scatters) count toward the change layer. Returns True
        when the layer changed."""
        from revwatch import MATCH_SIGMA
        d = self.distance(mx, my, self.base_dist)
        off = d > MATCH_SIGMA * sig
        c, r, inside = self.cells(np.asarray(mx)[off], np.asarray(my)[off])
        c, r = c[inside], r[inside]
        stale = np.isfinite(self._last) & (t - self._last > HIT_GAP_S)
        self._first[stale] = np.nan                 # not hit for a while: it starts counting again
        new = np.isnan(self._first[r, c])
        self._first[r[new], c[new]] = t
        self._last[r, c] = t
        grown = np.isfinite(self._first) & (t - self._first >= ABSORB_S) & ~self.added & (self.state != OCCUPIED)
        gone = self.added & (~np.isfinite(self._last) | (t - np.nan_to_num(self._last, nan=-np.inf) >= ABSORB_S))
        if grown.any() or gone.any():
            self.added |= grown
            self.added &= ~gone
            self._dist = None
            return True
        return False

    def clear_changes(self):
        self.added[:] = False
        self.carved[:] = False
        self._first[:] = np.nan
        self._last[:] = np.nan
        self._dist = None

    def distance(self, mx, my, field=None):
        """Distance (mm) of map points to the nearest wall of the map, interpolated between the cell centres;
        DIST_MAX_MM outside the map. field: another distance field of the same grid (search_field())."""
        f = self.dist if field is None else field
        u = (np.asarray(mx, float) - self.x0) / self.cell - 0.5          # in cells, from the first centre
        v = (np.asarray(my, float) - self.y0) / self.cell - 0.5
        c0, r0 = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - c0, v - r0
        rows, cols = f.shape
        inside = (c0 >= 0) & (c0 < cols - 1) & (r0 >= 0) & (r0 < rows - 1)
        out = np.full(np.shape(u), DIST_MAX_MM, np.float32)
        c, r, a, b = c0[inside], r0[inside], fu[inside], fv[inside]
        out[inside] = ((f[r, c] * (1 - a) + f[r, c + 1] * a) * (1 - b)
                       + (f[r + 1, c] * (1 - a) + f[r + 1, c + 1] * a) * b)
        return out

    def search_field(self, window):
        """The distance field with each cell set to the smallest distance within `window` cells from it (towards
        higher rows and columns): read at a candidate, it is no farther than the field read at any shift within
        that window. A search on it in steps of `window` cells therefore misses no better place (the coarse
        level of a multi-resolution search, Olson, Real-time correlative scan matching)."""
        f = self.dist
        out = f.copy()
        pad = np.pad(f, ((0, window), (0, window)), constant_values=DIST_MAX_MM)
        for dr in range(window + 1):
            for dc in range(window + 1):
                out = np.minimum(out, pad[dr:dr + f.shape[0], dc:dc + f.shape[1]])
        return out

    def free_centres(self):
        """Centres (mm) of the free cells: where a sensor can stand."""
        r, c = np.nonzero(self.state == FREE)
        return self.x0 + (c + 0.5) * self.cell, self.y0 + (r + 0.5) * self.cell

    def occupied_points(self):
        """Centres (mm) of the occupied cells, for drawing."""
        r, c = np.nonzero(self.state == OCCUPIED)
        return self.x0 + (c + 0.5) * self.cell, self.y0 + (r + 0.5) * self.cell

    def coverage(self):
        """Share of the map's cells that are known (free or occupied)."""
        return float(np.mean(self.state != UNKNOWN))

    # ------------------------------------------------ file
    def save(self, path):
        np.savez_compressed(path, origin=np.array([self.x0, self.y0, self.cell]), state=self.state)

    @classmethod
    def load(cls, path):
        try:
            with np.load(path) as f:
                x0, y0, cell = f['origin']
                return cls(x0, y0, cell, f['state'].astype(np.uint8))
        except (OSError, KeyError, ValueError):
            return None


def distance_field(occupied, cell, limit):
    """Chamfer distance (mm) to the nearest True cell, capped at limit: grown out from the occupied cells
    one cell per step, straight neighbours +1 cell, diagonal ones +1.41 cells (within 8 % of the exact
    distance, enough to tell a point on a wall from one beside it)."""
    big = np.float32(limit)
    d = np.where(occupied, np.float32(0.0), big).astype(np.float32)
    steps = ((1, 0, cell), (-1, 0, cell), (0, 1, cell), (0, -1, cell),
             (1, 1, cell * math.sqrt(2)), (1, -1, cell * math.sqrt(2)),
             (-1, 1, cell * math.sqrt(2)), (-1, -1, cell * math.sqrt(2)))
    for _ in range(int(math.ceil(limit / cell)) + 1):
        p = np.pad(d, 1, constant_values=big)
        new = d
        for dr, dc, w in steps:
            new = np.minimum(new, p[1 + dr:1 + dr + d.shape[0], 1 + dc:1 + dc + d.shape[1]] + np.float32(w))
        if np.array_equal(new, d):
            break
        d = new
    return np.minimum(d, big)
