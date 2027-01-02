"""Automatic alignment: finds where a position stands in the room map from its empty-room scan.

The scan of the position to place (sensor frame) is matched against the scans of the positions already
placed (map frame), so that walls and furniture lie on each other.

A scan is a polyline: its points are ordered by angle, and neighbouring points closer than LINK_MM are
joined into wall segments. All distances are measured to these segments, not to single points. Why: a
wall seen at a flat angle from far away has its points far apart, the same wall seen from close by has
them dense; measured point to point, the right placement would fit badly where the other scan is sparse
and a wrong one could win.

1. Global search, so no starting guess is needed: for every whole degree the scan is turned, both scans
   are drawn as lines into a 5 cm grid, and the shift with the most cells in common is found at once by
   FFT cross-correlation.
2. ICP (iterative closest point, to the nearest point on a segment) refines the best candidates to
   millimetres and tenths of a degree.

Everything within NEAR_FIELD_MM of a sensor is left out: next to the sensors stand their own stands,
cables and the other sensors, and each sensor sees those from another side, so they can never lie on each
other and would only pull the placement aside.

A hint (`region`: a circle the user drew where the sensor stands) limits the search to placements whose
sensor lies inside it. That rules out most wrong placements, also the mirror images in regular rooms.

The result says how well it fits for the user (`shared`: share of its view that lies on walls the others
see too; `offset_mm`: how far apart those walls are) and whether another, clearly different placement fits
nearly as well (a symmetric room): then the user should check by eye. The current placement (`guess`) is
refined too and kept when it fits about as well as the best one, so aligning again never throws away a
placement that was right, e.g. in a symmetric room.
Only numpy; the scans have about 700 to 2000 points each.
"""
import numpy as np

CELL_MM = 50.0              # grid of the global search
REACH_MM = 12000.0          # half size of the search grid: points farther away are ignored
STEP_DEG = 1.0              # rotation step of the global search
CANDIDATES = 4              # distinct candidates refined by ICP
ICP_ITER = 150             # steps at most; a slow turn along a wall needs many (it stops when settled)
LINK_MM = 400.0             # neighbouring scan points closer than this lie on one wall segment
SIMPLIFY_MM = 10.0          # points this close to a straight line through their neighbours join one segment
NEAR_MM = 50.0              # a point "fits" when another scan has a wall this close
SHARED_MM = 100.0           # a point lies on a wall the others see too when it is this close to it
NEAR_FIELD_MM = 1000.0      # points this close to their own sensor are left out (see above)
MIN_FIT = 0.3               # below this share the scans have too little in common
AMBIGUOUS = 0.9             # a different placement with this share of the best fit makes it ambiguous
KEEP = 0.97                 # the refined current placement is kept with this share of the best fit
TIE_FIT = 0.02              # fits this close count as equal; then the smaller distance to the walls wins
DIFFERENT_DEG, DIFFERENT_MM = 15.0, 500.0


