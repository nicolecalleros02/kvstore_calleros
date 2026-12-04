from kvstore.responses import NIL, OK
from kvstore.store import Store


def test_set_then_get():
    store = Store()
    assert store.set("a", "1") == OK
    assert store.get("a") == "1"


def test_get_missing_key_returns_nil():
    store = Store()
    assert store.get("missing") == NIL


def test_set_twice_keeps_last_value():
    store = Store()
    store.set("a", "1")
    store.set("a", "2")
    assert store.get("a") == "2"


def test_delete_existing_key():
    store = Store()
    store.set("a", "1")
    assert store.delete("a") == 1
    assert store.get("a") == NIL


def test_delete_missing_key():
    store = Store()
    assert store.delete("nope") == 0


def test_exists_before_and_after_delete():
    store = Store()
    store.set("a", "1")
    assert store.exists("a") == 1
    store.delete("a")
    assert store.exists("a") == 0


def test_exists_missing_key():
    store = Store()
    assert store.exists("nope") == 0


def test_value_with_spaces_round_trips():
    store = Store()
    store.set("greeting", "hello world")
    assert store.get("greeting") == "hello world"


def test_many_keys_independent():
    store = Store()
    for i in range(100):
        store.set(f"k{i}", str(i))
    for i in range(100):
        assert store.get(f"k{i}") == str(i)
    store.delete("k50")
    assert store.get("k50") == NIL
    assert store.get("k51") == "51"
