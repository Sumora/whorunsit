"""The command: what it takes, what it prints, and with which number it ends."""
import json
import re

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


@pytest.mark.parametrize("typed", [[], ["acme.com", "--mcp"], ["acme.com", "--csv", "x"], ["acme.com", "--max-cents", "-1"], ["acme.com", "--max-cents", "nan"], ["acme.com", "--at-once", "0"], ["acme.com", "--js"]])
def test_what_does_not_go_together(world, typed):
    with pytest.raises(SystemExit) as end:
        main(typed)
    assert end.value.code == 2 and not world.asked


def test_a_wrong_wish_for_a_model(world, capsys, monkeypatch):
    monkeypatch.setenv("WHORUNSIT_MODEL", KEY)
    assert main(["acme.com"]) == 2
    out, err = capsys.readouterr()
    assert KEY not in out + err and "WHORUNSIT_MODEL" in err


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
