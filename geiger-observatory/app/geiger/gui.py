import json
import random
import sys
from pathlib import Path

import pyqtgraph as pg
import serial
from PySide6.QtCore import QSettings, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (QApplication, QComboBox, QDoubleSpinBox, QFileDialog, QFrame,
                               QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton,
                               QTabWidget, QVBoxLayout, QWidget)
from serial.tools import list_ports

from .core import J305_USV_H_PER_CPM, Monitor, parse_env, parse_interval, parse_line
from .storage import DEFAULT_ROOT, Session
from .tabs import AnalysisTabs, plot
from .theme import STYLE

ICON = str(Path(__file__).parent / "assets" / "geiger-observatory.svg")


def label(text, name=None):
    widget = QLabel(text)
    if name:
        widget.setObjectName(name)
    return widget


def button(text, slot, name=None):
    widget = QPushButton(text)
    widget.clicked.connect(lambda _=False: slot())
    if name:
        widget.setObjectName(name)
    return widget


class Card(QFrame):
    def __init__(self, caption):
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        self.value, self.detail = label("—", "Value"), label(" ", "Caption")
        for widget in (label(caption, "Caption"), self.value, self.detail):
            layout.addWidget(widget)

    def set(self, value, detail):
        self.value.setText(value)
        self.detail.setText(detail)

    def alarm(self, on):
        if self.property("alarm") != on:
            self.setProperty("alarm", on)
            self.style().unpolish(self)
            self.style().polish(self)


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Geiger Observatory")
        self.resize(1180, 760)
        self.port = self.session = None
        self.demo = False
        self.buffer = b""
        self.settings = QSettings("GeigerObservatory", "GeigerObservatory")
        self.data_dir = Path(str(self.settings.value("data_dir", str(DEFAULT_ROOT))))
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(18, 14, 18, 8)
        layout.setSpacing(12)

        header = QHBoxLayout()
        layout.addLayout(header)
        logo = QLabel()
        logo.setPixmap(QIcon(ICON).pixmap(40, 40))
        header.addWidget(logo)
        header.addWidget(label("GEIGER OBSERVATORY", "Title"))
        header.addStretch()
        self.ports = QComboBox()
        self.ports.setMinimumWidth(170)
        header.addWidget(self.ports)
        header.addWidget(button("⟳", self.refresh))
        header.addWidget(button("Connect", self.connect_port, "Primary"))
        header.addWidget(button("Demo", self.start_demo))
        header.addWidget(button("Stop", self.stop))

        cards = QHBoxLayout()
        cards.setSpacing(12)
        layout.addLayout(cards)
        self.cards = [Card(c) for c in ("COUNT RATE", "DOSE RATE (ESTIMATE)", "SESSION", "ENVIRONMENT")]
        for card in self.cards:
            cards.addWidget(card, 1)

        self.plot = plot("CPM (rolling)", "Live time (s)")
        self.curve = self.plot.plot(pen=pg.mkPen("#ff3b42", width=2), fillLevel=0,
                                    brush=(224, 33, 40, 45))
        self.tabs = QTabWidget()
        self.tabs.addTab(self.plot, "Live")
        self.analysis = AnalysisTabs(self.tabs)
        self.analysis.data_dir = self.data_dir
        layout.addWidget(self.tabs, 1)

        panel = QFrame()
        panel.setObjectName("Panel")
        box = QVBoxLayout(panel)
        layout.addWidget(panel)
        meta = QHBoxLayout()
        box.addLayout(meta)
        self.meta = {}
        for key, hint in (("location", "Location"), ("floor", "Floor / indoor or outdoor"),
                          ("sample_distance", "Sample and distance"), ("notes", "Notes")):
            self.meta[key] = QLineEdit()
            self.meta[key].setPlaceholderText(hint)
            meta.addWidget(self.meta[key])
        row = QHBoxLayout()
        box.addLayout(row)
        self.record_button = button("● Record", self.record, "Record")
        self.record_button.setCheckable(True)
        row.addWidget(self.record_button)
        row.addWidget(button("Data folder…", self.choose_folder))
        row.addWidget(button("Open folder", self.open_folder))
        self.folder_label = label(str(self.data_dir), "Caption")
        row.addWidget(self.folder_label)
        row.addStretch()
        self.factor, self.alarm = QDoubleSpinBox(), QDoubleSpinBox()
        self.factor.setDecimals(5)
        self.factor.setSingleStep(0.0001)
        self.factor.setValue(J305_USV_H_PER_CPM)
        self.alarm.setRange(0.05, 1000)
        self.alarm.setValue(0.5)
        for text, spin in (("µSv/h per CPM", self.factor), ("Alarm µSv/h", self.alarm)):
            row.addWidget(label(text, "Caption"))
            row.addWidget(spin)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.refresh()
        self.reset()
        self.statusBar().showMessage("Ready · indicative dose only, not for safety decisions")

    def reset(self):
        self.monitor = Monitor(factor=self.factor.value())
        self.times, self.values = [], []
        self.curve.setData([], [])
        self.analysis.reset()
        for card in self.cards:
            card.set("—", " ")
            card.alarm(False)

    def refresh(self):
        self.ports.clear()
        self.ports.addItems([p.device for p in list_ports.comports()])

    def connect_port(self):
        self.stop()
        try:
            self.port = serial.Serial(self.ports.currentText(), 115200, timeout=0)
        except (serial.SerialException, ValueError) as exc:
            self.statusBar().showMessage(f"Connection failed: {exc}")
            return
        self.reset()
        self.timer.start(200)
        self.statusBar().showMessage("Connected, waiting for data…")

    def start_demo(self):
        self.stop()
        self.reset()
        self.demo, self.demo_seq, self.demo_next = True, 0, random.expovariate(25 / 60)
        self.timer.start(1000)
        self.statusBar().showMessage("DEMO: simulated data")

    def stop(self):
        self.timer.stop()
        self.stop_recording()
        if self.port:
            self.port.close()
        self.port = None
        self.demo, self.buffer = False, b""
        self.statusBar().showMessage("Stopped")

    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Data folder", str(self.data_dir))
        if path:
            self.data_dir = self.analysis.data_dir = Path(path)
            self.settings.setValue("data_dir", path)
            self.folder_label.setText(path)

    def open_folder(self):
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.statusBar().showMessage(f"Cannot create folder: {exc}")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.data_dir)))

    def metadata(self):
        return {k: w.text() for k, w in self.meta.items()} | {"usv_h_per_cpm": self.factor.value()}

    def record(self):
        if self.session:
            self.stop_recording()
            return
        if not (self.port or self.demo):
            self.record_button.setChecked(False)
            self.statusBar().showMessage("Connect a device or start the demo before recording")
            return
        try:
            self.session = Session(self.data_dir, self.metadata() | {"simulated": self.demo})
        except OSError as exc:
            self.record_button.setChecked(False)
            self.statusBar().showMessage(f"Cannot record: {exc}")
            return
        self.record_button.setChecked(True)
        self.record_button.setText("■ Stop recording")
        self.statusBar().showMessage(f"Recording to {self.session.path}")

    def stop_recording(self):
        if self.session:
            self.session.close(self.metadata())
            self.statusBar().showMessage(f"Saved in {self.session.path}")
            self.session = None
        self.record_button.setChecked(False)
        self.record_button.setText("● Record")

    def interval(self, seconds):
        self.analysis.add_interval(seconds)
        if self.session:
            self.session.interval(seconds)

    def poll(self):
        if self.demo:
            n = 0
            while self.demo_next < 1.0:
                gap = random.expovariate(25 / 60)
                self.demo_next += gap
                self.interval(gap)
                n += 1
            self.demo_next -= 1.0
            self.sample(self.demo_seq, 1.0, n, (21 + random.gauss(0, .1), 45 + random.gauss(0, .5)))
            self.demo_seq += 1
            return
        try:
            self.buffer += self.port.read(4096)
        except serial.SerialException as exc:
            self.stop()
            self.statusBar().showMessage(f"Device lost: {exc}")
            return
        *lines, self.buffer = self.buffer.split(b"\n")
        for raw in lines:
            line = raw.decode("ascii", "ignore")
            gap, parsed = parse_interval(line), parse_line(line)
            if gap:
                self.interval(gap)
            elif parsed:
                self.sample(*parsed, parse_env(line))

    def sample(self, seq, interval, counts, env=(None, None)):
        self.monitor.factor = self.factor.value()
        r = self.monitor.add(seq, interval, counts)
        self.cards[0].set(f"{r['cpm']:.1f} CPM", f"± {r['cpm_err']:.1f} · window {r['window_s']:.0f} s")
        self.cards[1].set(f"{r['dose']:.3f} µSv/h", f"± {r['dose_err']:.3f}")
        self.cards[2].set(f"{r['total']}", f"counts · {r['total'] * self.factor.value() / 60:.4f} µSv · "
                                           f"mean {r['mean_cpm']:.1f} CPM")
        if env[0] is None:
            self.cards[3].set("—", "no sensor")
        else:
            self.cards[3].set(f"{env[0]:.1f} °C", f"humidity {env[1]:.0f} %")
        high = r["window_s"] >= 30 and r["dose"] > self.alarm.value()
        self.cards[1].alarm(high)
        self.analysis.add_sample(self.monitor.live_s, interval, counts, env)
        self.times.append(self.monitor.live_s)
        self.values.append(r["cpm"])
        del self.times[:-3600], self.values[:-3600]
        self.curve.setData(self.times, self.values)
        self.statusBar().showMessage(
            ("DEMO · " if self.demo else "") + ("ALARM · " if high else "")
            + f"{r['cps']:.0f} CPS · lost packets {r['lost']}" + (" · REC" if self.session else ""))
        if self.session:
            try:
                self.session.sample(seq, interval, counts, round(r["cpm"], 2), round(r["dose"], 4),
                                    *env, int(self.demo))
            except OSError as exc:
                self.statusBar().showMessage(f"Recording failed: {exc}")
                self.session = None
                self.stop_recording()

    def closeEvent(self, event):
        self.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Geiger Observatory")
    app.setDesktopFileName("geiger-observatory")
    app.setWindowIcon(QIcon(ICON))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = Window()
    window.show()
    sys.exit(app.exec())
