"""Many companies in a table, an assistant that asks, and pages that are kept."""
import csv
import io
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

import pytest
from conftest import KEY
from made_up import Says, Website, cards, links

from whorunsit import batch, find, mcp, registers
from whorunsit.cache import Kept
from whorunsit.model import Model
from whorunsit.web import Page

TEAM = cards(("Ann Lee", "Founder & CEO"), ("Bo Ray", "Head of Sales"))
ANN = ("Ann Lee", "Ann Lee", "Founder & CEO", "TOP")
HOMEPAGE = "https://acme.com/"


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
    assert [(row["website"], row["company"]) for row in table(tmp_path / "out.csv")] == [("acme.com", "Acme"), ("globex.com", "Globex"), ("ann lee", "Nobody"), ("acme.com", "Acme again")]
    rows = {row["website"]: row for row in table(tmp_path / "out.csv")}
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


# What goes in.

@pytest.mark.parametrize("sign", [",", ";", "\t"])
@pytest.mark.parametrize("alphabet", ["utf-8", "utf-8-sig", "cp1252", "utf-16"])
def test_a_table_as_excel_saves_it(tmp_path, capsys, sign, alphabet):
    """In half of Europe with semicolons and in cp1252, as "Unicode text" with tabs and in UTF-16. It had "no column with the name website", or was "UnicodeDecodeError"."""
    text = "\r\n".join(sign.join(row) for row in (("Website", "Company", "Country"), ("acme.com", "Müller GmbH", "Norway"), ("globex.com", f'"Globex{sign} Inc."', "")))
    (tmp_path / "in.csv").write_bytes(text.encode(alphabet))
    assert batch._rows(str(tmp_path / "in.csv")) == [("acme.com", "Müller GmbH", "Norway"), ("globex.com", f"Globex{sign} Inc.".replace("\t", ""), "")]
    assert ("UTF-8" in capsys.readouterr().err) == (alphabet == "cp1252")


def test_a_table_in_no_known_letters(tmp_path):
    (tmp_path / "in.csv").write_bytes(b"website,company\nacme.com,M\x81\x8d\n")
    with pytest.raises(batch.Wrong, match="Save it as \"CSV UTF-8\""):
        batch._rows(str(tmp_path / "in.csv"))


def test_two_companies_of_one_website(tmp_path, options):
    """The second one of a group disappeared, and nobody was told."""
    (tmp_path / "in.csv").write_text("website,company,country\nacme.com,Acme Norway AS,Norway\nacme.com,Acme Sweden AB,Sweden\nacme.com,Acme Sweden AB,Norway\n", encoding="utf-8")
    batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), 4, options)
    assert [row["company"] for row in table(tmp_path / "out.csv")] == ["Acme Norway AS", "Acme Sweden AB", "Acme Sweden AB"]


def test_one_company_typed_in_five_ways_is_asked_once(tmp_path, options):
    typed = ["acme.com", "WWW.ACME.COM", "https://acme.com/", "acme.com", "acme.com\u200b"]
    (tmp_path / "in.csv").write_text("website,company\n" + "".join(f"{one},Acme\n" for one in typed) + "acme.com,Acme Ltd\n,Globex\n", encoding="utf-8")
    model = Says(ANN)
    batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), 4, {**options, "model": model})
    rows = table(tmp_path / "out.csv")
    assert [row["name"] for row in rows] == ["Ann Lee"] * 6 + [""] and len(model.asked) == 6            # three questions for each of two companies
    assert [row["website"] for row in rows[:4]] == typed[:4] and float(rows[1]["seconds"]) == 0 and "no public website" in rows[-1]["why"]


# What comes out.

