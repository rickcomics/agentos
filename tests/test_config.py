import os
from system import config


def test_parse_env_file(tmp_path, monkeypatch):
    p = tmp_path / ".env"
    p.write_text('A=1\n# comment\nB="quoted value"\n\nC=x=y\n', encoding="utf-8")
    env = config._parse_env_file(str(p))
    assert env == {"A": "1", "B": "quoted value", "C": "x=y"}


def test_require_raises(monkeypatch):
    config.reset_cache()
    monkeypatch.setattr(config, "_parse_env_file", lambda path: {})
    monkeypatch.delenv("DEFINITELY_MISSING_KEY", raising=False)
    try:
        config.require("DEFINITELY_MISSING_KEY")
        assert False, "ожидался RuntimeError"
    except RuntimeError as e:
        assert "DEFINITELY_MISSING_KEY" in str(e)
    config.reset_cache()
