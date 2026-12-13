"""Protocol parsing and counting statistics (no GUI dependencies)."""
from collections import deque
from math import sqrt

J305_USV_H_PER_CPM = 0.00812  # nominal; not a calibration


def parse_line(line):
    """Return (seq, interval_s, counts), or None for a malformed line."""
    parts = line.strip().split(",")
    if len(parts) not in (4, 6) or parts[0] != "D":
        return None
    try:
        seq, ms, n = (int(p) for p in parts[1:4])
    except ValueError:
        return None
    if seq < 0 or ms <= 0 or n < 0:
        return None
    return seq, ms / 1000, n


def parse_env(line):
    """(temperature_C, humidity_%) from a data line; None where unavailable."""
    parts = line.strip().split(",")
    try:
        t, h = float(parts[4]), float(parts[5])
    except (IndexError, ValueError):
        return None, None
    return (t, h) if -40 <= t <= 125 and 0 <= h <= 100 else (None, None)


def parse_interval(line):
    """Seconds between two pulses from a P line, else None."""
    parts = line.strip().split(",")
    if len(parts) == 2 and parts[0] == "P" and parts[1].isdigit():
        return int(parts[1]) / 1e6 or None
    return None


class Monitor:
    def __init__(self, window_s=60.0, factor=J305_USV_H_PER_CPM):
        self.window_s, self.factor = window_s, factor
        self.window = deque()
        self.total = 0
        self.live_s = 0.0
        self.lost = 0
        self.last_seq = None

    def add(self, seq, interval_s, counts):
        if self.last_seq is not None:
            if seq > self.last_seq + 1:
                self.lost += seq - self.last_seq - 1
            elif seq <= self.last_seq:  # board restarted
                self.window.clear()
        self.last_seq = seq
        self.window.append((interval_s, counts))
        while len(self.window) > 1 and sum(t for t, _ in self.window) > self.window_s + 0.5:
            self.window.popleft()
        self.total += counts
        self.live_s += interval_s
        t = sum(t for t, _ in self.window)
        n = sum(c for _, c in self.window)
        cpm, err = 60 * n / t, 60 * sqrt(n) / t  # Poisson 1 sigma
        return dict(cps=counts / interval_s, cpm=cpm, cpm_err=err,
                    dose=cpm * self.factor, dose_err=err * self.factor,
                    mean_cpm=60 * self.total / self.live_s, window_s=t,
                    total=self.total, lost=self.lost)
