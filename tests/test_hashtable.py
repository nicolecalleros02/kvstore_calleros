"""Tests for the HashTable class in kvstore/hashtable.py"""

from kvstore.hashtable import HashTable


def test_put_then_get():
    table = HashTable()
    table.put("a", "1")
    assert table.get("a") == "1"


def test_put_same_key_replaces_value():
    table = HashTable()
    table.put("a", "1")
    table.put("a", "2")
    assert table.get("a") == "2"
    assert len(table) == 1


def test_get_missing_key_returns_none():
    table = HashTable()
    assert table.get("missing") is None


def test_delete_existing_key():
    table = HashTable()
    table.put("a", "1")
    assert table.delete("a") is True
    assert table.get("a") is None
    assert table.contains("a") is False
    assert len(table) == 0


def test_delete_missing_key_returns_false():
    table = HashTable()
    assert table.delete("nope") is False


def test_contains():
    table = HashTable()
    table.put("a", "1")
    assert table.contains("a") is True
    assert table.contains("b") is False


def test_contains_when_value_is_none():
    # contains must tell "stored None" apart from "missing"
    table = HashTable()
    table.put("a", None)
    assert table.contains("a") is True


def test_keys_returns_all_keys():
    table = HashTable()
    for k in ["a", "b", "c"]:
        table.put(k, "x")
    assert sorted(table.keys()) == ["a", "b", "c"]


def test_many_inserts_survive_resizing():
    table = HashTable()
    for i in range(2000):
        table.put(f"key{i}", f"value{i}")
    assert len(table) == 2000
    # Resizing must have grown the bucket count beyond the starting 8
    assert len(table.buckets) > 8
    for i in range(2000):
        assert table.get(f"key{i}") == f"value{i}"


def test_collisions_with_tiny_table():
    # Start with 2 buckets so many keys share a bucket
    table = HashTable(initial_buckets=2)
    keys = [f"k{i}" for i in range(20)]
    for k in keys:
        table.put(k, k.upper())
    for k in keys:
        assert table.get(k) == k.upper()


def test_delete_one_of_colliding_keys():
    table = HashTable(initial_buckets=1)
    table.put("a", "1")
    table.put("b", "2")
    assert table.delete("a") is True
    assert table.get("b") == "2"
    assert table.get("a") is None


def test_clear_empties_table():
    table = HashTable()
    for i in range(50):
        table.put(f"k{i}", i)
    table.clear()
    assert len(table) == 0
    assert table.keys() == []
    assert table.get("k0") is None


def test_hash_is_deterministic():
    table = HashTable()
    assert table._hash("a") == 3826002220
    assert table._hash("a") == table._hash("a")
    assert table._hash("a") != table._hash("b")
