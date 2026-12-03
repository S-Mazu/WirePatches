"""Moved sensors: notices when a sensor was turned or shifted since its empty room was measured, and
corrects its position and its measurement without measuring again.

Every CHECK_S the live scan of each sensor is matched against its own empty-room scan, both in the
sensor's frame (align.py: walls as line segments, ICP). If the sensor stands as it did, the live walls lie
on the stored ones as they are; if it was turned or shifted, they lie there only after turning and
shifting them by as much. People in the room do not disturb this: they are closer than the walls and
never lie on them. The close range around the sensor is left out, as in the alignment.

A move is reported only when two checks in a row agree on it (CONFIRM), and only from MOVED_DEG or
MOVED_MM on, so that noise and a person passing never raise it.

The correction (moved_pose, moved_background) keeps everything else as it is: the position in the map
turns and shifts with the sensor, and the stored measurement is turned and shifted into the sensor's new
frame, so foreground, shadows and the field stay right. The walls of the venue stay where they are.
"""
import math

import numpy as np

import align
from scene import BINS, MIN_MM, bin_of, to_xy

CHECK_S = 1.0               # seconds between two checks of a sensor
LIVE_REVS = 5               # turns of the live scan used per check (about half a second)
SEEDS_DEG = (0.0, -10.0, 10.0, -25.0, 25.0)     # starting turns of the matching: larger turns are found too
SETTLED_FIT = 0.6           # from 0 the matching reached this fit: the other starting turns are not needed
MOVED_DEG, MOVED_MM = 1.0, 40.0                 # less is not a move (noise, the 0.5 degree bins)
MIN_FIT = 0.4               # at least this share of the live points must lie on the stored walls
MIN_GAIN = 0.1              # ... and this much more than without correcting: else the room changed, not the sensor
AGREE_DEG, AGREE_MM = 0.7, 40.0                 # two checks agree when they differ less than this
CONFIRM = 2                 # checks in a row that agree before a move is reported
AUTO_CONFIRM = 3            # ... before it is corrected without a click (Auto-correct)
AUTO_MIN_FIT = 0.6          # ... and this share of the live walls must lie on the stored ones after correcting
LOST_FIT = 0.25             # less of the live view fits anywhere: the sensor is lost (fallen, laid down, covered)
LOST_CONFIRM = 3            # checks in a row before a sensor counts as lost


def live_points(revs):
    """Points of the latest turns in the sensor frame (mm), without misses and the close range."""
    if not revs:
        return np.zeros((0, 2))
    a = np.concatenate([r.angle for r in revs])
    d = np.concatenate([r.dist for r in revs])
    ok = d >= MIN_MM
    x, y = to_xy(a[ok], d[ok])
    return align.far(np.stack([x, y], 1))


BLIND = (0.0, 0.0, 0.0, 0.0, 0.0)               # the estimate of a sensor that sees nothing: counts toward lost
MIN_SEEN = 30               # fewer usable points than this in LIVE_REVS turns: the sensor is blind


def covered(revs, live):
    """The sensor turns and sends, but (almost) nothing lies beyond its close range: a hand, a box over it, the
    floor right in front of it."""
    return len(live) < MIN_SEEN


def estimate(live, bg):
    """How the sensor moved since bg was measured: (rot deg, x mm, y mm, fit, fit as it stands), all in the
    frame it was measured in (a point now at p was at R(rot) p + (x, y) then); None without enough points."""
    stored = align.far(np.stack(bg.xy(), 1))
    if len(live) < 50 or len(stored) < 50:
        return None
    segs = align.segments([stored])
    d, _ = align._nearest(live, segs)
    fit0 = float(np.mean(d < align.NEAR_MM))
    first = align._icp(live, segs, SEEDS_DEG[0], (0.0, 0.0))
    if first[3] >= SETTLED_FIT:                     # it stands as measured, or moved a little: found from 0
        best = first
    else:                                           # turned further: try the other starting turns too
        best = align.best_of([first] + [align._icp(live, segs, seed, (0.0, 0.0)) for seed in SEEDS_DEG[1:]])
    return best[0], best[1], best[2], best[3], fit0


def is_move(est):
    if est is None:
        return False
    rot, x, y, fit, fit0 = est
    big = abs(rot) >= MOVED_DEG or math.hypot(x, y) >= MOVED_MM
    return big and fit >= MIN_FIT and fit >= fit0 + MIN_GAIN


def agree(a, b):
    return abs((a[0] - b[0] + 180) % 360 - 180) < AGREE_DEG and math.hypot(a[1] - b[1], a[2] - b[2]) < AGREE_MM