def test_the_answers_stand_in_the_order_of_the_table(tmp_path, options, monkeypatch):
    """Whoever puts the column of names beside the old table must not give companies the chiefs of others."""
    def slowly(website, *_, **__):
        time.sleep(0.1 if website == "acme0.com" else 0)
        return find.Answer(website, name=f"Ann {website}")
    monkeypatch.setattr(batch, "whorunsit", slowly)
    typed = [f"acme{n}.com" for n in range(12)]
    (tmp_path / "in.csv").write_text("website\n" + "\n".join(typed), encoding="utf-8")
    batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), 4, options)
    assert [row["website"] for row in table(tmp_path / "out.csv")] == typed


def test_a_file_of_the_first_version_is_gone_on_with(tmp_path, options, capsys):
    """It had one row for each website, in the order in which they were ready, and nothing but the website to know them by."""
    row = "{},{},Dana Cole,CEO,likely,found by rules alone,,,,,0.0000,1.0\n"
    (tmp_path / "out.csv").write_text(",".join(batch.COLUMNS) + "\n" + row.format("old.com", "Old") + row.format("globex.com", "Globex") + row.format("acme.com", "Acme Norway AS"), encoding="utf-8")
    (tmp_path / "in.csv").write_text("website,company\nacme.com,Acme Norway AS\nacme.com,Acme Sweden AB\nglobex.com,\nwww.globex.com,\n", encoding="utf-8")
    batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), 4, options)
    assert [(row["website"], row["company"], row["name"]) for row in table(tmp_path / "out.csv")] == [
        ("acme.com", "Acme Norway AS", "Dana Cole"), ("acme.com", "Acme Sweden AB", "Ann Lee"), ("globex.com", "Globex", "Dana Cole"), ("www.globex.com", "Globex", "Dana Cole"), ("old.com", "Old", "Dana Cole")]
    assert "2 of 4 are answered already" in capsys.readouterr().err and not any("globex" in url for url in options["reader"].asked)


@pytest.mark.parametrize("end", ["globex.com,Globex,Dana C", 'globex.com,Globex,Dana Cole,CEO,likely,,"Dana Cole, C', "globex.com,Globex,Dana Cole,CEO,likely,,,,,,0.0000,", "\0\0\0\0", "gl\0\0\0"])
def test_after_a_power_cut(tmp_path, options, end):
    """The next answer was written onto the half line."""
    source, target = tmp_path / "in.csv", tmp_path / "out.csv"
    source.write_text("acme.com\n", encoding="utf-8")
    batch.run(str(source), str(target), 1, options)
    with open(target, "a", encoding="utf-8", newline="") as file:
        file.write(end)
    source.write_text("acme.com\nglobex.com\n", encoding="utf-8")
    batch.run(str(source), str(target), 1, options)
    assert [(row["website"], row["name"]) for row in table(target)] == [("acme.com", "Ann Lee"), ("globex.com", "")]
    assert all(len(line) == len(batch.COLUMNS) for line in csv.reader(target.read_text(encoding="utf-8").splitlines()))


@pytest.mark.parametrize("there", ["website,comp", ",".join(batch.COLUMNS), ",".join(batch.COLUMNS) + "\nacme.com,Acme,Bo Ray,CEO,likely,,,,,,0.0000,1.0"])
def test_a_file_without_a_last_line_break(tmp_path, options, there):
    (tmp_path / "in.csv").write_text("acme.com\n", encoding="utf-8")
    (tmp_path / "out.csv").write_text(there, encoding="utf-8")
    batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), 1, options)
    assert [row["name"] for row in table(tmp_path / "out.csv")] == ["Bo Ray" if "Bo Ray" in there else "Ann Lee"]


@pytest.mark.skipif(not os.path.exists("/dev/full"), reason="only Linux has a disk that is always full")
def test_a_full_disk_is_said_in_plain_words(tmp_path, options, capsys):
    (tmp_path / "in.csv").write_text("acme.com\n", encoding="utf-8")
    assert batch.run(str(tmp_path / "in.csv"), "/dev/full", 1, options) == 3
    assert "/dev/full cannot be written: No space left on device. 0 of 1 rows are done; start it again to go on" in capsys.readouterr().err


# When the model stops working.

