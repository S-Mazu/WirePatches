"""Following each sensor in the room map: small moves are corrected, a sensor that no longer fits is lost.

revwatch.py decides per revolution whether a sensor still sees what it saw a moment ago. Every accepted
revolution is then placed in the room map (localize.track, from where the sensor was last found). The
offsets between the found pose and the pose of its position are collected over the last BUFFER_S:

- Their mean is the move. It is corrected (moved_pose, moved_background: the position and the measurement
  turn and shift with the sensor, as by hand) when it is larger than what the sensor can resolve (a turn of
  its angle step, datasheet; a shift of FINE_MM, the data are whole millimetres) and when it is
  MATCH_SIGMA standard errors away from zero, so that the scatter of single revolutions never moves it.
  Only a steady window counts: its first and second half must agree within MATCH_SIGMA standard errors, so
  a window that still holds revolutions from before a bump does not correct by half of it. Successive
  revolutions are not independent (their offsets wander together), so every standard error uses the
  effective number of samples n (1 - rho) / (1 + rho), with rho the correlation of neighbouring offsets
  measured in the window (the usual correction for an autocorrelated series, AR(1)).
- How well the revolutions fit the map is followed as in Augmented MCL (Thrun, Burgard, Fox, Probabilistic
  Robotics 8.3.5): a long-term mean w_slow and a short-term mean w_fast of the score, with ALPHA_SLOW and
  ALPHA_FAST as in Beluga AMCL. Both start at the score of the sensor's own empty-room measurement at its
  position (start()): how well it fits where it was measured, not how well its first live turn happens to
  fit (in a venue that was not measured, that would make a bad fit count as normal). When w_fast falls below FIT_SHARE of w_slow, the sensor no longer fits where
  it stands: it is lost. A sensor found by a search (localize.search) counts as found when its score
  reaches FIT_SHARE of its own w_slow. FIT_SHARE is the 50 % the user set for "massively different".
"""
import math
from collections import deque

import numpy as np

import lidar
from localize import FINE_MM
from revwatch import BUFFER_S, MATCH_SIGMA, RevWatch
from scene import BINS, bin_of, to_xy

ALPHA_SLOW, ALPHA_FAST = 0.001, 0.1             # long- and short-term mean of the score (Beluga AMCL defaults)
FIT_SHARE = 0.5             # below this share of its normal score a sensor does not fit (the user's 50 %)


def describe(rot, x, y):
    """'turned 3.2 degrees to the left, shifted 4 cm' (seen from above; left = counter-clockwise)."""
    parts = []
    if abs(rot) >= 0.05:
        parts.append(f'turned {abs(rot):.1f} degrees to the {"left" if rot > 0 else "right"}')
    shift = math.hypot(x, y)
    if shift >= 10.0:
        parts.append(f'shifted {shift / 10:.1f} cm')
    elif shift >= FINE_MM:
        parts.append(f'shifted {shift:.0f} mm')
    return ', '.join(parts) or 'barely moved'


def n_eff(e):
    """Effective number of samples per column of e (rows in time order): n (1 - rho) / (1 + rho) with rho the
    lag-1 correlation, taken as 0 when negative (never more samples than there are), at least 1."""
    n = len(e)
    d = e - e.mean(axis=0)
    den = (d * d).sum(axis=0)
    with np.errstate(invalid='ignore', divide='ignore'):
        rho = np.where(den > 0, (d[1:] * d[:-1]).sum(axis=0) / den, 0.0)
    rho = np.clip(rho, 0.0, 1.0 - 1e-9)
    return np.maximum(n * (1.0 - rho) / (1.0 + rho), 1.0)


