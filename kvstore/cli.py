import sys

from kvstore.log import Log
from kvstore.responses import (
    ERR_NOT_INTEGER,
    ERR_UNKNOWN_COMMAND,
    ERR_WRONG_ARGS,
    ERR_WRONGTYPE,
)
from kvstore.store import Store


def parse(line: str) -> tuple[str, list[str]] | None:
    """Split a line into (COMMAND, args). Return None for a blank line."""
    line = line.strip()
    if not line:
        return None
    parts = line.split(None, 1)
    command = parts[0].upper()
    rest = parts[1] if len(parts) > 1 else ""
    if command == "SET":
        # Split only once more so the value can contain spaces.
        args = rest.split(None, 1)
    else:
        args = rest.split()
    return command, args


def execute(store: Store, command: str, args: list[str], log: Log | None = None) -> str:
    """Run one command; a wrong-type access becomes ERR_WRONGTYPE."""
    try:
        return _run(store, command, args, log)
    except TypeError:
        return ERR_WRONGTYPE


def _run(store: Store, command: str, args: list[str], log: Log | None = None) -> str:
    """Run one command against the store and return the response text.

    If a log is given, successful writes are appended to it. Replay passes
    no log, so replaying never re-writes the file.
    """
    if command == "SET":
        if len(args) != 2:
            return ERR_WRONG_ARGS
        result = store.set(args[0], args[1])
        if log is not None:
            log.append("SET", args)
        return result
    if command == "GET":
        if len(args) != 1:
            return ERR_WRONG_ARGS
        return store.get(args[0])
    if command == "DEL":
        if len(args) != 1:
            return ERR_WRONG_ARGS
        deleted = store.delete(args[0])
        if log is not None:
            log.append("DEL", args)
        return str(deleted)
    if command == "EXISTS":
        if len(args) != 1:
            return ERR_WRONG_ARGS
        return str(store.exists(args[0]))
    if command == "MSET":
        if len(args) < 2 or len(args) % 2 != 0:
            return ERR_WRONG_ARGS
        result = store.mset(args)
        if log is not None:
            log.append("MSET", args)
        return result
    if command == "MGET":
        if len(args) < 1:
            return ERR_WRONG_ARGS
        return "\n".join(store.mget(args))
    if command in ("INCR", "DECR"):
        if len(args) != 1:
            return ERR_WRONG_ARGS
        try:
            if command == "INCR":
                number = store.incr(args[0])
            else:
                number = store.decr(args[0])
        except ValueError:
            return ERR_NOT_INTEGER
        if log is not None:
            log.append(command, args)
        return str(number)
    if command == "FLUSHDB":
        if len(args) != 0:
            return ERR_WRONG_ARGS
        result = store.flushdb()
        if log is not None:
            log.append("FLUSHDB", [])
        return result
    if command == "EXPIRE":
        if len(args) != 2:
            return ERR_WRONG_ARGS
        try:
            seconds = int(args[1])
        except ValueError:
            return ERR_NOT_INTEGER
        deadline = store.clock() + seconds
        expired = store.expire_at(args[0], deadline)
        if expired == 1 and log is not None:
            log.append("EXPIREAT", [args[0], str(deadline)])
        return str(expired)
    if command == "EXPIREAT":  # internal: written by EXPIRE, used by log replay
        if len(args) != 2:
            return ERR_WRONG_ARGS
        try:
            deadline = float(args[1])
        except ValueError:
            return ERR_NOT_INTEGER
        return str(store.expire_at(args[0], deadline))
    if command == "TTL":
        if len(args) != 1:
            return ERR_WRONG_ARGS
        return str(store.ttl(args[0]))
    if command == "HSET":
        if len(args) != 3:
            return ERR_WRONG_ARGS
        added = store.hset(args[0], args[1], args[2])
        if log is not None:
            log.append("HSET", args)
        return str(added)
    if command == "HGET":
        if len(args) != 2:
            return ERR_WRONG_ARGS
        return store.hget(args[0], args[1])
    if command == "HGETALL":
        if len(args) != 1:
            return ERR_WRONG_ARGS
        return "\n".join(store.hgetall(args[0]))
    if command in ("LPUSH", "RPUSH"):
        if len(args) != 2:
            return ERR_WRONG_ARGS
        length = store.push(args[0], args[1], left=command == "LPUSH")
        if log is not None:
            log.append(command, args)
        return str(length)
    if command == "LRANGE":
        if len(args) != 3:
            return ERR_WRONG_ARGS
        try:
            start, stop = int(args[1]), int(args[2])
        except ValueError:
            return ERR_NOT_INTEGER
        return "\n".join(store.lrange(args[0], start, stop))
    if command == "RANGE":
        if len(args) != 2:
            return ERR_WRONG_ARGS
        return "\n".join(store.range_keys(args[0], args[1]))
    return ERR_UNKNOWN_COMMAND


def main() -> None:
    """Read commands from stdin until EXIT or end of input."""
    log = Log()
    store = Store()
    # Rebuild the in-memory data from data.db (no log passed: don't re-write).
    for command, args in log.replay():
        execute(store, command, args)
    for line in sys.stdin:
        parsed = parse(line)
        if parsed is None:
            continue  # ignore blank lines
        command, args = parsed
        if command == "EXIT":
            break
        print(execute(store, command, args, log), flush=True)
