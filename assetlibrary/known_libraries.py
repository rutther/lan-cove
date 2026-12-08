"""Machine-local bookmarks for libraries. Each path has its own atomic record."""
import hashlib
import json
import os
from pathlib import Path

from .update_recovery import atomic_json


def remember(home, root, identity, *, opened=True):
    root = Path(root).resolve()
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(root)))).hexdigest()
    folder = Path(home) / "known-libraries"
    folder.mkdir(parents=True, exist_ok=True)
    atomic_json(folder / (key + ".json"), dict(identity, root=str(root), opened=opened))


def entries(home):
    records = []
    for path in (Path(home) / "known-libraries").glob("*.json"):
        try:
            row = json.loads(path.read_text(encoding="utf8"))
            if (isinstance(row, dict) and isinstance(row.get("root"), str)
                    and Path(row["root"]).is_absolute()
                    and all(isinstance(row.get(k), str) and row[k] for k in ("name", "library_id", "instance_id"))):
                records.append(row)
        except (OSError, ValueError):
            continue
    return sorted(records, key=lambda r: (r["name"].casefold(), r["root"].casefold()))
