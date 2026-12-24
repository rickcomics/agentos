from system.utils import read_json, save_json, truncate


def test_read_json_missing_returns_default(tmp_path):
    assert read_json(str(tmp_path / "nope.json"), default={"x": 1}) == {"x": 1}


def test_read_json_broken(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{broken", encoding="utf-8")
    assert read_json(str(p), default=[]) == []


def test_save_json_roundtrip_atomic(tmp_path):
    p = str(tmp_path / "state.json")
    save_json(p, {"last_uid": 42, "текст": "привет"})
    assert read_json(p) == {"last_uid": 42, "текст": "привет"}
    # временных файлов не остаётся
    assert not list(tmp_path.glob("*.tmp"))


def test_truncate_none():
    assert truncate(None, 10) == ""
    assert truncate("abcdef", 3) == "abc"
