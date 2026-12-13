import json

from geiger.storage import Session


def test_session_folder(tmp_path):
    a, b = Session(tmp_path, {"notes": ""}), Session(tmp_path, {})
    assert a.path != b.path
    a.interval(1.5)
    a.sample(0, 1.0, 2, 120, 0.97, None, None, 0)
    a.close({"notes": "cantina"})
    b.close({})
    assert len((a.path / "data.csv").read_text().splitlines()) == 2
    assert json.loads((a.path / "metadata.json").read_text())["notes"] == "cantina"
