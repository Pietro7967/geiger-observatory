"""Statistics, environment and long-term tabs."""
import csv
from datetime import datetime
from math import exp, lgamma, log

import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import QFileDialog, QPushButton, QVBoxLayout, QWidget

BIN_S = 10  # seconds per Poisson sample


def plot(left, bottom):
    widget = pg.PlotWidget(background="#0f0c0c")
    widget.setLabel("left", left)
    widget.setLabel("bottom", bottom)
    widget.showGrid(x=True, y=True, alpha=0.2)
    return widget


def poisson_expected(samples):
    """k values and expected frequencies for a Poisson with the sample mean."""
    mean = sum(samples) / len(samples)
    k = np.arange(max(samples) + 1)
    if not mean:
        return k, np.array([float(len(samples))])
    return k, np.array([len(samples) * exp(i * log(mean) - mean - lgamma(i + 1)) for i in k])


def hourly_means(path):
    """(hours since start, mean CPM) from a recorded CSV."""
    bins = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            t = datetime.fromisoformat(row["utc"]).timestamp()
            bins.setdefault(int(t // 3600), []).append((int(row["counts"]), float(row["interval_s"])))
    if not bins:
        return [], []
    first = min(bins)
    keys = sorted(bins)
    return ([k - first for k in keys],
            [60 * sum(c for c, _ in bins[k]) / sum(s for _, s in bins[k]) for k in keys])


class AnalysisTabs:
    def __init__(self, tabs):
        self.tabs = tabs
        self.gaps_plot = plot("Pulses", "Interval between pulses (s)")
        self.poisson_plot = plot("Occurrences", f"Counts per {BIN_S} s")
        self.temp_plot = plot("Temperature (°C)", "Live time (s)")
        self.rh_plot = plot("Humidity (%)", "Live time (s)")
        self.long_plot = plot("Mean CPM", "Hour")
        env, long_page = QWidget(), QWidget()
        for page, widgets in ((env, (self.temp_plot, self.rh_plot)), (long_page, (self.long_plot,))):
            layout = QVBoxLayout(page)
            for w in widgets:
                layout.addWidget(w)
        button = QPushButton("Load recorded CSV")
        button.clicked.connect(self.load)
        long_page.layout().addWidget(button)
        for widget, name in ((self.gaps_plot, "Intervals"), (self.poisson_plot, "Poisson"),
                             (env, "Environment"), (long_page, "Long term")):
            tabs.addTab(widget, name)

    def reset(self):
        self.gaps, self.samples, self.env = [], [], []
        self.acc_s = self.acc_n = 0
        self.hours = {}
        for p in (self.gaps_plot, self.poisson_plot, self.temp_plot, self.rh_plot, self.long_plot):
            p.clear()

    def add_interval(self, seconds):
        self.gaps.append(seconds)
        del self.gaps[:-100000]

    def add_sample(self, live_s, interval, counts, env):
        self.acc_s += interval
        self.acc_n += counts
        if self.acc_s >= BIN_S - 0.05:
            self.samples.append(self.acc_n)
            self.acc_s = self.acc_n = 0
        hour = self.hours.setdefault(int(live_s // 3600), [0, 0.0])
        hour[0] += counts
        hour[1] += interval
        if env[0] is not None:
            self.env.append((live_s, *env))
            del self.env[:-86400]
        if int(live_s) % 5 == 0:
            self.redraw()

    def redraw(self):
        if len(self.gaps) > 10:
            y, edges = np.histogram(self.gaps, bins=30)
            rate = len(self.gaps) / sum(self.gaps)
            self.gaps_plot.clear()
            self.gaps_plot.plot(edges, y, stepMode="center", fillLevel=0, brush=(224, 33, 40, 90))
            self.gaps_plot.plot((edges[:-1] + edges[1:]) / 2,
                                len(self.gaps) * -np.diff(np.exp(-rate * edges)), pen="w")
        if len(self.samples) > 5:
            k, expected = poisson_expected(self.samples)
            self.poisson_plot.clear()
            self.poisson_plot.addItem(pg.BarGraphItem(
                x=k, height=np.bincount(self.samples, minlength=len(k)), width=0.8, brush="#a3141a"))
            self.poisson_plot.plot(k, expected, pen="w", symbol="o", symbolBrush="#f2eded")
        if self.env:
            t, temp, rh = zip(*self.env)
            self.temp_plot.clear()
            self.temp_plot.plot(t, temp, pen="#ff3b42")
            self.rh_plot.clear()
            self.rh_plot.plot(t, rh, pen="#f2eded")
        self.long_plot.clear()
        self.long_plot.plot(list(self.hours), [60 * n / s for n, s in self.hours.values()],
                            pen="#ff3b42", symbol="o")

    def load(self):
        path, _ = QFileDialog.getOpenFileName(None, "Open recording", str(self.data_dir), "CSV (*.csv)")
        if not path:
            return
        try:
            x, y = hourly_means(path)
        except (OSError, KeyError, ValueError, ZeroDivisionError) as exc:
            self.long_plot.setTitle(f"Cannot read file: {exc}")
            return
        self.long_plot.clear()
        self.long_plot.setTitle(path)
        self.long_plot.plot(x, y, pen="#ff3b42", symbol="o")