HOME = {"WHORUNSIT_URL": "http://localhost:11434/v1", "WHORUNSIT_MODEL": "small", "WHORUNSIT_KEY": KEY}


def chat(text):
    return {"choices": [{"message": {"content": text}, "finish_reason": "stop"}]}


def honest(wire, bad=lambda n: None):
    """A model that names Ann Lee and doubts nothing. `bad` may give another answer to question n: (status, headers)."""
    def answer():
        n, text = len(wire.asked), wire.asked[-1][2]["messages"][1]["content"]
        status, headers = bad(n) or (200, {})
        said = "YES;THIS;TOP;YES;NO;95" if "CLAIM:" in text and "TODAY" in text and "THE WEBSITE CALLS" in text else "NOTHING;" if "CLAIM:" in text else "1;Ann Lee;Founder & CEO;TOP"
        return status, headers, json.dumps(chat(said) if status == 200 else {"error": {}}).encode()
    wire.answers = [answer]
    return Model.from_env(HOME)


@pytest.fixture
def five(tmp_path, options, monkeypatch):
    """Five companies, and what a run with a model gives."""
    monkeypatch.setattr(batch, "PAUSE", 0.05)
    (tmp_path / "in.csv").write_text("website\n" + "".join(f"acme{n}.com\n" for n in range(5)), encoding="utf-8")
    sites = {f"https://acme{n}.com/": Website(links("team"), at=f"https://acme{n}.com/", team=TEAM) for n in range(5)}
    reader = type("Any", (), {"get": lambda self, url: next(site for home, site in sites.items() if url.startswith(home)).get(url)})()

    def run(model, at_once=1):
        code = batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), at_once, {**options, "reader": reader, "model": model})
        return code, table(tmp_path / "out.csv")
    return run


@pytest.mark.parametrize("status, says", [(401, "key was not accepted"), (402, "no money left"), (403, "does not let this key in"), (404, "no such model")])
def test_without_money_or_key_the_table_stops_and_goes_on_later(five, wire, capsys, status, says):
    """The rules answered for the rest, and these rows counted as done for ever."""
    code, rows = five(honest(wire, lambda n: (status, {}) if n > 7 else None))
    assert code == 3 and [row["level"] for row in rows] == ["sure", "sure"]             # three questions for each; the third company had one, and is not written
    err = capsys.readouterr().err
    assert says in err and "2 of 5 rows are done; start it again to go on" in err and len(wire.asked) == 8
    wire.asked.clear()
    code, rows = five(honest(wire))
    assert code == 0 and [row["level"] for row in rows] == ["sure"] * 5 and len(wire.asked) == 9


def test_a_wrong_key_costs_one_question_and_no_row(five, wire):
    code, rows = five(honest(wire, lambda n: (401, {})), at_once=4)
    assert (code, rows) == (3, []) and len(wire.asked) <= 4


@pytest.mark.parametrize("at_once", [1, 4])
def test_when_the_model_wants_a_pause_all_rows_wait(five, wire, capsys, at_once):
    """A free key takes fifteen questions a minute. The fourth row of a table met that limit, and the rules answered for all the others."""
    until = [0.0]

    def bad(n):
        if n in (5, 10):
            until[0] = time.monotonic() + 0.04
        return (429, {}) if time.monotonic() < until[0] else None
    code, rows = five(honest(wire, bad), at_once)
    assert code == 0 and [row["level"] for row in rows] == ["sure"] * 5
    err = capsys.readouterr().err
    assert "takes no more questions from this account for now (429). All rows wait for 0.05 seconds" in err and err.count("All rows wait") <= 4


@pytest.mark.parametrize("headers, waits", [({}, 3), ({"Retry-After": "86400"}, 0)])
def test_a_model_that_takes_no_more_questions_for_long(five, wire, capsys, headers, waits):
    code, rows = five(honest(wire, lambda n: (429, headers) if n > 3 else None))
    err = capsys.readouterr().err
    assert (code, [row["level"] for row in rows], err.count("All rows wait")) == (3, ["sure"], waits)
    assert "1 of 5 rows are done; start it again to go on" in err


