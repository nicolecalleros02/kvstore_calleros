"""Command-line interface: parse input lines, run commands, print results."""

import sys

from kvstore.log import Log
from kvstore.responses import ERR_UNKNOWN_COMMAND, ERR_WRONG_ARGS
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
        result = store.delete(args[0])
        if log is not None:
            log.append("DEL", args)
        return str(result)
    if command == "EXISTS":
        if len(args) != 1:
            return ERR_WRONG_ARGS
        return str(store.exists(args[0]))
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
