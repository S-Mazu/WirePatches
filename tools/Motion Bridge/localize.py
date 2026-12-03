"""Locating a sensor in the room map (roommap.py): where it stands and how it is turned, from its live scan.

The live points are laid onto the map at a candidate pose; the pose whose points lie closest to the walls
of the map wins (correlative scan matching, as robots find themselves in a known map). People and
objects that are not in the map do not lie on walls and only lower the score, they do not mislead it.

- refine(): searches a small window around a pose, coarse to fine: follows a sensor that was nudged.
- search(): searches all turns and a window of SEARCH_MM around a pose: finds a sensor that was turned far
  (90 degrees) or pushed further; used only when refine() finds no good fit.
- estimate(): what drift.py needs: how the sensor moved relative to where its position says it stands.
"""
import math

import numpy as np

import align

NEAR_MM = 50.0              # a point lies on a wall of the map when it is this close to one
CLIP_MM = 150.0             # distances beyond this count as this (people, objects not in the map)
MAX_POINTS = 400            # live points used (evenly thinned): enough, and fast
SETTLED_FIT = 0.5           # refine() reaching this fit needs no wider search
SEARCH_MM, SEARCH_STEP_MM = 1000.0, 100.0       # search(): window and step of the shift
SEARCH_STEP_DEG = 3.0       # search(): step of the turn


def _thin(pts):
    if len(pts) <= MAX_POINTS:
        return pts
    return pts[np.linspace(0, len(pts) - 1, MAX_POINTS).astype(int)]


def place(pts, x, y, rot, flip):
    """Sensor-frame points (N x 2) at pose (x, y, rot) of a position (mirrored if flip): map points."""
    p = pts * [-1.0, 1.0] if flip else pts
    return align._rot(p, rot) + [x, y]


def score(m, pts, pose, flip):
    """(fit: share of points on a wall, cost: mean clipped distance to the walls) at a pose."""
    q = place(pts, *pose, flip)
    d = m.distance(q[:, 0], q[:, 1])
    return float(np.mean(d < NEAR_MM)), float(np.mean(np.minimum(d, CLIP_MM)))


def refine(m, pts, pose, flip, span_deg=2.0, span_mm=80.0, rounds=4):
    """The best pose in a window around pose, searched on a 5 x 5 x 5 grid that shrinks each round."""
    best = tuple(pose)
    for _ in range(rounds):
        rots = best[2] + np.linspace(-span_deg, span_deg, 5)
        xs = best[0] + np.linspace(-span_mm, span_mm, 5)
        ys = best[1] + np.linspace(-span_mm, span_mm, 5)
        cands = [(x, y, r) for r in rots for x in xs for y in ys]
        costs = [_cost(m, pts, c, flip) for c in cands]
        best = cands[int(np.argmin(costs))]
        span_deg, span_mm = span_deg / 2.0, span_mm / 2.0
    return best


def _cost(m, pts, pose, flip):
    q = place(pts, *pose, flip)
    return float(np.mean(np.minimum(m.distance(q[:, 0], q[:, 1]), CLIP_MM)))


def search(m, pts, pose, flip):
    """The best pose over all turns and within SEARCH_MM of pose, then refined."""
    shifts = np.arange(-SEARCH_MM, SEARCH_MM + 1, SEARCH_STEP_MM)
    gx, gy = np.meshgrid(pose[0] + shifts, pose[1] + shifts)
    gx, gy = gx.ravel(), gy.ravel()
    p = pts * [-1.0, 1.0] if flip else pts
    best = None
    for rot in np.arange(0.0, 360.0, SEARCH_STEP_DEG):
        q = align._rot(p, rot)                                          # turned, then every shift at once
        qx = q[None, :, 0] + gx[:, None]
        qy = q[None, :, 1] + gy[:, None]
        cost = np.minimum(m.distance(qx, qy), CLIP_MM).mean(axis=1)
        k = int(np.argmin(cost))
        if best is None or cost[k] < best[0]:
            best = (float(cost[k]), (float(gx[k]), float(gy[k]), float(rot)))
    return refine(m, pts, best[1], flip, span_deg=SEARCH_STEP_DEG, span_mm=SEARCH_STEP_MM)


def locate(m, pts, st):
    """(pose, fit) of the sensor of position st in map m from its live points (sensor frame, close range left
    out); None without enough points."""
    pts = _thin(pts)
    if len(pts) < 30:
        return None
    pose = refine(m, pts, (st.x, st.y, st.rot), st.flip)
    fit = score(m, pts, pose, st.flip)[0]
    if fit < SETTLED_FIT:
        far = search(m, pts, (st.x, st.y, st.rot), st.flip)
        far_fit = score(m, pts, far, st.flip)[0]
        if far_fit > fit:
            pose, fit = far, far_fit
    return pose, fit


def relative(st, pose):
    """The move from where position st says the sensor stands to pose, in the sensor frame it was measured
    in (as drift.estimate gives it: a point now at p was at R(rot) p + (x, y) then)."""
    f = -1.0 if st.flip else 1.0
    rot = f * ((pose[2] - st.rot + 180.0) % 360.0 - 180.0)
    a = math.radians(-st.rot)
    dx, dy = pose[0] - st.x, pose[1] - st.y
    x = math.cos(a) * dx - math.sin(a) * dy
    y = math.sin(a) * dx + math.cos(a) * dy
    return rot, f * x, y


def estimate(m, pts, st):
    """(rot, x, y, fit after moving, fit as it stands) like drift.estimate, from the room map; None without
    enough points."""
    found = locate(m, pts, st)
    if found is None:
        return None
    pose, fit = found
    fit0 = score(m, _thin(pts), (st.x, st.y, st.rot), st.flip)[0]
    return (*relative(st, pose), fit, fit0)
