"""Load local system configuration files before sending them to clavisd."""

import json
from pathlib import Path
from typing import Any


class ConfigLoadError(ValueError):
    """A configuration file could not be read or expanded."""


def _read_object(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigLoadError(f"{path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigLoadError(f"{path}: expected a JSON object")
    return data


def _merge(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    merged = base.copy()
    for key, value in overrides.items():
        inherited = base.get(key)
        if isinstance(inherited, dict) and isinstance(value, dict):
            merged[key] = _merge(inherited, value)
        else:
            merged[key] = value
    return merged


def load_config(path: Path) -> dict[str, Any]:
    """Expand one optional local base file per board entry."""
    data = _read_object(path)
    if "$extends" in data:
        raise ConfigLoadError(f"{path}: $extends is only supported on board entries")
    boards = data.get("boards")
    if not isinstance(boards, list):
        raise ConfigLoadError(f"{path}: expected a 'boards' array")

    for index, entry in enumerate(boards):
        location = f"{path}: boards[{index}]"
        if not isinstance(entry, dict):
            raise ConfigLoadError(f"{location}: expected a JSON object")
        if "$extends" not in entry:
            continue

        reference = entry["$extends"]
        if (
            not isinstance(reference, str)
            or not reference.strip()
            or "://" in reference
            or Path(reference).is_absolute()
        ):
            raise ConfigLoadError(f"{location}: $extends must be a relative local file path")

        base_path = path.parent / reference
        try:
            base = _read_object(base_path)
        except ConfigLoadError as exc:
            raise ConfigLoadError(f"{location}: cannot load $extends base: {exc}") from exc
        if "$extends" in base:
            raise ConfigLoadError(f"{location}: {base_path}: chained $extends is not supported")
        if "boards" in base:
            raise ConfigLoadError(f"{location}: {base_path}: expected a board entry, not a system config")

        overrides = {key: value for key, value in entry.items() if key != "$extends"}
        boards[index] = _merge(base, overrides)
    return data
