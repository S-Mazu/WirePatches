"""Locating a sensor in the room map (roommap.py): where it stands and how it is turned, from its live scan.

The live points are laid onto the map at a candidate pose, and each point is scored by how close it lies to
a wall of the map: exp(-d^2 / 2 sigma^2), a bell curve around the walls (the likelihood field of Thrun,
Burgard and Fox, Probabilistic Robotics 6.4). sigma is the sensor's own scatter at that distance from the
datasheet (lidar.std_mm), so a point is judged by what the sensor can measure, not by a fixed tolerance.
The pose with the highest mean score wins (correlative scan matching). People and objects that are not in
the map score near zero and only lower the score; they do not pull the pose.

- track(): searches a small window around a pose, finer each round: follows a sensor from one revolution
  to the next. The window is as large as a revolution can differ from the last ones without being dropped
  (revwatch.py): the angle error of the sensor and MATCH_SIGMA times its largest scatter. A sensor that
  moved further is dropped, then lost, then found by search().
- search(): searches the whole map, every free cell and every turn, for a sensor that was carried
  somewhere else. A coarse pass on a field where each cell holds the smallest distance within one step
  (roommap.search_field) misses no better place; the best candidates, kept apart from each other, are then
  refined with track(). It also returns the score of the best place clearly apart from the winner (outside
  the window of track()): a find is only trusted when that one scores at most RATIO of the winner (Lowe's
  ratio test, Distinctive image features, 2004: a match whose second-best is nearly as good is ambiguous;
  also used for global localization with 2D lidars, Free-Space Features, 2019). Lowe's 0.8 is for image
  descriptors; here it is used in the same sense for the scores of two places.
"""
import math

import numpy as np

import align
import lidar
from revwatch import MATCH_SIGMA

MAX_POINTS = 400            # live points used, evenly thinned: enough to place a scan, and fast
FINE_MM = 1.0               # track() refines until its shift step is this small (the data are whole mm)
SEARCH_STEP_MM = 200.0      # search(): step of the coarse pass over the map (its search field covers the step)
SEARCH_POINTS = 200         # search(): live points used in the coarse pass
SEARCH_KEEP = 20            # search(): best coarse candidates refined (kept apart from each other)
SEARCH_PER_ROT = 5          # search(): best positions per turn kept from the coarse pass
RATIO = 0.8                 # a find is trusted when the best other place scores at most this share (Lowe)


def points(rev, near_mm):
    """The points of a revolution in the sensor frame (N x 2, mm), without misses and the near field."""
    ok = rev.dist >= near_mm
    a = np.radians(rev.angle[ok])
    d = rev.dist[ok].astype(float)
    return np.stack([d * np.sin(a), d * np.cos(a)], 1)


def thin(pts, n=MAX_POINTS):
    if len(pts) <= n:
        return pts
    return pts[np.linspace(0, len(pts) - 1, n).astype(int)]


def sigma(pts, model):
    """The datasheet's scatter (1 sigma, mm) of each point, by its distance from the sensor."""
    return lidar.std_mm(model, np.hypot(pts[:, 0], pts[:, 1]))


def place(pts, x, y, rot, flip):
    """Sensor-frame points (N x 2) at pose (x, y, rot) of a position (mirrored if flip): map points."""
    p = pts * [-1.0, 1.0] if flip else pts
    return align._rot(p, rot) + [x, y]


def score(m, pts, sig, pose, flip):
    """Mean likelihood (0..1) of the points at a pose: 1 when every point lies exactly on a wall of the map."""
    q = place(pts, *pose, flip)
    d = m.distance(q[:, 0], q[:, 1])
    return float(np.mean(np.exp(-0.5 * (d / sig) ** 2)))


def window(model):
    """(degrees, mm) a revolution can differ from the last ones without being dropped (see the module text)."""
    sp = lidar.spec(model)
    return sp['yaw_deg'], MATCH_SIGMA * max(std for _, _, std in sp['bands'])


def track(m, pts, sig, pose, flip, model):
    """The best pose around pose: a 5 x 5 x 5 grid over the window, halved each round until the steps are below
    a quarter of the sensor's angle step and FINE_MM."""
    span_deg, span_mm = window(model)
    goal_deg = lidar.spec(model)['step_deg'] / 4.0
    best, best_s = tuple(pose), score(m, pts, sig, pose, flip)
    while True:
        rots = best[2] + np.linspace(-span_deg, span_deg, 5)
        xs = best[0] + np.linspace(-span_mm, span_mm, 5)
        ys = best[1] + np.linspace(-span_mm, span_mm, 5)
        gx, gy = (a.ravel() for a in np.meshgrid(xs, ys))
        for r in rots:
            q0 = place(pts, 0.0, 0.0, r, flip)
            d = m.distance(gx[:, None] + q0[None, :, 0], gy[:, None] + q0[None, :, 1])
            s = np.exp(-0.5 * (d / sig[None, :]) ** 2).mean(axis=1)
            j = int(np.argmax(s))
            if s[j] > best_s:
                best, best_s = (float(gx[j]), float(gy[j]), float(r)), float(s[j])
        if span_deg / 2.0 <= goal_deg and span_mm / 2.0 <= FINE_MM:
            return best, best_s
        span_deg, span_mm = span_deg / 2.0, span_mm / 2.0


