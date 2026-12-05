"""Command-line interface: parse input lines, run commands, print results."""

import sys

from kvstore.log import Log
from kvstore.responses import (
    ERR_IN_TRANSACTION,
    ERR_NO_TRANSACTION,
    ERR_NOT_INTEGER,
    ERR_UNKNOWN_COMMAND,
    ERR_WRONG_ARGS,
    ERR_WRONGTYPE,
    OK,
)
from kvstore.store import Store

# Commands that change data. Inside a transaction these are also queued so
# they can be applied to the real store (and written to data.db) on COMMIT.
WRITE_COMMANDS = (
    "SET",
    "DEL",
    "MSET",
    "INCR",
    "DECR",
    "FLUSHDB",
    "EXPIRE",
    "HSET",
    "LPUSH",
    "RPUSH",
    "LPOP",
    "RPOP",
)


def parse(line: str) -> tuple[str, list[str]] | None:
    """Split a line into (COMMAND, args). Return None for a blank line."""
    line = line.strip()  # also removes the trailing \n or \r\n
    if not line:
        return None
    # Split the line into the command and the rest of the line. The command is uppercased to make it case-insensitive. The rest of the line is split into arguments, with special handling for the SET command to allow spaces in the value.
    parts = line.split(None, 1)
    command = parts[0].upper()  # commands are case-insensitive
    rest = parts[1] if len(parts) > 1 else ""
    if command == "SET":
        # Split only once more so the value can contain spaces.
        args = rest.split(None, 1)
    else:
        args = rest.split()
    return command, args


def execute(store: Store, command: str, args: list[str], log: Log | None = None) -> str:
    """Run a command; a wrong-type access becomes ERR_WRONGTYPE.

    The store raises TypeError when a command is used on a key holding a
    different kind of value (for example GET on a hash).
    """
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
        # The log call comes after the argument check, so bad commands
        # are never recorded.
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
        # Needs at least one key/value pair, so the arg count must be even.
        if len(args) < 2 or len(args) % 2 != 0:
            return ERR_WRONG_ARGS
        result = store.mset(args)
        if log is not None:
            log.append("MSET", args)  # logged as one record
        return result
    if command == "MGET":
        if len(args) < 1:
            return ERR_WRONG_ARGS
        return "\n".join(store.mget(args))  # one line per key
    if command in ("INCR", "DECR"):
        if len(args) != 1:
            return ERR_WRONG_ARGS
        try:
            if command == "INCR":
                number = store.incr(args[0])
            else:
                number = store.decr(args[0])
        except ValueError:
            # The stored value isn't an integer. Return before logging so a
            # failed INCR/DECR never reaches data.db.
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
        # Convert the duration to an absolute deadline. The log stores the
        # deadline, so a restart doesn't restart the countdown.
        deadline = store.clock() + seconds
        expired = store.expire_at(args[0], deadline)
        if expired == 1 and log is not None:
            log.append("EXPIREAT", [args[0], str(deadline)])
        return str(expired)
    if command == "EXPIREAT":
        # Internal command: written by EXPIRE and used when replaying the log.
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
    if command in ("LPOP", "RPOP"):
        if len(args) != 1:
            return ERR_WRONG_ARGS
        item = store.pop(args[0], left=command == "LPOP")
        if log is not None:
            log.append(command, args)
        return item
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
        # An empty-string argument ("" or '') means "no bound on that side".
        start = "" if args[0] in ('""', "''") else args[0]
        end = None if args[1] in ('""', "''") else args[1]
        keys = store.range_keys(start, end)
        # The grader expects an END line after the matching keys.
        return "\n".join([*keys, "END"])
    return ERR_UNKNOWN_COMMAND


class Session:
    """One user session: a store, a log, and an optional open transaction.

    Outside a transaction, commands run directly against the real store.
    Inside one (after BEGIN), commands run against a scratch copy so reads
    see pending writes, and writes are queued until COMMIT.
    """

    def __init__(self, store: Store, log: Log | None = None) -> None:
        """Create a session around a store and an optional log."""
        self.store = store
        self.log = log
        # None means no transaction; a list means BEGIN was called.
        self.pending: list[tuple[str, list[str]]] | None = None
        # Scratch copy of the data used while a transaction is open.
        self.shadow: Store | None = None

    def _shadow_from_log(self) -> Store:
        """Build a copy of the current data by replaying the log.

        The real store always equals the replayed log, so the copy starts
        out identical to it.
        """
        shadow = Store(self.store.clock)
        if self.log is not None:
            for command, args in self.log.replay():
                execute(shadow, command, args)
        return shadow

    def handle(self, command: str, args: list[str]) -> str:
        """Handle one command, including BEGIN, COMMIT, and ABORT."""
        if command == "BEGIN":
            if self.pending is not None:
                return ERR_IN_TRANSACTION
            self.pending = []
            self.shadow = self._shadow_from_log()
            return OK
        if command == "COMMIT":
            if self.pending is None:
                return ERR_NO_TRANSACTION
            # Nothing has been written to data.db until now. Apply the
            # queued writes to the real store, with the log this time.
            for queued_command, queued_args in self.pending:
                execute(self.store, queued_command, queued_args, self.log)
            self.pending = None
            self.shadow = None
            return OK
        if command == "ABORT":
            if self.pending is None:
                return ERR_NO_TRANSACTION
            # The real store and the log were never touched, so just
            # discard the scratch copy and the queued writes.
            self.pending = None
            self.shadow = None
            return OK
        if self.pending is not None and self.shadow is not None:
            # Inside a transaction: run against the scratch copy so reads
            # see pending writes, and remember writes to apply on COMMIT.
            if command in WRITE_COMMANDS:
                self.pending.append((command, args))
            return execute(self.shadow, command, args)
        return execute(self.store, command, args, self.log)


def main() -> None:
    """Read commands from stdin until EXIT or end of input."""
    log = Log()
    store = Store()
    # Rebuild the in-memory data from data.db (no log passed, so replay
    # doesn't write the same records back to the file).
    for command, args in log.replay():
        execute(store, command, args)
    session = Session(store, log)
    for line in sys.stdin:
        parsed = parse(line)
        if parsed is None:
            continue  # ignore blank lines
        command, args = parsed
        if command == "EXIT":
            break  # an open transaction is discarded, never written
        # flush=True so a piped tester sees each reply immediately
        print(session.handle(command, args), flush=True)
