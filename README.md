# kvstore_calleros

A command-line key-value store implemented in Python 3.11+. It supports strings,
hashes, lists, expirations, transactions, key ranges, and append-only persistence.
The in-memory index uses the project's custom `HashTable` implementation rather
than a built-in mapping type.

## Requirements

- Python 3.11 or newer
- `pytest`
- `ruff`

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Running

Start the interactive command-line store:

```powershell
python main.py
```

Commands are read from standard input and responses are written to standard
output. Enter `EXIT` to stop. Blank lines are ignored, and command names are
case-insensitive.

Example:

```text
SET name Ada
OK
GET name
Ada
EXISTS name
1
EXIT
```

## Commands

| Command | Arguments | Description |
| --- | --- | --- |
| `SET` | `key value` | Set a string value. Values may contain spaces. |
| `GET` | `key` | Get a string value. |
| `DEL` | `key` | Delete a key; returns `1` or `0`. |
| `EXISTS` | `key` | Check whether a key exists; returns `1` or `0`. |
| `MSET` | `key value [key value ...]` | Set multiple string values. |
| `MGET` | `key [key ...]` | Get multiple values, one result per line. |
| `INCR` | `key` | Increment an integer value or missing key. |
| `DECR` | `key` | Decrement an integer value or missing key. |
| `FLUSHDB` | none | Remove every key and expiry. |
| `EXPIRE` | `key seconds` | Set a relative expiration. |
| `EXPIREAT` | `key unix-time` | Set an absolute expiration; mainly used internally. |
| `TTL` | `key` | Return remaining seconds, `-1` for no expiry, or `-2` for missing. |
| `HSET` | `name field value` | Set a hash field. |
| `HGET` | `name field` | Get a hash field. |
| `HGETALL` | `name` | Return sorted `field value` lines. |
| `LPUSH` | `key value` | Push onto the left of a list. |
| `RPUSH` | `key value` | Push onto the right of a list. |
| `LPOP` | `key` | Remove and return the leftmost list item. |
| `RPOP` | `key` | Remove and return the rightmost list item. |
| `LRANGE` | `key start stop` | Return an inclusive list range; negative indexes count from the end. |
| `RANGE` | `start end` | Return sorted string keys in the inclusive lexicographic range. |
| `BEGIN` | none | Start a transaction. |
| `COMMIT` | none | Apply the transaction and persist queued writes. |
| `ABORT` | none | Discard the transaction. |
| `EXIT` | none | Exit; an open transaction is discarded. |

A string key used for a hash or list command returns `WRONGTYPE`. Unknown
commands, malformed arguments, and invalid integer values return `ERR` responses.
Missing values return an empty line because `NIL` is configured as `""` in
`kvstore/responses.py`.

## Persistence

Successful writes are appended as JSON records to `data.db`. On startup, the log
is replayed into memory. Corrupt or half-written trailing records are skipped,
so earlier valid writes remain recoverable. Transactions create a shadow store;
`COMMIT` writes queued commands to the log, while `ABORT` leaves the log untouched.

## Project Structure

```text
.
|-- main.py                 # Application entry point
|-- pyproject.toml          # Ruff and pytest configuration
|-- requirements.txt        # Development dependencies
|-- kvstore/
|   |-- __init__.py
|   |-- cli.py              # Input parsing and command dispatch
|   |-- hashtable.py        # Custom separate-chaining hash table
|   |-- log.py              # Append-only persistence and replay
|   |-- responses.py        # Central response/error strings
|   `-- store.py            # Data types and store operations
`-- tests/
    |-- test_cli.py
    |-- test_hashtable.py
    |-- test_log.py
    `-- test_store.py
```

## Testing

Run the complete test suite:

```powershell
pytest
```

Run linting and formatting checks:

```powershell
ruff check .
ruff format --check .
```

The GitHub Actions workflow runs the project dependencies, Ruff checks, formatter
check, and pytest on Python 3.12 for pushes and pull requests.
