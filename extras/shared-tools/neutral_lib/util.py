# SPDX-License-Identifier: GPL-2.0-only
"""Source-only hashing and JSON helpers; no model-profile dependencies."""
import hashlib
import json
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_write(path, data):
    path = Path(path)
    with path.open('w', encoding='utf8', newline='\n') as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write('\n')


write_json = json_write