class Follow:
    """The poses found for one sensor and how well it fits the map."""

    def __init__(self):
        self.est = deque()          # (t, rot, x, y): offsets from its position, the newest last, spanning BUFFER_S
        self.pose = None            # where it was found last (map: x, y, rot), the start of the next search
        self.w_slow = None          # long-term mean score (its normal fit)
        self.w_fast = None          # short-term mean score

    def start(self, s):
        """The normal fit: the score of its empty-room measurement where it was measured."""
        self.w_slow = self.w_fast = s

    def add(self, t, rel, pose, s):
        self.pose = pose
        if self.w_slow is None:
            self.w_slow = self.w_fast = s
        elif self.w_fast is None:                   # just found again: the short-term mean starts anew
            self.w_fast = s
        else:
            self.w_slow += ALPHA_SLOW * (s - self.w_slow)
            self.w_fast += ALPHA_FAST * (s - self.w_fast)
        self.est.append((t, *rel))
        while t - self.est[0][0] > BUFFER_S:
            self.est.popleft()

    @property
    def fits(self):
        return self.w_slow is None or self.w_fast is None or self.w_fast >= FIT_SHARE * self.w_slow

    def found(self, s):
        """A search found the sensor with score s: is that its normal fit?"""
        return self.w_slow is None or s >= FIT_SHARE * self.w_slow

    def move(self, model, period):
        """(rot, x, y) to correct, or None: the mean offset over BUFFER_S when it is resolvable and significant."""
        return self.judge(model, period)[1]

    def judge(self, model, period):
        """('wait', None): the window is not full or not steady; ('still', None): steady where its position says;
        ('moved', (rot, x, y)): steady somewhere else."""
        if len(self.est) < 2 or self.est[-1][0] - self.est[0][0] < BUFFER_S - period:
            return 'wait', None
        e = np.array([v[1:] for v in self.est])
        mean = e.mean(axis=0)
        se = e.std(axis=0, ddof=1) / np.sqrt(n_eff(e))
        h = len(e) // 2
        if h >= 2:                                  # steady: both halves agree (a two-sample test at MATCH_SIGMA)
            a, b = e[:h], e[h:]
            se2 = np.sqrt(a.var(axis=0, ddof=1) / n_eff(a) + b.var(axis=0, ddof=1) / n_eff(b))
            gap = np.abs(a.mean(axis=0) - b.mean(axis=0))
            if gap[0] > MATCH_SIGMA * se2[0] or math.hypot(*gap[1:]) > MATCH_SIGMA * math.hypot(*se2[1:]):
                return 'wait', None
        turn = abs(mean[0]) >= max(lidar.spec(model)['step_deg'], MATCH_SIGMA * se[0])
        shift = math.hypot(*mean[1:])
        push = shift >= max(FINE_MM, MATCH_SIGMA * math.hypot(*se[1:]))
        return ('moved', tuple(float(v) for v in mean)) if turn or push else ('still', None)

    def restart(self):
        """The position was corrected or the sensor found elsewhere: the offsets start again from zero."""
        self.est.clear()
        self.pose = None

    def found_again(self):
        """After a search found it: the offsets and the short-term mean start anew, as AMCL resets its means after
        placing new poses (pf.c, pf_update_resample); the long-term mean stays its normal fit."""
        self.restart()
        self.w_fast = None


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
    """The state of every sensor: its ring buffer (revwatch.py), how it is followed, and what the window shows."""

    def __init__(self):
        self.rev = {}               # sid -> RevWatch
        self.follow = {}            # sid -> Follow
        self.moved = {}             # sid -> (rot, x, y): a move found, waiting for Correct (Auto-correct off)
        self.lost = set()           # sensors whose data are not used: covered, fallen, carried away, not fitting
        self.found_at = {}          # sid -> time it was found somewhere else by a search
        self.confirming = {}        # sid -> a find being confirmed (engine._confirm): still out of the field

    def of(self, sid):
        if sid not in self.rev:
            self.rev[sid], self.follow[sid] = RevWatch(), Follow()
        return self.rev[sid], self.follow[sid]

    def forget(self, sid):
        for d in (self.rev, self.follow, self.moved, self.found_at, self.confirming):
            d.pop(sid, None)
        self.lost.discard(sid)
