"""One folder per recording session: data.csv, intervals.csv, metadata.json."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_ROOT = Path.home() / "GeigerData"
HEADER = ["utc", "seq", "interval_s", "counts", "cpm", "usv_h", "temp_c", "rh_pct", "simulated"]


def _now():
    return datetime.now(timezone.utc)


class Session:
    def __init__(self, root, metadata):
        stamp = _now().strftime("%Y%m%dT%H%M%SZ")
        root = Path(root).expanduser()
        self.path, n = root / stamp, 1
        while self.path.exists():
            n += 1
            self.path = root / f"{stamp}_{n}"
        self.path.mkdir(parents=True)
        self.metadata = {**metadata, "start_utc": _now().isoformat()}
        self._save_metadata()
        self._data = open(self.path / "data.csv", "w", newline="", encoding="utf-8")
        self._gaps = open(self.path / "intervals.csv", "w", encoding="utf-8")
        self._writer = csv.writer(self._data)
        self._writer.writerow(HEADER)
        self._gaps.write("interval_s\n")

    def _save_metadata(self):
        (self.path / "metadata.json").write_text(json.dumps(self.metadata, indent=2), encoding="utf-8")

    def sample(self, *values):
        self._writer.writerow([_now().isoformat(), *values])
        self._data.flush()
        self._gaps.flush()

    def interval(self, seconds):
        self._gaps.write(f"{seconds:.6f}\n")

    def close(self, metadata):
        self._data.close()
        self._gaps.close()
        self.metadata.update(metadata, end_utc=_now().isoformat())
        self._save_metadata()
