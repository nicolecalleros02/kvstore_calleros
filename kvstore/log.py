import json
import os

DEFAULT_PATH = "data.db"


class Log:
    """Appends commands to a file and replays them on startup."""

    def __init__(self, path: str = DEFAULT_PATH) -> None:
        self.path = path

    def append(self, command: str, args: list[str]) -> None:
        """Write one record as a single line, then flush and fsync."""
        line = json.dumps([command, *args])
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())

    def replay(self) -> list[tuple[str, list[str]]]:
        """Return every valid record as (command, args), in file order."""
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
                    continue
                if not isinstance(record, list) or not record:
                    continue
                records.append((str(record[0]), [str(a) for a in record[1:]]))
        return records
