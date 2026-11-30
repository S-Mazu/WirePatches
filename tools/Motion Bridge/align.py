"""Automatic alignment: finds where a position stands in the room map from its empty-room scan.

The scan of the position to place (sensor frame) is matched against the scans of the positions already
placed (map frame), so that walls and furniture lie on each other. Two stages:

1. Global search, so no starting guess is needed: for every whole degree the scan is turned, both point
   sets are drawn into a 5 cm grid, and the shift with the most cells in common is found at once by FFT
   cross-correlation.
2. ICP (iterative closest point) refines the best candidates to millimetres and tenths of a degree.

The result says how well it fits (share of points within 5 cm of the other scans) and whether another,
clearly different placement fits nearly as well (a symmetric room): then the user should check by eye.
Only numpy; the scans have about 700 to 2000 points each.
"""
import numpy as np

CELL_MM = 50.0              # grid of the global search
REACH_MM = 12000.0          # half size of the search grid: points farther away are ignored
STEP_DEG = 1.0              # rotation step of the global search
CANDIDATES = 4              # distinct candidates refined by ICP
ICP_ITER = 60
NEAR_MM = 50.0              # a point "fits" when another scan has a point this close
MIN_FIT = 0.3               # below this share the scans have too little in common
AMBIGUOUS = 0.9             # a different placement with this share of the best fit makes it ambiguous
DIFFERENT_DEG, DIFFERENT_MM = 15.0, 500.0


def _rot(p, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    return np.stack([c * p[:, 0] - s * p[:, 1], s * p[:, 0] + c * p[:, 1]], 1)


def _grid(p, n):
    g = np.zeros((n, n))
    k = np.floor((p + REACH_MM) / CELL_MM).astype(int)
    ok = np.all((k >= 0) & (k < n), axis=1)
    g[k[ok, 0], k[ok, 1]] = 1.0
    # one cell of tolerance: neighbours count too
    g = g + np.roll(g, 1, 0) + np.roll(g, -1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 1)
    return np.minimum(g, 1.0)


def _nearest(p, q, chunk=512):
    """Distance from each point of p to its nearest point of q, and that point's index."""
    d = np.empty(len(p))
    idx = np.empty(len(p), int)
    for i in range(0, len(p), chunk):
        d2 = ((p[i:i + chunk, None, :] - q[None, :, :]) ** 2).sum(-1)
        j = d2.argmin(1)
        idx[i:i + chunk] = j
        d[i:i + chunk] = np.sqrt(d2[np.arange(len(j)), j])
    return d, idx


def _icp(moving, fixed, deg, t):
    t = np.asarray(t, float)
    for it in range(ICP_ITER):
        p = _rot(moving, deg) + t
        d, j = _nearest(p, fixed)
        m = d < (300.0 if it < ICP_ITER // 3 else 100.0)
        if m.sum() < 10:
            break
        q, r = p[m], fixed[j[m]]
        qc, rc = q.mean(0), r.mean(0)
        u, _, vt = np.linalg.svd((q - qc).T @ (r - rc))
        rm = vt.T @ u.T
        if np.linalg.det(rm) < 0:
            break
        da = np.degrees(np.arctan2(rm[1, 0], rm[0, 0]))
        step = rc - rm @ qc
        deg, t = deg + da, rm @ t + step
        if abs(da) < 1e-3 and np.hypot(*step) < 0.1 and it > ICP_ITER // 3:
            break
    d, _ = _nearest(_rot(moving, deg) + t, fixed)
    return (deg + 180.0) % 360.0 - 180.0, float(t[0]), float(t[1]), float(np.mean(d < NEAR_MM))


class Result:
    def __init__(self, rot, x, y, fit, ambiguous):
        self.rot, self.x, self.y = rot, x, y       # pose of the position in the map (degrees, mm)
        self.fit = fit                              # share of its points within NEAR_MM of the other scans
        self.ambiguous = ambiguous                  # another placement fits nearly as well

    @property
    def ok(self):
        return self.fit >= MIN_FIT


def align(moving, fixed, cancelled=lambda: False, progress=lambda f: None):
    """moving: Nx2 points of the scan to place, in its sensor frame (mirrored already if the position is).
    fixed: Mx2 points of the placed scans, in the map. Returns a Result, or None without enough points
    or when cancelled."""
    moving = np.asarray(moving, float)
    fixed = np.asarray(fixed, float)
    moving = moving[np.all(np.isfinite(moving), 1) & (np.hypot(moving[:, 0], moving[:, 1]) < REACH_MM)]
    fixed = fixed[np.all(np.isfinite(fixed), 1)]
    if len(moving) < 20 or len(fixed) < 20:
        return None
    centre = fixed.mean(0)                          # search around the placed scans
    f = fixed - centre
    f = f[np.all(np.abs(f) < REACH_MM, 1)]
    n = int(2 * REACH_MM / CELL_MM)
    gf = np.fft.rfft2(_grid(f, n))
    cand = []
    steps = np.arange(0.0, 360.0, STEP_DEG)
    for i, deg in enumerate(steps):
        if cancelled():
            return None
        progress(0.8 * i / len(steps))
        r = _rot(moving, deg)
        mean = r.mean(0)                            # centred, so any shift within the grid is found
        cc = np.fft.irfft2(gf * np.conj(np.fft.rfft2(_grid(r - mean, n))), s=(n, n))
        k = np.unravel_index(np.argmax(cc), cc.shape)
        shift = np.array([(k[i] if k[i] < n // 2 else k[i] - n) * CELL_MM for i in range(2)])
        cand.append((cc[k], deg, shift - mean + centre))     # r - mean + shift lies on fixed - centre
    cand.sort(key=lambda c: -c[0])
    picked = []
    for score, deg, t in cand:
        if all(abs((deg - d + 180) % 360 - 180) > DIFFERENT_DEG or np.hypot(*(t - tt)) > DIFFERENT_MM
               for _, d, tt in picked):
            picked.append((score, deg, t))
        if len(picked) == CANDIDATES:
            break
    refined = []
    for i, (_, deg, t) in enumerate(picked):
        if cancelled():
            return None
        progress(0.8 + 0.2 * i / len(picked))
        refined.append(_icp(moving, fixed, deg, t))
    refined.sort(key=lambda r: -r[3])
    best = refined[0]
    ambiguous = any(r[3] >= AMBIGUOUS * best[3] and
                    (abs((r[0] - best[0] + 180) % 360 - 180) > DIFFERENT_DEG
                     or np.hypot(r[1] - best[1], r[2] - best[2]) > DIFFERENT_MM) for r in refined[1:])
    return Result(best[0], best[1], best[2], best[3], ambiguous)
