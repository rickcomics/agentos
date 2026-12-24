from system.notion import _parse_item, _text, _select


def make_page(**props):
    return {"id": "p1", "properties": props}


def rich(text):
    return {"rich_text": [{"plain_text": text}]}


def title(text):
    return {"title": [{"plain_text": text}]}


def sel(name):
    return {"select": {"name": name}}


def test_parse_full_item():
    page = make_page(**{
        "Email ID": title("123"),
        "Sender": rich("a@b.com"),
        "Subject of the letter": rich("Hi"),
        "Summary": rich("Body"),
        "Processing status": sel("New"),
        "Category": sel("tech"),
        "Route": rich("worker_tech"),
        "Result": rich(""),
        "Reply": rich(""),
        "Integrated": {"checkbox": False},
    })
    item = _parse_item(page)
    assert item["uid"] == "123"
    assert item["status"] == "New"
    assert item["route"] == "worker_tech"


def test_parse_empty_properties_no_crash():
    page = make_page(**{
        "Email ID": title(""),
        "Sender": {"rich_text": []},
        "Processing status": {"select": None},
    })
    item = _parse_item(page)
    assert item["sender"] == ""
    assert item["status"] == ""
    assert item["integrated"] is False


def test_text_handles_missing_prop():
    assert _text(None) == ""
    assert _select(None) == ""
