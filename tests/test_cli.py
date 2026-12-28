"""The command: what it takes, what it prints, and with which number it ends."""
import io
import json
import os
import re
import subprocess
import sys

import pytest
from conftest import KEY
from made_up import Website, cards, links

from whorunsit import __version__, cli, registers, web
from whorunsit.cli import main
from whorunsit.web import Page


@pytest.fixture
def world(monkeypatch):
    site = Website(links("team"), team=cards(("Ann Lee", "Founder & CEO"), ("Bo Ray", "Head of Sales")))
    monkeypatch.setattr(web.Reader, "get", lambda self, url: site.get(url))
    monkeypatch.setattr(registers, "fetch", lambda address: None)
    return site


def test_somebody(world, capsys):
    assert main(["acme.com"]) == 0
    out, err = capsys.readouterr()
    first, proof, how = out.splitlines()
    assert (first, err) == ("Ann Lee, Founder & CEO", "") and proof.startswith('  https://acme.com/team: "Ann Lee')
    assert re.fullmatch(r"  likely \(found by rules alone\)\. 0 cents, \d+\.\d seconds\.", how)


def test_nobody_and_what_would_help(world, capsys):
    world.pages = {"https://acme.com/": Website("<p>Bread.</p>").pages["https://acme.com/"]}
    assert main(["acme.com"]) == 1
    out = capsys.readouterr().out
    assert out.startswith("Nobody: no page that we could read says who runs it. 0 cents") and "GEMINI_API_KEY" in out
    assert main(["acme.com", "--no-model"]) == 1
    assert "GEMINI_API_KEY" not in capsys.readouterr().out


def test_could_not_look(world, capsys):
    world.pages = {"https://acme.com/": Page("https://acme.com/", 0, "", "robots")}
    assert main(["acme.com"]) == 3
    assert capsys.readouterr().out.startswith("The website could not be read: ")


def test_json_is_one_object_and_nothing_else(world, capsys):
    assert main(["acme.com", "--json", "-v"]) == 0
    out, err = capsys.readouterr()
    assert json.loads(out)["name"] == "Ann Lee" and out.count("\n") == 1 and "read https://acme.com/team" in err


@pytest.mark.parametrize("typed", [["ann", "lee"], ["ann@acme.com"], ["linkedin.com/in/ann-lee"], ["127.0.0.1"], ["acme.com", "globex.com"]])
def test_no_website_no_look(world, capsys, typed):
    assert main(typed) == 2
    out, err = capsys.readouterr()
    assert (out, err.count("\n")) == ("", 1) and "ann" not in err.lower() and not world.asked


@pytest.mark.parametrize("typed", [[], ["acme.com", "--mcp"], ["acme.com", "--csv", "x"], ["acme.com", "--max-cents", "-1"], ["acme.com", "--max-cents", "nan"], ["acme.com", "--at-once", "0"], ["acme.com", "--js"],
                                   ["--csv", "x", "--json"], ["--csv", "x", "--company", "Acme"], ["--mcp", "--country", "Norway"], ["acme.com", "--out", "x"], ["--mcp", "--at-once", "4"]])
def test_what_does_not_go_together(world, typed):
    with pytest.raises(SystemExit) as end:
        main(typed)
    assert end.value.code == 2 and not world.asked


def test_a_wrong_wish_for_a_model(world, capsys, monkeypatch):
    monkeypatch.setenv("WHORUNSIT_MODEL", KEY)
    assert main(["acme.com"]) == 2
    out, err = capsys.readouterr()
    assert KEY not in out + err and "WHORUNSIT_MODEL" in err


@pytest.mark.parametrize("typed, whose", [(["acme.com", "--cache", "a.csv"], "a.csv"), (["--csv", "a.csv", "--out", "nowhere/out.csv"], "nowhere"), (["--csv", "a.csv", "--out", "folder"], "folder"), (["--csv", "folder"], "folder")])
def test_a_path_that_cannot_be_used(world, tmp_path, monkeypatch, capsys, typed, whose):
    """A traceback, and with --cache the exit code that means "nobody"."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.csv").write_text("website\nacme.com\n", encoding="utf-8")
    (tmp_path / "folder").mkdir()
    assert main(typed) == 2
    out, err = capsys.readouterr()
    assert (out, err.count("\n")) == ("", 1) and err.startswith("whorunsit: ") and whose in err and not world.asked


@pytest.mark.skipif(os.name == "nt", reason="a pipe of Windows says it in another way")
@pytest.mark.parametrize("typed", [["--csv", "in.csv", "--no-model", "--no-register"], ["acme.com", "--no-model", "--no-register"]])
def test_when_nobody_reads_any_more_there_is_silence(tmp_path, typed):
    """`whorunsit --csv in.csv | head -1` ended with a traceback and a complaint about the pipe."""
    (tmp_path / "in.csv").write_text("website\n" + "".join(f"acme{n}.com\n" for n in range(40)), encoding="utf-8")
    program = "import sys, time; from whorunsit import cli, web; web.Reader.get = lambda self, url: time.sleep(0.02) or web.Page(url, 200, '<p>Hello</p>'); sys.exit(cli.main(sys.argv[1:]))"
    with subprocess.Popen([sys.executable, "-W", "error", "-c", program, *typed], cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)}) as running:
        running.stdout.close()
        err = running.stderr.read()
        assert running.wait(30) == 141 and "Traceback" not in err and "Exception" not in err


def test_a_table_in_a_pipe_keeps_its_letters(world, tmp_path, monkeypatch):
    """`> answers.csv` on Windows, where Python writes what the terminal can show: "?ucja ?ak"."""
    world.pages |= Website(links("team"), team=cards(("Łucja Żak", "CEO"))).pages
    (tmp_path / "in.csv").write_text("website\nacme.com\n", encoding="utf-8")
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    assert main(["--csv", str(tmp_path / "in.csv"), "--no-model"]) == 0
    assert "Łucja Żak".encode() in raw.getvalue()


@pytest.mark.parametrize("alphabet", ["utf-8", "cp1252"])
def test_an_assistant_is_understood_whatever_the_terminal_speaks(world, monkeypatch, capsys, alphabet):
    """One byte that is no letter ended the server, and on Windows Müller arrived as MÃ¼ller."""
    call = {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "who_runs_this_company", "arguments": {"website": "acme.com", "company": "Müller"}}}
    raw = b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":"\xff"}}\n' + json.dumps(call, ensure_ascii=False).encode() + b"\n"
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw), encoding=alphabet))
    assert main(["--mcp", "--no-model"]) == 0
    said = {row["id"]: row["result"] for row in map(json.loads, capsys.readouterr().out.splitlines())}
    assert said[1] == {} and said[2]["structuredContent"]["company"] == "Müller"


def test_strangers_cannot_paint_on_the_terminal(capsys):
    cli._say("Ann Lee\x1b[31m\u202e, CEO\nBo Ray, CEO")
    assert capsys.readouterr().out == "Ann Lee [31m , CEO Bo Ray, CEO\n"


def test_the_pages_are_kept_when_asked_to(world, tmp_path):
    for _ in range(2):
        assert main(["acme.com", "--cache", str(tmp_path / "pages")]) == 0
    assert len(world.asked) == len(set(world.asked)) and list((tmp_path / "pages").glob("*.gz"))


def test_the_version(capsys):
    with pytest.raises(SystemExit):
        main(["--version"])
    assert capsys.readouterr().out == f"whorunsit {__version__}\n"
