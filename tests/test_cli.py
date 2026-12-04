from kvstore.cli import execute, parse
from kvstore.responses import ERR_UNKNOWN_COMMAND, ERR_WRONG_ARGS, NIL, OK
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