def test_a_row_for_which_the_model_had_no_answer_says_so_and_is_asked_again(five, wire, capsys):
    code, rows = five(honest(wire, lambda n: (400, {}) if n == 4 else None))
    assert code == 0 and [row["level"] for row in rows] == ["sure", "likely", "sure", "sure", "sure"]
    assert rows[1]["but"] == "found by rules alone; the model gave no answer: localhost did not take the question (400)"
    assert "are asked again at the next start" in capsys.readouterr().err
    wire.asked.clear()
    code, rows = five(honest(wire))
    assert code == 0 and [row["level"] for row in rows] == ["sure"] * 5 and len(wire.asked) == 3


def test_a_limit_of_cents_is_said_and_stays(five, wire, tmp_path, options):
    model = Model.from_env({**HOME, "WHORUNSIT_PRICE": "0.30/2.50"})
    options["max_cents"] = 0
    for _ in range(2):
        code, rows = five(model)
        assert code == 0 and {row["but"] for row in rows} == {"found by rules alone; the next question to localhost could go over the limit of 0 cents"} and not wire.asked


def test_who_is_in_the_register_is_sure_without_a_model(five, wire, monkeypatch):
    monkeypatch.setattr(registers, "officers", lambda *a, **k: [registers.Officer("Eva Holm", "Daglig leder", True, "Register", "https://register.example/1", "")])
    assert {(row["level"], row["but"]) for row in five(honest(wire, lambda n: (400, {})))[1]} == {("sure", "")}


# A queue at a register.

def test_norway_holds_up_nobody_else_and_says_how_long_it_takes(tmp_path, monkeypatch, capsys):
    """Its register lets one question through in ten seconds. Two hundred companies took more than an hour without a word, and the others stood behind them."""
    standing, most, order = [], [], []

    def ask(website, *_, **__):
        if website.endswith(".no"):
            standing.append(website)
            most.append(len(standing))
            time.sleep(0.05)
            standing.remove(website)
        order.append(website)
        return find.Answer(website)
    monkeypatch.setattr(batch, "whorunsit", ask)
    (tmp_path / "in.csv").write_text("website,country\n" + "".join(f"acme{n}.no,\n" for n in range(11)) + "globex.com,Norway\n" + "".join(f"acme{n}.com,\n" for n in range(20)), encoding="utf-8")
    monkeypatch.setattr(registers, "slow", lambda website, country: "Norway's" if country or ".no" in website else "")
    assert batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), 8, {"model": None}) == 0
    assert max(most) == 2 and order.index("acme19.com") < order.index("acme5.no") and len(table(tmp_path / "out.csv")) == 32
    assert "Norway's register wants 10 seconds between two questions: 12 of these rows can take up to 4 minutes" in capsys.readouterr().err
    batch.run(str(tmp_path / "in.csv"), None, 8, {"model": None, "register": False})
    assert "Norway" not in capsys.readouterr().err


# Stopping.

SLOW = """
import signal, sys, time
signal.signal(signal.SIGINT, signal.default_int_handler)
from whorunsit import cli, web
from whorunsit.web import Page
def get(self, url):
    time.sleep(0 if "acme0." in url or "acme1." in url else 1)
    return Page(url, 200, "<title>Acme</title><p>" + url + "</p>" + "".join(f"<a href='/{name}'>{name}</a>" for name in ("team", "about", "contact", "governance", "management", "history")))
web.Reader.get = get
print("ready", flush=True)
sys.exit(cli.main(sys.argv[1:]))
"""


