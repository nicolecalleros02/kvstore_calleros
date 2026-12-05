from kvstore.cli import Session, execute, parse
from kvstore.log import Log
from kvstore.responses import (
    ERR_NOT_INTEGER,
    ERR_UNKNOWN_COMMAND,
    ERR_WRONG_ARGS,
    ERR_WRONGTYPE,
    NIL,
    OK,
)
from kvstore.store import Store


def test_parse_blank_line_returns_none():
    assert parse("   \n") is None


def test_parse_is_case_insensitive():
    assert parse("get a") == ("GET", ["a"])


def test_parse_set_keeps_spaces_in_value():
    assert parse("SET a hello world") == ("SET", ["a", "hello world"])


def test_execute_set_then_get():
    store = Store()
    assert execute(store, "SET", ["a", "1"]) == OK
    assert execute(store, "GET", ["a"]) == "1"


def test_execute_get_missing_key():
    store = Store()
    assert execute(store, "GET", ["missing"]) == NIL


def test_execute_del_then_exists():
    store = Store()
    execute(store, "SET", ["a", "1"])
    assert execute(store, "EXISTS", ["a"]) == "1"
    assert execute(store, "DEL", ["a"]) == "1"
    assert execute(store, "EXISTS", ["a"]) == "0"


def test_execute_set_missing_value_is_wrong_args():
    store = Store()
    assert execute(store, "SET", ["a"]) == ERR_WRONG_ARGS


def test_execute_get_without_key_is_wrong_args():
    store = Store()
    assert execute(store, "GET", []) == ERR_WRONG_ARGS


def test_execute_unknown_command():
    store = Store()
    assert execute(store, "BOGUS", []) == ERR_UNKNOWN_COMMAND


def test_parse_handles_windows_line_endings():
    assert parse("GET a\r\n") == ("GET", ["a"])


def test_restart_restores_state(tmp_path):
    log = Log(str(tmp_path / "data.db"))
    first = Store()
    execute(first, "SET", ["a", "1"], log)
    execute(first, "SET", ["a", "2"], log)  # last write wins
    execute(first, "SET", ["b", "x"], log)
    execute(first, "DEL", ["b"], log)

    second = Store()  # simulates a fresh process
    for command, args in log.replay():
        execute(second, command, args)
    assert execute(second, "GET", ["a"]) == "2"
    assert execute(second, "GET", ["b"]) == NIL


def test_mset_odd_args_is_wrong_args():
    store = Store()
    assert execute(store, "MSET", ["a", "1", "b"]) == ERR_WRONG_ARGS


def test_mget_joins_lines():
    store = Store()
    execute(store, "SET", ["a", "1"])
    assert execute(store, "MGET", ["a", "missing"]) == "1\n(nil)"


def test_incr_non_integer_returns_error():
    store = Store()
    execute(store, "SET", ["s", "abc"])
    assert execute(store, "INCR", ["s"]) == ERR_NOT_INTEGER


def test_flushdb_with_args_is_wrong_args():
    store = Store()
    assert execute(store, "FLUSHDB", ["extra"]) == ERR_WRONG_ARGS


def test_restart_new_commands(tmp_path):
    log = Log(str(tmp_path / "data.db"))
    first = Store()
    execute(first, "MSET", ["a", "1", "b", "2"], log)
    execute(first, "INCR", ["a"], log)
    execute(first, "SET", ["s", "abc"], log)
    execute(first, "INCR", ["s"], log)  # fails, must not be logged
    execute(first, "FLUSHDB", [], log)
    execute(first, "SET", ["c", "9"], log)

    second = Store()
    for command, args in log.replay():
        execute(second, command, args)
    assert execute(second, "GET", ["a"]) == NIL
    assert execute(second, "GET", ["c"]) == "9"
    assert ("INCR", ["s"]) not in log.replay()


def test_expire_non_integer_returns_error():
    store = Store()
    assert execute(store, "EXPIRE", ["a", "x"]) == ERR_NOT_INTEGER


def test_ttl_without_key_is_wrong_args():
    store = Store()
    assert execute(store, "TTL", []) == ERR_WRONG_ARGS


def test_restart_keeps_expiry_deadline(tmp_path):
    log = Log(str(tmp_path / "data.db"))
    first = Store()
    execute(first, "SET", ["a", "1"], log)
    assert execute(first, "EXPIRE", ["a", "100"], log) == "1"

    second = Store()  # simulates a fresh process
    for command, args in log.replay():
        execute(second, command, args)
    assert 0 < int(execute(second, "TTL", ["a"])) <= 100


def test_wrong_type_returns_error():
    store = Store()
    execute(store, "SET", ["a", "1"])
    assert execute(store, "HSET", ["a", "f", "v"]) == ERR_WRONGTYPE
    execute(store, "HSET", ["h", "f", "v"])
    assert execute(store, "GET", ["h"]) == ERR_WRONGTYPE


def test_restart_hashes_and_lists(tmp_path):
    log = Log(str(tmp_path / "data.db"))
    first = Store()
    execute(first, "HSET", ["h", "f", "v"], log)
    execute(first, "RPUSH", ["l", "a"], log)
    execute(first, "LPUSH", ["l", "b"], log)
    execute(first, "HSET", ["l", "f", "v"], log)  # wrong type, not logged

    second = Store()
    for command, args in log.replay():
        execute(second, command, args)
    assert execute(second, "HGET", ["h", "f"]) == "v"
    assert execute(second, "LRANGE", ["l", "0", "-1"]) == "b\na"


def test_range_wrong_args_and_output():
    store = Store()
    assert execute(store, "RANGE", ["a"]) == ERR_WRONG_ARGS
    execute(store, "MSET", ["b", "1", "a", "1", "z", "1"])
    assert execute(store, "RANGE", ["a", "b"]) == "a\nb"


def test_transaction_commit_and_abort(tmp_path):
    log = Log(str(tmp_path / "data.db"))
    session = Session(Store(), log)
    session.handle("BEGIN", [])
    assert session.handle("SET", ["a", "1"]) == "QUEUED"
    assert log.replay() == []  # nothing on disk yet
    session.handle("COMMIT", [])
    assert session.handle("GET", ["a"]) == "1"
    assert log.replay() == [("SET", ["a", "1"])]

    session.handle("BEGIN", [])
    session.handle("SET", ["b", "2"])
    session.handle("ABORT", [])
    assert session.handle("GET", ["b"]) == "(nil)"
    assert log.replay() == [("SET", ["a", "1"])]


def test_transaction_errors():
    session = Session(Store())
    assert session.handle("COMMIT", []) == "ERR no transaction in progress"
    assert session.handle("ABORT", []) == "ERR no transaction in progress"
    session.handle("BEGIN", [])
    assert session.handle("BEGIN", []) == "ERR transaction already in progress"
