"""Append-only log for persistence: every write is saved to data.db."""

import json
import os

DEFAULT_PATH = "data.db"


class Log:
    """Appends commands to a file and replays them on startup."""

    def __init__(self, path: str = DEFAULT_PATH) -> None:
        """Remember where the log file lives (configurable for tests)."""
        self.path = path

    def append(self, command: str, args: list[str]) -> None:
        """Write one record as a single line, then flush and fsync."""
        # json.dumps escapes newlines and quotes, so one record is always
        # exactly one line, even if a value contains special characters.
        line = json.dumps([command, *args])
        # Append mode ("a") never overwrites: this is what makes it append-only.
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()  # push Python's buffer to the operating system
            os.fsync(f.fileno())  # force the operating system to write to disk

    def replay(self) -> list[tuple[str, list[str]]]:
        """Return every valid record as (command, args), in file order."""
        # First run: no file yet, so there is nothing to replay.
        if not os.path.exists(self.path):
            return []
        records: list[tuple[str, list[str]]] = []
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    #  If a line is not valid JSON, it is considered corrupt and skipped. This ensures that the replay process continues even if there are malformed records in the log file.
                    continue
                # Only accept records that are a non-empty list. This ensures that the replayed records have the expected structure of a command followed by its arguments.
                if not isinstance(record, list) or not record:
                    continue
                # record[0] is the command name, the rest are its arguments.
                records.append((str(record[0]), [str(a) for a in record[1:]]))
        return records