def describe(rot, x, y):
    """'turned 3.2 degrees to the left, shifted 4 cm' (seen from above; left = counter-clockwise)."""
    parts = []
    if abs(rot) >= MOVED_DEG / 2:
        parts.append(f'turned {abs(rot):.1f} degrees to the {"left" if rot > 0 else "right"}')
    if math.hypot(x, y) >= MOVED_MM / 2:
        parts.append(f'shifted {math.hypot(x, y) / 10:.0f} cm')
    return ', '.join(parts) or 'barely moved'


def moved_pose(st, rot, x, y):
    """The position's new place and rotation in the map: the old one followed by the move (mirroring kept)."""
    f = -1.0 if st.flip else 1.0
    a = math.radians(st.rot)
    tx, ty = f * x, y                               # the move in the mirrored sensor frame
    mx = math.cos(a) * tx - math.sin(a) * ty
    my = math.sin(a) * tx + math.cos(a) * ty
    return st.x + mx, st.y + my, st.rot + f * rot


def moved_background(bg, rot, x, y):
    """The stored measurement in the sensor's new frame: (dist, noise) per bin.

    Each stored direction's wall point is moved into the new frame and binned again; where two land in one
    bin the nearer one counts (it hides the other). A bin that got nothing between two that did takes the
    nearer of its neighbours, so a turn by a fraction of a bin leaves no gaps; directions that had no return
    keep having none.
    """
    ang = (np.arange(BINS) + 0.5) * (360.0 / BINS)
    ok = np.isfinite(bg.dist)
    px, py = to_xy(ang[ok], bg.dist[ok])
    a = math.radians(-rot)                          # new = R(-rot) (old - (x, y))
    qx = math.cos(a) * (px - x) - math.sin(a) * (py - y)
    qy = math.sin(a) * (px - x) + math.cos(a) * (py - y)
    nd = np.hypot(qx, qy)
    nb = bin_of(np.degrees(np.arctan2(qx, qy)) % 360.0)
    noise_src = bg.noise[ok]
    dist = np.full(BINS, np.inf)
    noise = np.full(BINS, np.nan)
    order = np.argsort(-nd)                         # far first, so the nearer one in a bin is written last
    dist[nb[order]] = nd[order]
    noise[nb[order]] = noise_src[order]
    empty = ~np.isfinite(dist)
    left, right = np.roll(dist, 1), np.roll(dist, -1)
    fill = empty & np.isfinite(left) & np.isfinite(right)
    dist[fill] = np.minimum(left, right)[fill]
    noise[fill] = np.fmax(np.roll(noise, 1), np.roll(noise, -1))[fill]
    dist[~np.isfinite(dist)] = np.nan
    return dist.astype(np.float32), noise.astype(np.float32)


class Watch:
    """The state of the checks: a candidate move per sensor until it is confirmed, the confirmed moves."""

    def __init__(self):
        self.pending = {}           # sid -> (estimate, checks in a row that agreed)
        self.moved = {}             # sid -> estimate: confirmed, waiting to be corrected
        self.last = {}              # sid -> time of the last check
        self.lost = set()           # sensors whose view fits the room nowhere: left out of the field
        self._lost_n = {}           # sid -> checks in a row that found no fit

    def due(self, sid, now):
        return now - self.last.get(sid, 0.0) >= CHECK_S

    def update(self, sid, est, now):
        """Takes one check's estimate; True when this check confirmed a move."""
        self.last[sid] = now
        lost = est is not None and max(est[3], est[4]) < LOST_FIT
        self._lost_n[sid] = self._lost_n.get(sid, 0) + 1 if lost else 0
        if self._lost_n[sid] >= LOST_CONFIRM:
            self.lost.add(sid)
        elif not lost:
            self.lost.discard(sid)
        if not is_move(est):
            self.pending.pop(sid, None)
            self.moved.pop(sid, None)               # it stands as measured again (put back by hand)
            return False
        prev = self.pending.get(sid)
        n = prev[1] + 1 if prev and agree(prev[0], est) else 1
        self.pending[sid] = (est, n)
        if n >= CONFIRM and sid not in self.moved:
            self.moved[sid] = est
            return True
        if sid in self.moved:
            self.moved[sid] = est                   # keep the newest estimate of a confirmed move
        return False

    def sure(self, sid):
        """A confirmed move that is safe to correct without a click: more checks agreed, and after correcting
        most of the live walls lie on the stored ones (a moved piece of furniture does not get there)."""
        est, n = self.pending.get(sid, (None, 0))
        return sid in self.moved and n >= AUTO_CONFIRM and est[3] >= AUTO_MIN_FIT

    def forget(self, sid):
        self.pending.pop(sid, None)
        self.moved.pop(sid, None)
        self.last.pop(sid, None)
        self._lost_n.pop(sid, None)
        self.lost.discard(sid)
