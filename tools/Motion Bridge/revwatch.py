"""Each revolution of a sensor against its last few seconds: is it the same view, or massively different?

A ring buffer per sensor holds its accepted revolutions of the last BUFFER_S. Every new revolution is
compared with it, direction by direction (the background model of video surveillance, Stauffer and
Grimson, used per lidar beam):

- From the buffer, each 0.5 degree direction has a mean distance, a spread and a share of returns.
- A point of the new revolution is the same as before when it lies within MATCH_SIGMA spreads of the mean
  of its direction or of a neighbouring one. The neighbours cover the angle error of the sensor (datasheet:
  yaw error up to 1 degree), so the edge of a column that flickers between the column and the wall behind
  it is not a change. The spread is the one measured in the buffer, at least the datasheet's STD for that
  distance, so a buffer of a perfectly still room does not count the sensor's own noise as change.
- A direction without a return (nothing, or only something inside the near field: a hand, a box over the
  sensor) is the same as before only where the buffer had no return either.
- A point in a direction the buffer never measured (around it) is not judged: the first revolution after a
  start is often only part of a turn. The share is taken of the judged points.

A revolution of which DIFFERENT_SHARE or more is different is dropped: it goes neither into the field nor
into the buffer. This is what happens when the sensor falls, is covered or is carried away, or when someone
stands so close that they fill half of its view. Several people moving through the room change far less
than half of it. (A person 50 cm wide fills 103 degrees at 20 cm: less than a third of the view; a person in
front of a sensor stays in the field as what it is, unless they cover it.)

When no revolution was accepted for BUFFER_S, the sensor is lost: its data are not used. Meanwhile the
dropped revolutions are collected in a second buffer; when they have agreed with each other for BUFFER_S,
the sensor sees something steady again (candidate()). The engine then looks for it in the room map:
found, the candidate buffer becomes its buffer (adopt()) and it works on from there. When a revolution fits
the old buffer again (the hand was taken away), it is simply accepted.

Numbers: BUFFER_S and DIFFERENT_SHARE were set by the user; MATCH_SIGMA is Stauffer and Grimson's; a
direction has a return when at least half of its measurements returned, as in scene.py.
"""
from collections import deque

import numpy as np

import lidar
from scene import BINS, bin_of

BUFFER_S = 3.0              # length of the ring buffer (set by the user)
DIFFERENT_SHARE = 0.5       # a revolution this different from the buffer is dropped (set by the user)
MATCH_SIGMA = 2.5           # a point within this many spreads of a direction's mean is the same (Stauffer, Grimson)
RETURN_SHARE = 0.5          # a direction has a return when at least this share of its measurements returned
BIN_DEG = 360.0 / BINS


class Stats:
    """Per direction of a set of revolutions: measurements, share of returns, mean and spread of the returns."""

    def __init__(self, revs, near_mm, model):
        a = np.concatenate([r.angle for r in revs])
        d = np.concatenate([r.dist for r in revs]).astype(np.float64)
        b = bin_of(a)
        ret = d >= near_mm
        self.n = np.bincount(b, minlength=BINS)
        n_ret = np.bincount(b[ret], minlength=BINS)
        s1 = np.bincount(b[ret], d[ret], minlength=BINS)
        s2 = np.bincount(b[ret], d[ret] ** 2, minlength=BINS)
        with np.errstate(invalid='ignore', divide='ignore'):
            self.share = np.where(self.n > 0, n_ret / np.maximum(self.n, 1), np.nan)
            self.mean = np.where(n_ret > 0, s1 / np.maximum(n_ret, 1), np.nan)
            var = np.where(n_ret > 1, s2 / np.maximum(n_ret, 1) - self.mean ** 2, 0.0)
        self.sigma = np.maximum(np.sqrt(np.maximum(var, 0.0)), lidar.std_mm(model, np.nan_to_num(self.mean)))
        self.returns = self.share >= RETURN_SHARE           # nan (never measured) compares False
        self.empty = self.share < RETURN_SHARE
        self.width = max(1, int(np.ceil(lidar.spec(model)['yaw_deg'] / BIN_DEG)))


def _share(judged):
    diff, known = judged
    return float(diff[known].mean()) if known.any() else 0.0


def different(rev, stats, near_mm):
    """(different, judged): per point of rev whether it is not the same as in stats, and whether the buffer
    measured its direction at all (see the module text)."""
    b = bin_of(rev.angle)
    d = rev.dist.astype(np.float64)
    ret = d >= near_mm
    same = np.zeros(len(d), bool)
    known = np.zeros(len(d), bool)
    for k in range(-stats.width, stats.width + 1):
        nb = (b + k) % BINS
        near = np.abs(d - stats.mean[nb]) <= MATCH_SIGMA * stats.sigma[nb]
        same |= np.where(ret, stats.returns[nb] & near, stats.empty[nb])
        known |= stats.n[nb] > 0
    return ~same & known, known


