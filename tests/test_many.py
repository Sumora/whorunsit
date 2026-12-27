"""Many companies in a table, an assistant that asks, and pages that are kept."""
import csv
import io
import json
import os
import threading
import time

import pytest
from made_up import Website, cards, links

from whorunsit import batch, mcp, registers
from whorunsit.cache import Kept
from whorunsit.web import Page

TEAM = cards(("Ann Lee", "Founder & CEO"), ("Bo Ray", "Head of Sales"))


@pytest.fixture
def options(monkeypatch):
    monkeypatch.setattr(registers, "fetch", lambda address: None)
    return {"reader": Website(links("team"), team=TEAM), "model": None}


def table(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_a_table_in_and_a_table_out(tmp_path, options):
    (tmp_path / "in.csv").write_text("Company,Website\nAcme,acme.com\nGlobex,globex.com\nNobody,ann lee\nAcme again,acme.com\n,\n", encoding="utf-8")
    assert batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), 4, options) == 0
    rows = {row["website"]: row for row in table(tmp_path / "out.csv")}
    assert set(rows) == {"acme.com", "globex.com", "ann lee"}
    assert (rows["acme.com"]["name"], rows["acme.com"]["level"], rows["acme.com"]["page"]) == ("Ann Lee", "likely", "https://acme.com/team")
    assert "could not be read" in rows["globex.com"]["why"] and "no public website" in rows["ann lee"]["why"]


def test_it_goes_on_where_it_was_stopped(tmp_path, options, capsys):
    source, target = str(tmp_path / "in.csv"), str(tmp_path / "out.csv")
    (tmp_path / "in.csv").write_text("acme.com\n", encoding="utf-8")
    batch.run(source, target, 1, options)
    asked = len(options["reader"].asked)
    (tmp_path / "in.csv").write_text("acme.com\nglobex.com\n", encoding="utf-8")
    batch.run(source, target, 1, options)
    assert len(table(target)) == 2 and not any("acme.com" in url for url in options["reader"].asked[asked:])
    assert "1 of 2 are answered already" in capsys.readouterr().err


@pytest.mark.parametrize("text, says", [("", "is empty"), ("a,b\n1,2\n", "no column"), (None, "cannot be read")])
def test_a_table_that_is_none(tmp_path, options, text, says):
    if text is not None:
        (tmp_path / "in.csv").write_text(text, encoding="utf-8")
    with pytest.raises(batch.Wrong, match=says):
        batch.run(str(tmp_path / "in.csv"), None, 1, options)


def test_a_file_of_yours_is_not_written_into(tmp_path, options):
    (tmp_path / "in.csv").write_text("acme.com\n", encoding="utf-8")
    (tmp_path / "mine.csv").write_text("my,own\n1,2\n", encoding="utf-8")
    with pytest.raises(batch.Wrong, match="no table of ours"):
        batch.run(str(tmp_path / "in.csv"), str(tmp_path / "mine.csv"), 1, options)
    assert (tmp_path / "mine.csv").read_text(encoding="utf-8") == "my,own\n1,2\n"


@pytest.mark.parametrize("cell, tame", [("=HYPERLINK(1)", "'=HYPERLINK(1)"), ("+1", "'+1"), ("@x", "'@x"), ("Ann\x1b\nLee", "Ann Lee"), ("Ann Lee", "Ann Lee")])
def test_a_spreadsheet_runs_nothing(cell, tame):
    assert batch._tame(cell) == tame


# An assistant.

def talk(options, *messages):
    out = io.StringIO()
    mcp.serve(io.StringIO("".join((one if isinstance(one, str) else json.dumps({"jsonrpc": "2.0", **one})) + "\n" for one in messages)), out, options)
    return {row["id"]: row for row in map(json.loads, out.getvalue().splitlines())}


