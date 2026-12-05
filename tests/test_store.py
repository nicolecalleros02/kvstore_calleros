"""Tests for the Store class in kvstore/store.py"""

import pytest

from kvstore.responses import NIL, OK
from kvstore.store import Store, merge_sort


# A simple fake clock for testing expiration
class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


# Tests for setting and getting keys
def test_set_then_get():
    store = Store()
    assert store.set("a", "1") == OK
    assert store.get("a") == "1"


# Tests for getting missing keys
def test_get_missing_key_returns_nil():
    store = Store()
    assert store.get("missing") == NIL


# Tests for deleting existing keys
def test_set_twice_keeps_last_value():
    store = Store()
    store.set("a", "1")
    store.set("a", "2")
    assert store.get("a") == "2"


# Tests for deleting existing keys
def test_delete_existing_key():
    store = Store()
    store.set("a", "1")
    assert store.delete("a") == 1
    assert store.get("a") == NIL


# Tests for deleting missing keys
def test_delete_missing_key():
    store = Store()
    assert store.delete("nope") == 0


# Tests for existence checking
def test_exists_before_and_after_delete():
    store = Store()
    store.set("a", "1")
    assert store.exists("a") == 1
    store.delete("a")
    assert store.exists("a") == 0


# Tests for values with spaces
def test_exists_missing_key():
    store = Store()
    assert store.exists("nope") == 0


# Tests for values with spaces
def test_value_with_spaces_round_trips():
    store = Store()
    store.set("greeting", "hello world")
    assert store.get("greeting") == "hello world"


# Tests for many keys and operations
def test_many_keys_independent():
    store = Store()
    for i in range(100):
        store.set(f"k{i}", str(i))
    for i in range(100):
        assert store.get(f"k{i}") == str(i)
    store.delete("k50")
    assert store.get("k50") == NIL
    assert store.get("k51") == "51"


# Tests for multi-set (mset) functionality
def test_mset_then_get():
    store = Store()
    assert store.mset(["a", "1", "b", "2"]) == OK
    assert store.get("a") == "1"
    assert store.get("b") == "2"


# Tests for multi-get (mget) functionality
def test_mget_in_order_with_missing():
    store = Store()
    store.set("a", "1")
    assert store.mget(["a", "zzz"]) == ["1", NIL]


# Tests for incrementing missing keys
def test_incr_missing_key_starts_at_zero():
    store = Store()
    assert store.incr("n") == 1
    assert store.incr("n") == 2


# Tests for decrementing missing keys
def test_decr_missing_key():
    store = Store()
    assert store.decr("n") == -1


# Tests for incrementing and decrementing existing keys
def test_incr_non_integer_raises_and_keeps_value():
    store = Store()
    store.set("s", "abc")
    with pytest.raises(ValueError):
        store.incr("s")
    assert store.get("s") == "abc"


# Tests for flushing the database
def test_flushdb_clears_everything():
    store = Store()
    store.mset(["a", "1", "b", "2"])
    assert store.flushdb() == OK
    assert store.exists("a") == 0
    assert store.exists("b") == 0


# Tests for expiration functionality
def test_expire_at_missing_key_returns_zero():
    store = Store(clock=FakeClock())
    assert store.expire_at("nope", 1010.0) == 0


# Tests for TTL functionality
def test_ttl_missing_and_no_expiry():
    store = Store(clock=FakeClock())
    assert store.ttl("nope") == -2
    store.set("a", "1")
    assert store.ttl("a") == -1


# Tests for expiration functionality
def test_ttl_counts_down_and_key_expires():
    clock = FakeClock()
    store = Store(clock=clock)
    store.set("a", "1")
    assert store.expire_at("a", 1010.0) == 1
    assert store.ttl("a") == 10
    clock.now = 1004.0
    assert store.ttl("a") == 6
    clock.now = 1010.0
    assert store.get("a") == NIL
    assert store.exists("a") == 0
    assert store.ttl("a") == -2


# Tests for setting keys (which should clear expiry)
def test_set_clears_expiry():
    store = Store(clock=FakeClock())
    store.set("a", "1")
    store.expire_at("a", 1010.0)
    store.set("a", "2")
    assert store.ttl("a") == -1


# Tests for hash operations
def test_hset_hget_hgetall():
    store = Store()
    assert store.hset("h", "b", "2") == 1
    assert store.hset("h", "a", "1") == 1
    assert store.hset("h", "a", "9") == 0
    assert store.hget("h", "a") == "9"
    assert store.hget("h", "zzz") == NIL
    assert store.hget("nohash", "a") == NIL
    assert store.hgetall("h") == ["a 9", "b 2"]


# Tests for list operations
def test_list_push_order_and_lrange():
    store = Store()
    store.push("l", "1", left=True)
    store.push("l", "2", left=True)
    store.push("l", "3", left=False)
    assert store.lrange("l", 0, -1) == ["2", "1", "3"]
    assert store.lrange("l", -2, -1) == ["1", "3"]
    assert store.lrange("l", 0, 99) == ["2", "1", "3"]
    assert store.lrange("l", 5, 9) == []
    assert store.lrange("missing", 0, -1) == []


# Tests for type checking
def test_wrong_type_raises():
    store = Store()
    store.set("s", "1")
    store.hset("h", "f", "v")
    with pytest.raises(TypeError):
        store.hset("s", "f", "v")
    with pytest.raises(TypeError):
        store.get("h")
    with pytest.raises(TypeError):
        store.push("h", "x", left=True)


# Tests for sorting and range operations
def test_merge_sort():
    assert merge_sort(["b", "c", "a", "ab", ""]) == ["", "a", "ab", "b", "c"]
    assert merge_sort([]) == []


# Tests for range operations
def test_range_inclusive_and_sorted():
    store = Store()
    store.mset(["d", "1", "a", "1", "c", "1", "b", "1"])
    assert store.range_keys("b", "d") == ["b", "c", "d"]
    assert store.range_keys("a", "a") == ["a"]


# Tests for empty range results
def test_range_empty_result():
    store = Store()
    store.set("a", "1")
    assert store.range_keys("x", "z") == []
    assert store.range_keys("z", "x") == []  # start after end


# Tests for range operations that skip expired and non-string keys
def test_range_skips_expired_and_non_strings():
    clock = FakeClock()
    store = Store(clock=clock)
    store.set("a", "1")
    store.set("b", "1")
    store.hset("c", "f", "v")
    store.push("d", "x", left=False)
    store.expire_at("b", 1010.0)
    clock.now = 1010.0
    assert store.range_keys("a", "z") == ["a"]


# Tests for popping elements from lists
def test_pop_left_and_right():
    store = Store()
    store.push("l", "a", left=False)
    store.push("l", "b", left=False)
    store.push("l", "c", left=False)
    assert store.pop("l", left=True) == "a"
    assert store.pop("l", left=False) == "c"
    assert store.pop("l", left=True) == "b"
    assert store.pop("l", left=True) == NIL
    assert store.pop("missing", left=True) == NIL
