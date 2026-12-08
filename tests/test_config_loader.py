import json
from pathlib import Path

import pytest

from clavis.config_loader import ConfigLoadError, load_config


def test_load_config_merges_board_overrides(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    run_dir = tmp_path / "run"
    base_dir = run_dir / "shared"
    base_dir.mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    base = {
        "config": {"board_type": "samidare", "client": {"ports": [1, 2], "timeout": 1}},
        "parameters": {"global": {"trigger_threshold": 300, "gain": 2}},
    }
    (base_dir / "board.json").write_text(json.dumps(base))
    absolute_entry = {"config": {"board_type": "fake", "board_id": "standalone"}}
    path = run_dir / "run.conf"
    path.write_text(json.dumps({"boards": [
        {
            "$extends": "shared/board.json",
            "config": {"board_id": "a", "client": {"ports": [3], "timeout": None}},
            "parameters": {"global": {"trigger_threshold": 700}},
        },
        {"$extends": "shared/board.json", "config": {"board_id": "b"}},
        absolute_entry,
    ]}))

    assert load_config(path.relative_to(tmp_path)) == {"boards": [
        {
            "config": {"board_type": "samidare", "board_id": "a", "client": {"ports": [3], "timeout": None}},
            "parameters": {"global": {"trigger_threshold": 700, "gain": 2}},
        },
        {
            "config": {**base["config"], "board_id": "b"},
            "parameters": base["parameters"],
        },
        absolute_entry,
    ]}


@pytest.mark.parametrize(("reference", "base", "message"), [
    ("missing.json", None, "missing.json"),
    ("base.json", "{", "base.json"),
    ("base.json", "[]", "expected a JSON object"),
    ("base.json", '{"boards": []}', "expected a board entry"),
    ("base.json", '{"$extends": "base.json"}', "chained"),
    (["base.json"], None, "relative local file path"),
    ("/base.json", None, "relative local file path"),
    ("https://example.com/base.json", None, "relative local file path"),
    ("", None, "relative local file path"),
])
def test_load_config_reports_invalid_base(
    tmp_path: Path, reference: object, base: str | None, message: str
) -> None:
    path = tmp_path / "run.conf"
    path.write_text(json.dumps({"boards": [{"$extends": reference}]}))
    if base is not None:
        (tmp_path / "base.json").write_text(base)

    with pytest.raises(ConfigLoadError, match=message) as exc:
        load_config(path)
    assert "run.conf: boards[0]" in str(exc.value)