@pytest.mark.skipif(os.name == "nt", reason="Windows sends Ctrl-C to a whole console")
def test_ctrl_c_stops_a_table(tmp_path):
    """Eight websites were read to their end first, a minute and a half long, and their answers thrown away."""
    (tmp_path / "in.csv").write_text("website\n" + "".join(f"acme{n}.com\n" for n in range(50)), encoding="utf-8")
    with subprocess.Popen([sys.executable, "-W", "error", "-c", SLOW, "--csv", "in.csv", "--out", "out.csv", "--no-model", "--no-register"], cwd=tmp_path,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)}) as running:
        running.stdout.readline()
        time.sleep(1.5)
        began = time.monotonic()
        running.send_signal(signal.SIGINT)
        err = running.stderr.read()
        assert running.wait(30) == 130 and time.monotonic() - began < 2
    assert "Stopped: 2 of 50 rows are done; start it again to go on" in err and "Traceback" not in err
    assert sorted(row["website"] for row in table(tmp_path / "out.csv")) == ["acme0.com", "acme1.com"]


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


def calls(*numbers):
    return [{"id": n, "method": "tools/call", "params": {"name": "who_runs_this_company", "arguments": {"website": f"acme{n}.com"}}} for n in numbers]


def test_when_the_assistant_goes_the_calls_end_and_nobody_pays(monkeypatch):
    """Twenty calls that waited were worked off for eighty seconds, and paid for, and nobody read the answers."""
    monkeypatch.setattr(mcp, "GRACE", 0.5)
    model, begun = Says(ANN), []

    class Reader(Website):
        def get(self, url):
            begun.append(url)
            time.sleep(0.05)
            return super().get(HOMEPAGE)
    began = time.monotonic()
    said = talk({"reader": Reader(TEAM), "model": model}, *calls(*range(20)))
    assert time.monotonic() - began < 2 and not said and not model.asked and len({url for url in begun if re.search(r"acme\d", url)}) <= 4


def test_a_call_that_is_nearly_done_when_the_assistant_goes(monkeypatch):
    monkeypatch.setattr(mcp, "whorunsit", lambda website, *_, **__: time.sleep(0.2) or find.Answer(website))
    assert sorted(talk({}, *calls(*range(12)))) == [0, 1, 2, 3]


def slow_lines(*steps):
    """What an assistant sends, with pauses in between."""
    for step in steps:
        if isinstance(step, float):
            time.sleep(step)
        else:
            yield json.dumps({"jsonrpc": "2.0", **step}) + "\n"


def test_a_call_that_is_taken_back(monkeypatch):
    """The protocol: it should stop, and no answer be sent."""
    model, out, pages = Says(ANN), io.StringIO(), []

    class Reader(Website):
        def get(self, url):
            pages.append(url)
            time.sleep(0.2)
            return super().get(url.replace("acme1.com", "acme.com").replace("acme2.com", "acme.com"))
    mcp.serve(slow_lines(*calls(1), 0.1, {"method": "notifications/cancelled", "params": {"requestId": 1, "reason": "x"}}, *calls(2), 1.0), out, {"reader": Reader(links("team"), team=TEAM), "model": model})
    assert [json.loads(line)["id"] for line in out.getvalue().splitlines()] == [2] and len(model.asked) == 3 and len([url for url in pages if "acme1" in url]) == 1


def test_an_assistant_that_asks_whether_we_live_need_not_wait(monkeypatch):
    """Four slow calls, and a ping was answered after sixteen seconds."""
    monkeypatch.setattr(mcp, "whorunsit", lambda website, *_, **__: time.sleep(0.4) or find.Answer(website))
    out = io.StringIO()
    mcp.serve(slow_lines(*calls(1, 2, 3, 4, 5), {"id": 99, "method": "ping"}, {"id": 98, "method": "tools/list"}, 0.6), out, {})
    assert [json.loads(line)["id"] for line in out.getvalue().splitlines()][:2] == [99, 98]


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
    (tmp_path / f"{'0a' * 20}.4711-140023").write_bytes(b"half a page, when the power went")
    for file in tmp_path.iterdir():
        os.utime(file, (time.time() - 8 * 86_400,) * 2)
    Kept(tmp_path, Counting(Page("https://acme.com/", 200, "x")))
    assert [file.name for file in tmp_path.iterdir()] == ["mine.gz"]
