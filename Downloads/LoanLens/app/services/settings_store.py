import json
from pathlib import Path

_FILE = Path(__file__).parent.parent.parent / "lendable_settings.json"

_DEFAULTS = {"name": "", "nmls_id": "", "company": "", "from_email": ""}


def get_settings() -> dict:
    if _FILE.exists():
        return {**_DEFAULTS, **json.loads(_FILE.read_text())}
    return dict(_DEFAULTS)


def save_settings(data: dict):
    current = get_settings()
    current.update({k: v for k, v in data.items() if k in _DEFAULTS})
    _FILE.write_text(json.dumps(current))