def test_an_assistant_asks(options):
    said = talk(options, {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"},
                {"id": "x", "method": "tools/call", "params": {"name": "who_runs_this_company", "arguments": {"website": "acme.com"}}}, {"id": 4, "method": "ping"})
    assert said[1]["result"]["protocolVersion"] == "2025-06-18" and "tools" in said[1]["result"]["capabilities"]
    assert [tool["name"] for tool in said[2]["result"]["tools"]] == ["who_runs_this_company"]
    found = said["x"]["result"]
    assert found["structuredContent"]["name"] == "Ann Lee" and json.loads(found["content"][0]["text"]) == found["structuredContent"]
    assert said[4]["result"] == {} and len(said) == 4


def test_an_assistant_that_asks_wrong(options):
    call = {"id": 1, "method": "tools/call", "params": {"name": "who_runs_this_company", "arguments": {"website": "ann lee"}}}
    assert talk(options, call)[1]["result"]["isError"] is True
    assert talk(options, {"id": 1, "method": "tools/call", "params": {"name": "other"}})[1]["error"]["code"] == -32602
    assert talk(options, {"id": 1, "method": "resources/list"})[1]["error"]["code"] == -32601
    assert talk(options, "{")[None]["error"]["code"] == -32700
    assert talk(options, "[1]")[None]["error"]["code"] == -32600


# Pages that are kept.

class Counting:
    def __init__(self, page):
        self.page, self.asked = page, 0

    def get(self, url):
        self.asked += 1
        return self.page


@pytest.mark.parametrize("page, kept", [(Page("https://acme.com/", 200, "Ännä"), True), (Page("https://acme.com/", 404, "", "not found"), True), (Page("https://acme.com/", 0, "", "too slow"), False)])
def test_what_is_kept(tmp_path, page, kept):
    reader = Counting(page)
    both = [Kept(tmp_path, reader).get("https://acme.com/") for _ in range(2)]
    assert both == [page, page] and reader.asked == (1 if kept else 2)


def test_an_old_or_broken_file_is_read_again(tmp_path):
    reader = Counting(Page("https://acme.com/", 200, "x"))
    kept = Kept(tmp_path, reader)
    kept.get("https://acme.com/")
    (file,) = tmp_path.glob("*.gz")
    os.utime(file, (time.time() - 8 * 86_400,) * 2)
    kept.get("https://acme.com/")
    file.write_bytes(b"half")
    threads = [threading.Thread(target=kept.get, args=("https://acme.com/",)) for _ in range(5)]
    [one.start() for one in threads]
    [one.join() for one in threads]
    assert reader.asked >= 3 and kept.get("https://acme.com/").text == "x" and len(list(tmp_path.iterdir())) == 1


def test_a_mistake_of_ours_costs_one_row(tmp_path, options, monkeypatch):
    real = batch.whorunsit
    monkeypatch.setattr(batch, "whorunsit", lambda website, *a, **k: 1 / 0 if website == "globex.com" else real(website, *a, **k))
    (tmp_path / "in.csv").write_text("globex.com\nacme.com\n", encoding="utf-8")
    assert batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), 1, options) == 0
    rows = {row["website"]: row for row in table(tmp_path / "out.csv")}
    assert "failed" in rows["globex.com"]["why"] and rows["acme.com"]["name"] == "Ann Lee"


def test_who_did_not_answer_is_asked_again(tmp_path, options):
    source, target = str(tmp_path / "in.csv"), str(tmp_path / "out.csv")
    (tmp_path / "in.csv").write_text("acme.com\nglobex.com\n", encoding="utf-8")
    batch.run(source, target, 1, {**options, "reader": Counting(Page("https://acme.com/", 0, "", "cannot connect"))})
    assert not any(row["name"] for row in table(target))
    batch.run(source, target, 1, options)
    rows = table(target)
    assert sorted(row["website"] for row in rows) == ["acme.com", "globex.com"] and {row["name"] for row in rows} == {"Ann Lee", ""}
    assert not list(tmp_path.glob("*.half"))


def test_old_pages_are_deleted_and_nobody_elses_files(tmp_path):
    Kept(tmp_path, Counting(Page("https://acme.com/", 200, "x"))).get("https://acme.com/")
    (tmp_path / "mine.gz").write_bytes(b"mine")
    for file in tmp_path.iterdir():
        os.utime(file, (time.time() - 8 * 86_400,) * 2)
    Kept(tmp_path, Counting(Page("https://acme.com/", 200, "x")))
    assert [file.name for file in tmp_path.iterdir()] == ["mine.gz"]