def _rot(p, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return np.stack([c * p[:, 0] - s * p[:, 1], s * p[:, 0] + c * p[:, 1]], 1)


def _clean(p):
    p = np.asarray(p, float).reshape(-1, 2)
    return p[np.all(np.isfinite(p), 1)]


def _chains(p):
    """The runs of linked neighbours of one scan, as lists of points (a closed scan repeats its start)."""
    linked = np.hypot(*(np.roll(p, -1, axis=0) - p).T) < LINK_MM
    if linked.all():
        return [np.vstack([p, p[:1]])]
    start = int(np.argmin(linked)) + 1              # begin right after a break, so no run wraps around
    p, linked = np.roll(p, -start, axis=0), np.roll(linked, -start)
    chains, cur = [], [p[0]]
    for i in range(1, len(p)):
        if linked[i - 1]:
            cur.append(p[i])
        else:
            chains.append(np.array(cur))
            cur = [p[i]]
    chains.append(np.array(cur))
    return chains


def _simplify(c):
    """Indices of the points of a chain that stay when straight stretches become one segment: every point
    left out lies within SIMPLIFY_MM of the segment that replaces it."""
    keep, i, n = [0], 0, len(c)
    while i < n - 1:
        j = i + 1
        while j + 1 < n:
            a, b = c[i], c[j + 1]
            d = b - a
            inner = c[i + 1:j + 1] - a
            off = np.abs(inner[:, 0] * d[1] - inner[:, 1] * d[0]) / max(np.hypot(*d), 1e-9)
            if off.max() > SIMPLIFY_MM:
                break
            j += 1
        keep.append(j)
        i = j
    return keep


def segments(polylines):
    """Wall segments (start points, end points) of scans given as point lists ordered by angle.

    Neighbours closer than LINK_MM are joined, also the last point with the first (a scan all around);
    straight stretches become one segment (_simplify); a point without a near neighbour is a segment of
    length 0.
    """
    a, b = [], []
    for p in polylines:
        if len(p) == 0:
            continue
        for c in _chains(p):
            if len(c) == 1:
                a.append(c)
                b.append(c)
                continue
            k = _simplify(c)
            a.append(c[k[:-1]])
            b.append(c[k[1:]])
    if not a:
        return np.zeros((0, 2)), np.zeros((0, 2))
    return np.concatenate(a), np.concatenate(b)


def _nearest(p, segs, chunk=256):
    """Distance from each point of p to the nearest segment, and the nearest point on it."""
    a, b = segs
    d_ab = b - a
    len2 = np.maximum((d_ab ** 2).sum(1), 1e-9)
    dist = np.empty(len(p))
    near = np.empty_like(p)
    for i in range(0, len(p), chunk):
        c = p[i:i + chunk, None, :]
        t = np.clip(((c - a) * d_ab).sum(-1) / len2, 0.0, 1.0)
        proj = a + t[..., None] * d_ab
        d2 = ((c - proj) ** 2).sum(-1)
        j = d2.argmin(1)
        k = np.arange(len(j))
        dist[i:i + chunk] = np.sqrt(d2[k, j])
        near[i:i + chunk] = proj[k, j]
    return dist, near


def _densify(polylines, step=CELL_MM / 2):
    """Points along the wall segments, at most `step` apart: a scan drawn as lines, not as dots."""
    a, b = segments(polylines)
    n = np.maximum(np.ceil(np.hypot(*(b - a).T) / step).astype(int), 1)
    t = np.concatenate([np.arange(k) / k for k in n])
    return np.repeat(a, n, axis=0) + t[:, None] * np.repeat(b - a, n, axis=0)


def _grid(p, n):
    g = np.zeros((n, n))
    k = np.floor((p + REACH_MM) / CELL_MM).astype(int)
    ok = np.all((k >= 0) & (k < n), axis=1)
    g[k[ok, 0], k[ok, 1]] = 1.0
    # one cell of tolerance: neighbours count too
    g = g + np.roll(g, 1, 0) + np.roll(g, -1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 1)
    return np.minimum(g, 1.0)


def _icp(moving, segs, deg, t):
    t = np.asarray(t, float)
    for it in range(ICP_ITER):
        p = _rot(moving, deg) + t
        d, r = _nearest(p, segs)
        m = d < (300.0 if it < ICP_ITER // 3 else 100.0)
        if m.sum() < 10:
            break
        q, r = p[m], r[m]
        qc, rc = q.mean(0), r.mean(0)
        u, _, vt = np.linalg.svd((q - qc).T @ (r - rc))
        rm = vt.T @ u.T
        if np.linalg.det(rm) < 0:
            break
        da = np.degrees(np.arctan2(rm[1, 0], rm[0, 0]))
        step = rc - rm @ qc
        deg, t = deg + da, rm @ t + step
        if abs(da) < 1e-3 and np.hypot(*(rm @ qc + step - qc)) < 0.1 and it > ICP_ITER // 3:
            break
    d, _ = _nearest(_rot(moving, deg) + t, segs)
    on = d < SHARED_MM
    residual = float(np.median(d[on])) if on.any() else float('inf')
    return (deg + 180.0) % 360.0 - 180.0, float(t[0]), float(t[1]), float(np.mean(d < NEAR_MM)), residual


def best_of(results):
    """The best of ICP results (rot, x, y, fit, residual): the highest fit; fits within TIE_FIT of it count
    as equal, and of those the one whose points lie closest to the walls wins. Why: the share within 5 cm
    hardly tells two nearby placements apart, the distance to the walls does."""
    results = list(results)
    if not results:
        return None
    top = max(r[3] for r in results)
    return min((r for r in results if r[3] >= top - TIE_FIT), key=lambda r: r[4])


def far(points):
    """The points of a scan (sensor frame) without the close range around the sensor (NEAR_FIELD_MM)."""
    p = _clean(points)
    return p[np.hypot(p[:, 0], p[:, 1]) >= NEAR_FIELD_MM]


class Result:
    def __init__(self, rot, x, y, fit, ambiguous, shared=0.0, offset_mm=0.0):
        self.rot, self.x, self.y = rot, x, y       # pose of the position in the map (degrees, mm)
        self.fit = fit                              # share of its points within NEAR_MM of the other scans
        self.ambiguous = ambiguous                  # another placement fits nearly as well
        self.shared = shared                        # share of its points on walls the others see too
        self.offset_mm = offset_mm                  # median distance of those points to those walls

    @property
    def ok(self):
        return self.fit >= MIN_FIT


def _different(a, b):
    return abs((a[0] - b[0] + 180) % 360 - 180) > DIFFERENT_DEG or np.hypot(a[1] - b[1], a[2] - b[2]) > DIFFERENT_MM


def _inside(pose, region, slack=1.0):
    return region is None or np.hypot(pose[1] - region[0], pose[2] - region[1]) <= region[2] * slack


def align(moving, fixed, guess=None, region=None, cancelled=lambda: False, progress=lambda f: None):
    """moving: Nx2 points of the scan to place, in its sensor frame and ordered by angle (mirrored already
    if the position is). fixed: the placed scans in the map, one Mx2 array per position, each ordered by
    angle (a single array is one scan), without their close range (far()). guess: the current placement
    (rot, x, y) or None. region: (x, y, radius) in the map where the sensor stands, or None.
    Returns a Result, or None without enough points, without a placement inside the region, or when
    cancelled."""
    moving = far(moving)
    moving = moving[np.hypot(moving[:, 0], moving[:, 1]) < REACH_MM]
    if isinstance(fixed, np.ndarray) and fixed.ndim == 2:
        fixed = [fixed]
    fixed = [_clean(f) for f in fixed]
    if len(moving) < 20 or sum(len(f) for f in fixed) < 20:
        return None
    segs = segments(fixed)
    dense = _densify(fixed)
    centre = dense.mean(0)                          # search around the placed scans
    f = dense - centre
    n = int(2 * REACH_MM / CELL_MM)
    gf = np.fft.rfft2(_grid(f, n))
    lines = _densify([moving])
    shift_1d = np.where(np.arange(n) < n // 2, np.arange(n), np.arange(n) - n) * CELL_MM
    cand = []
    steps = np.arange(0.0, 360.0, STEP_DEG)
    for i, deg in enumerate(steps):
        if cancelled():
            return None
        progress(0.7 * i / len(steps))
        r = _rot(lines, deg)
        mean = r.mean(0)                            # centred, so any shift within the grid is found
        cc = np.fft.irfft2(gf * np.conj(np.fft.rfft2(_grid(r - mean, n))), s=(n, n))
        if region is not None:              # the sensor (shift - mean + centre) must lie in the region
            ox = shift_1d - mean[0] + centre[0] - region[0]
            oy = shift_1d - mean[1] + centre[1] - region[1]
            cc = np.where(ox[:, None] ** 2 + oy[None, :] ** 2 <= region[2] ** 2, cc, -np.inf)
            if not np.isfinite(cc.max()):
                continue
        k = np.unravel_index(np.argmax(cc), cc.shape)
        shift = np.array([(k[j] if k[j] < n // 2 else k[j] - n) * CELL_MM for j in range(2)])
        cand.append((cc[k], deg, shift - mean + centre))     # r - mean + shift lies on fixed - centre
    cand.sort(key=lambda c: -c[0])
    picked = []
    for score, deg, t in cand:
        if all(_different((deg, *t), (d, *tt)) for _, d, tt in picked):
            picked.append((score, deg, t))
        if len(picked) == CANDIDATES:
            break
    refined = []
    for i, (_, deg, t) in enumerate(picked):
        if cancelled():
            return None
        progress(0.7 + 0.3 * i / (len(picked) + (guess is not None)))
        r = _icp(moving, segs, deg, t)
        if _inside(r, region, slack=1.2):        # refining may move it a little beyond the circle
            refined.append(r)
    best = best_of(refined)
    if guess is not None and _inside(guess, region) and not cancelled():
        current = _icp(moving, segs, guess[0], (guess[1], guess[2]))
        if best is None or current[3] >= KEEP * best[3]:     # kept when it fits about as well
            best = current
            refined.append(current)
    if best is None:
        return None
    ambiguous = any(r[3] >= AMBIGUOUS * best[3] and _different(r, best) for r in refined)
    d, _ = _nearest(_rot(moving, best[0]) + (best[1], best[2]), segs)
    on = d < SHARED_MM
    return Result(best[0], best[1], best[2], best[3], ambiguous, float(on.mean()),
                  float(np.median(d[on])) if on.any() else 0.0)