def breakdown(rev, stats, near_mm):
    """What a dropped revolution consists of, as shares of its judged points (for the log): 'same', 'closer'
    and 'farther' than its direction in the buffer, 'near' (inside the near field where the buffer had a
    return: covered), 'gone' (no return where the buffer had one), 'new' (a return where it had none)."""
    diff, known = different(rev, stats, near_mm)
    b = bin_of(rev.angle)
    d = rev.dist.astype(np.float64)
    had = stats.returns[b]
    n = max(int(known.sum()), 1)
    out = {'same': (~diff & known).sum()}
    out['near'] = (diff & had & (d > 0) & (d < near_mm)).sum()
    out['gone'] = (diff & had & (d <= 0)).sum()
    ret = d >= near_mm
    out['closer'] = (diff & had & ret & (d < stats.mean[b])).sum()
    out['farther'] = (diff & had & ret & (d >= stats.mean[b])).sum()
    out['new'] = (diff & ~had & ret).sum()
    return {k: int(v) * 100 // n for k, v in out.items()}


def share_different(rev, revs, near_mm, model):
    """Share of the points of rev that differ from revs."""
    if not len(rev.dist):
        return 1.0
    return _share(different(rev, Stats(revs, near_mm, model), near_mm))


class RevWatch:
    """The ring buffer of one sensor and what became of its revolutions."""

    def __init__(self):
        self.buf = deque()          # accepted revolutions, the newest last, spanning at most BUFFER_S
        self.cand = deque()         # dropped revolutions that agree with each other (while it is dropped or lost)
        self.last_ok_t = None       # time of the last accepted revolution
        self.last_t = None          # time of the last revolution at all
        self.last_share = 0.0       # share of the last revolution that differed from the buffer
        self.dropped = 0            # revolutions dropped since the start
        self.last_breakdown = {}    # what the last dropped revolution consisted of (breakdown())
        self._stats, self._stats_key = None, None

    def _buffer_stats(self, near_mm, model):
        key = (id(self.buf[0]), id(self.buf[-1]), len(self.buf), near_mm, model)
        if key != self._stats_key:
            self._stats, self._stats_key = Stats(list(self.buf), near_mm, model), key
        return self._stats

    def add(self, rev, near_mm, model):
        """Takes one revolution; True when it was accepted (it may go into the field)."""
        self.last_t = rev.t
        if not self.buf:
            self._accept(rev)
            return True
        stats = self._buffer_stats(near_mm, model)
        self.last_share = _share(different(rev, stats, near_mm)) if len(rev.dist) else 1.0
        if self.last_share < DIFFERENT_SHARE:
            self._accept(rev)
            self.cand.clear()
            return True
        self.dropped += 1
        self.last_breakdown = breakdown(rev, stats, near_mm)
        if self.cand and share_different(rev, list(self.cand), near_mm, model) >= DIFFERENT_SHARE:
            self.cand.clear()                       # it changes still: start collecting again
        self.cand.append(rev)
        while self.cand and rev.t - self.cand[0].t > BUFFER_S:
            self.cand.popleft()
        return False

    def _accept(self, rev):
        self.buf.append(rev)
        while rev.t - self.buf[0].t > BUFFER_S:
            self.buf.popleft()
        self.last_ok_t = rev.t

    @property
    def lost(self):
        """No revolution accepted for BUFFER_S while revolutions arrive."""
        return self.last_ok_t is not None and self.last_t - self.last_ok_t >= BUFFER_S

    @property
    def dropping(self):
        """The last revolution was dropped."""
        return self.last_ok_t is not None and self.last_t != self.last_ok_t

    def candidate(self):
        """The dropped revolutions, when they have agreed with each other for BUFFER_S: the sensor sees something
        steady again (somewhere else, or still covered). None otherwise."""
        if not self.cand:
            return None
        period = 1.0 / self.cand[-1].hz if self.cand[-1].hz > 0 else 1.0 / lidar.TURNS_HZ
        if self.cand[-1].t - self.cand[0].t >= BUFFER_S - period:     # spans the buffer, give or take one turn
            return list(self.cand)
        return None

    def adopt(self):
        """The candidate revolutions become the buffer: the sensor was found where it stands now."""
        if not self.cand:
            return
        self.buf = deque(self.cand)
        self.cand = deque()
        self.last_ok_t = self.buf[-1].t
        self._stats_key = None

    def reset(self):
        """Forgets everything (the room was measured again, the sensor was replaced)."""
        self.__init__()
