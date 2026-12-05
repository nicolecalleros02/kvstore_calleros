"""Tests for the Log class in kvstore/log.py"""

from kvstore.log import Log


def test_append_then_replay(tmp_path):
    log = Log(str(tmp_path / "data.db"))
    log.append("SET", ["a", "hello world"])
    assert log.replay() == [("SET", ["a", "hello world"])]


def test_replay_missing_file_returns_empty(tmp_path):
    log = Log(str(tmp_path / "nope.db"))
    assert log.replay() == []


def test_special_characters_round_trip(tmp_path):
    log = Log(str(tmp_path / "data.db"))
    value = 'say "hi"\nback\\slash'
    log.append("SET", ["k", value])
    assert log.replay() == [("SET", ["k", value])]


def test_corrupt_last_line_is_skipped(tmp_path):
    path = str(tmp_path / "data.db")
    log = Log(path)
    log.append("SET", ["a", "1"])
    with open(path, "a", encoding="utf-8") as f:
        f.write('["SET", "b", "par')  # half-written record, no newline
    assert log.replay() == [("SET", ["a", "1"])]


def test_records_replay_in_order(tmp_path):
    log = Log(str(tmp_path / "data.db"))
    log.append("SET", ["a", "1"])
    log.append("SET", ["a", "2"])
    log.append("DEL", ["a"])
    assert log.replay() == [
        ("SET", ["a", "1"]),
        ("SET", ["a", "2"]),
        ("DEL", ["a"]),
    ]
