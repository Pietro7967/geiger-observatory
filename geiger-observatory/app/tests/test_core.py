from geiger.core import Monitor, parse_env, parse_interval, parse_line


def test_parse():
    assert parse_line("D,3,1000,2\r\n") == (3, 1.0, 2)
    assert parse_line("D,3,0,2") is None
    assert parse_line("garbage") is None


def test_rolling_rate_and_lost_packets():
    m = Monitor()
    for seq in range(100):
        r = m.add(seq, 1.0, 1)
    assert round(r["cpm"]) == 60 and r["total"] == 100
    assert m.add(105, 1.0, 1)["lost"] == 5


def test_environment_and_intervals():
    line = "D,1,1000,2,21.50,44.0"
    assert parse_line(line) == (1, 1.0, 2)
    assert parse_env(line) == (21.5, 44.0)
    assert parse_env("D,1,1000,2,,") == (None, None)
    assert parse_interval("P,2500000") == 2.5
