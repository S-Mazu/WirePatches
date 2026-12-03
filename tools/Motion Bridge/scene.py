"""Scene analysis for the lidar (lidar.py): empty-room background, foreground points, blobs and objects.

Coordinates: sensor at the origin, x to the right, y to the front of the sensor, millimetres.
"""
import math
import os
import time

import numpy as np

BINS = 720                  # 0.5 degree bins for the background
NEAR_MM = 60.0              # default near field: closer is ignored (twice the 3 cm the datasheets measure from);
                            # each position has its own (Station.near_mm) for mounts, cables, stands
FAR_MM = 8000               # where the empty room had no return, closer points count as foreground
EDGE_BINS = 2               # a point is compared with the empty room within +-1 degree (edges of fixed objects)
MIN_SAMPLES = 3             # fewest returns that give a bin an empty-room distance


def bin_of(angle):
    return (angle * (BINS / 360.0)).astype(np.int32) % BINS


def to_xy(angle, dist):
    a = np.radians(angle)                       # 0 = sensor front, clockwise
    return dist * np.sin(a), dist * np.cos(a)   # x right, y front (mm)


class Background:
    """Median distance and noise of the empty room per 0.5 degree bin."""

    def __init__(self, path):
        self.path = path
        self.dist = np.full(BINS, np.nan, np.float32)   # nan = no return in that direction
        self.noise = np.full(BINS, np.nan, np.float32)  # robust standard deviation
        self.learned_at = None                          # time.time() of the capture
        self._edges = None                              # cache of edge_reference()

    @property
    def ok(self):
        return bool(np.isfinite(self.dist).any())

    def edges(self):
        """edge_reference() of this empty room, computed once per capture (learn and load reset it)."""
        if self._edges is None:
            self._edges = edge_reference(self)
        return self._edges

    def learn(self, revs, near_mm=NEAR_MM):
        a = np.concatenate([r.angle for r in revs])
        d = np.concatenate([r.dist for r in revs])
        b = bin_of(a)
        per_bin = np.bincount(b, minlength=BINS)    # measurements per bin: even for the STL-27L; the STL-19P
        dist = np.full(BINS, np.nan, np.float32)     # (0.72 deg steps) hits some bins far more often than others
        noise = np.full(BINS, np.nan, np.float32)
        for k in range(BINS):
            v = d[(b == k) & (d >= near_mm)]
            if len(v) >= max(0.5 * per_bin[k], MIN_SAMPLES):    # a return in at least half of its measurements
                med = np.median(v)
                dist[k] = med
                noise[k] = 1.4826 * np.median(np.abs(v - med))
        self.dist, self.noise, self.learned_at = dist, noise, time.time()
        self._edges = None

    def save(self):
        np.save(self.path, np.stack([self.dist, self.noise]))

    def load(self):
        if os.path.exists(self.path):
            self.dist, self.noise = np.load(self.path).astype(np.float32)
            self._edges = None
            self.learned_at = os.path.getmtime(self.path)

    def stats(self):
        """Coverage in %, median noise and 95th percentile noise in mm."""
        n = self.noise[np.isfinite(self.noise)]
        cover = 100.0 * np.isfinite(self.dist).mean()
        if not len(n):
            return cover, float('nan'), float('nan')
        return cover, float(np.median(n)), float(np.percentile(n, 95))

    def xy(self):
        ang = (np.arange(BINS) + 0.5) * (360.0 / BINS)
        ok = np.isfinite(self.dist)
        return to_xy(ang[ok], self.dist[ok])


def edge_reference(bg, width=EDGE_BINS):
    """Per bin the nearest empty-room distance and the largest noise within +-width bins (nan = no return).

    At the edge of a fixed object the beam hits the object in one turn and the wall behind it in the next,
    or both at once (a mixed point between the two). Measured against its own bin only, such a point looks
    closer than the empty room and flickers. Against the nearest distance around it, it belongs to the
    object it flickers at.
    """
    d = np.where(np.isfinite(bg.dist), bg.dist, np.inf)
    n = np.nan_to_num(bg.noise, nan=0.0)
    near, noise = d.copy(), n.copy()
    for k in range(1, width + 1):
        for s in (k, -k):
            near = np.minimum(near, np.roll(d, s))
            noise = np.maximum(noise, np.roll(n, s))
    return np.where(np.isfinite(near), near, np.nan).astype(np.float32), noise.astype(np.float32)


def foreground(rev, bg, tol_mm, near_mm=NEAR_MM):
    """True for points that are clearly closer than the empty room around them (edge_reference)."""
    d, b = rev.dist, bin_of(rev.angle)
    valid = d >= near_mm
    if not bg.ok:
        return np.zeros_like(valid)
    near, noise = bg.edges()
    ref, noise = near[b], noise[b]
    thr = np.maximum(tol_mm, 4.0 * noise)
    closer = np.where(np.isfinite(ref), d < ref - thr, d < FAR_MM)
    return valid & closer


def blobs(rev, fg, gap_mm=250.0, min_pts=6):
    """Groups neighbouring foreground points; returns centroids sorted by distance."""
    idx = np.nonzero(fg)[0]
    if not len(idx):
        return []
    x, y = to_xy(rev.angle[idx], rev.dist[idx])
    groups, cur = [], [0]
    for k in range(1, len(idx)):
        if math.hypot(x[k] - x[k - 1], y[k] - y[k - 1]) > gap_mm:
            groups.append(cur)
            cur = []
        cur.append(k)
    groups.append(cur)
    if len(groups) > 1 and math.hypot(x[0] - x[-1], y[0] - y[-1]) <= gap_mm:   # wrap at 360
        groups[0] = groups.pop() + groups[0]
    out = []
    for g in groups:
        if len(g) < min_pts:
            continue
        gx, gy = x[g], y[g]
        cx, cy = float(gx.mean()), float(gy.mean())
        width = float(math.hypot(gx.max() - gx.min(), gy.max() - gy.min()))
        out.append({'x': cx, 'y': cy, 'w': width, 'n': len(g), 'r': math.hypot(cx, cy)})
    out.sort(key=lambda o: o['r'])
    return out


def merge(bl, merge_mm):
    """Joins blobs closer than merge_mm into one object (parts of one body, one body seen by two sensors)."""
    objects = []
    for b in bl:
        for o in objects:
            if math.hypot(b['x'] - o['x'], b['y'] - o['y']) < merge_mm:
                n = o['n'] + b['n']
                o['x'] = (o['x'] * o['n'] + b['x'] * b['n']) / n
                o['y'] = (o['y'] * o['n'] + b['y'] * b['n']) / n
                o['n'] = n
                break
        else:
            objects.append({'x': b['x'], 'y': b['y'], 'n': b['n']})
    return objects