def apart(a, b, model):
    """Two poses (x, y, rot) lie further apart than the window of track(): two different places."""
    wdeg, wmm = window(model)
    return math.hypot(a[0] - b[0], a[1] - b[1]) > wmm or abs((a[2] - b[2] + 180.0) % 360.0 - 180.0) > wdeg


def search(m, pts, flip, model, cancelled=lambda: False):
    """(pose, score, score of the best place apart from it) in the whole map, or None (no free cell,
    cancelled). The third is 0 when no other place was refined."""
    fx, fy = m.free_centres()
    if not len(fx):
        return None
    step = max(1, int(round(SEARCH_STEP_MM / m.cell)))
    keep = ((np.floor((fx - m.x0) / m.cell).astype(int) % step == 0)
            & (np.floor((fy - m.y0) / m.cell).astype(int) % step == 0))
    gx, gy = fx[keep] - m.cell / 2.0, fy[keep] - m.cell / 2.0          # the lower corner of each step window
    field = m.search_field(step)
    coarse = thin(pts, SEARCH_POINTS)
    sig = sigma(coarse, model)
    reach = float(np.median(np.hypot(coarse[:, 0], coarse[:, 1])))
    rot_step = math.degrees(math.atan2(SEARCH_STEP_MM / 2.0, max(reach, 1.0)))   # moves the median point half a step
    found = []
    for rot in np.arange(0.0, 360.0, rot_step):
        if cancelled():
            return None
        q = place(coarse, 0.0, 0.0, rot, flip)
        for k in range(0, len(gx), 2000):                               # in chunks: bounded memory
            px = gx[k:k + 2000, None] + q[None, :, 0]
            py = gy[k:k + 2000, None] + q[None, :, 1]
            d = m.distance(px, py, field)
            s = np.exp(-0.5 * (d / sig[None, :]) ** 2).mean(axis=1)
            for j in np.argsort(-s)[:SEARCH_PER_ROT]:
                found.append((float(s[j]), float(gx[k + j]), float(gy[k + j]), float(rot)))
    found.sort(reverse=True)
    chosen = []                                     # the best candidates, at least one coarse step apart
    for c in found:
        if all(math.hypot(c[1] - o[1], c[2] - o[2]) > SEARCH_STEP_MM
               or abs((c[3] - o[3] + 180.0) % 360.0 - 180.0) > rot_step for o in chosen):
            chosen.append(c)
            if len(chosen) == SEARCH_KEEP:
                break
    full = thin(pts)
    fsig = sigma(full, model)
    refined = []
    for _, x, y, rot in chosen:
        if cancelled():
            return None
        start = (x + SEARCH_STEP_MM / 2.0, y + SEARCH_STEP_MM / 2.0, rot)
        refined.append(coarse_refine(m, full, fsig, start, flip, model, rot_step))
    if not refined:
        return None
    pose, s = max(refined, key=lambda r: r[1])
    other = max((r[1] for r in refined if apart(r[0], pose, model)), default=0.0)
    return pose, s, other


def coarse_refine(m, pts, sig, pose, flip, model, rot_step):
    """track() from a coarse candidate: first over the coarse step around it (5 x 5 x 5), then track()."""
    best, best_s = tuple(pose), -1.0
    half = SEARCH_STEP_MM / 2.0
    for x in np.linspace(pose[0] - half, pose[0] + half, 5):
        for y in np.linspace(pose[1] - half, pose[1] + half, 5):
            for r in np.linspace(pose[2] - rot_step / 2.0, pose[2] + rot_step / 2.0, 5):
                s = score(m, pts, sig, (x, y, r), flip)
                if s > best_s:
                    best, best_s = (float(x), float(y), float(r)), s
    return track(m, pts, sig, best, flip, model)


def relative(st, pose):
    """The move from where position st says the sensor stands to pose, in the sensor frame it was measured
    in (a point now at p was at R(rot) p + (x, y) then; drift.moved_pose undoes it)."""
    f = -1.0 if st.flip else 1.0
    rot = f * ((pose[2] - st.rot + 180.0) % 360.0 - 180.0)
    a = math.radians(-st.rot)
    dx, dy = pose[0] - st.x, pose[1] - st.y
    x = math.cos(a) * dx - math.sin(a) * dy
    y = math.sin(a) * dx + math.cos(a) * dy
    return rot, f * x, y
