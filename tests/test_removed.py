"""People who asked not to be named: recognised however a page writes them, and never listed by name."""
import hashlib
import pathlib
import re

import pytest

from whorunsit import removed
from whorunsit.removed import fingerprint, is_removed, registrable


@pytest.fixture
def ann_asked(monkeypatch):
    monkeypatch.setattr(removed, "_fingerprints", lambda: frozenset({fingerprint("Ann Lee", "acme.com")}))


def test_a_fingerprint_is_made_the_way_the_file_says():
    assert fingerprint("Ann Lee", "acme.com") == hashlib.sha256(b"whorunsit|ann lee|acme.com").hexdigest()[:32]
    assert fingerprint("Bo Ray", "www.globex.co.uk") == hashlib.sha256(b"whorunsit|bo ray|globex.co.uk").hexdigest()[:32]


@pytest.mark.parametrize("name", ["Ann Lee", "Lee, Ann", "Dr. Ann M. Lee", "ANN LÉE", "ann  lee ", "Lee Ann", "Prof. Dr. Ann Lee, MBA", "Lee, Dr. Ann M.", "Ann Lee", "Ann Lee (PhD)", "Dipl.-Ing. Ann Lee", "Ms Ann Lee Jr."])
def test_one_person_has_one_fingerprint(name):
    assert fingerprint(name, "acme.com") == fingerprint("Ann Lee", "acme.com")


@pytest.mark.parametrize("one, other", [
    ("Zoë O’Brien", "Zoe O'Brien"), ("Łucja Strauß", "Lucja Strauss"), ("Søren Bæk", "Soren Baek"), ("Anne-Marie Cole", "Anne Marie Cole"), ("山田 太郎", "山田太郎"), ("김 하나", "김하나"), ("Анна Ли", "ли, АННА"),
])
def test_the_same_name_in_other_letters(one, other):
    assert fingerprint(one, "acme.com") == fingerprint(other, "acme.com")


@pytest.mark.parametrize("one, other", [("Ann Lee", "Bo Lee"), ("Ann Lee", "Ann Leeds"), ("Jack Ma", "Jack Li"), ("A. Lee", "B. Lee"), ("山田 太郎", "山田 花子")])
def test_two_people_have_two(one, other):
    assert fingerprint(one, "acme.com") != fingerprint(other, "acme.com")


@pytest.mark.parametrize("name", ["Ann Lee", "Lee, Ann", "Dr. Ann M. Lee", "ANN LÉE", "Ann Marie Lee", "Ann Lee-Cole", "Ann Lee, MA", "Mag. (FH) Ann Lee, CSM, Founder"])
def test_somebody_who_asked_is_recognised(ann_asked, name):
    assert is_removed(name, "https://www.acme.com/team")


@pytest.mark.parametrize("name, domain", [("Bo Ray", "acme.com"), ("Ann Lee", "globex.com"), ("Ann", "acme.com"), ("Lee", "acme.com"), ("A. Lee", "acme.com"), ("", "acme.com"), ("Ann Lee", ""), ("...", "acme.com")])
def test_somebody_else_is_not(ann_asked, name, domain):
    assert not is_removed(name, domain)


@pytest.mark.parametrize("asked, page", [("Jörg Müller", "Joerg Mueller"), ("Joerg Mueller", "Jörg Müller"), ("Joerg Müller", "Jörg Mueller"), ("Søren Bæk", "Soeren Baek")])
def test_an_umlaut_written_in_two_letters(monkeypatch, asked, page):
    monkeypatch.setattr(removed, "_fingerprints", lambda: frozenset({fingerprint(asked, "acme.de")}))
    assert is_removed(page, "acme.de")


def test_a_very_long_name_costs_no_time(ann_asked):
    assert not is_removed(" ".join(f"word{chr(97 + n % 26)}{chr(97 + n // 26)}" for n in range(500)), "acme.com")
    assert is_removed("Ann Lee " + "of the board of directors and many more words " * 40, "acme.com")


@pytest.mark.parametrize("website, domain", [
    ("acme.com", "acme.com"), ("https://www.Acme.com/team?x=1", "acme.com"), ("shop.eu.acme.com", "acme.com"), ("acme.co.uk", "acme.co.uk"), ("http://www.acme.com.br:80", "acme.com.br"),
    ("jobs.acme.or.at", "acme.or.at"), ("acme.com.", "acme.com"), ("münchen.de", "xn--mnchen-3ya.de"), ("www.co.nl", "co.nl"), ("com.br", "com.br"), ("localhost", "localhost"), ("", ""),
])
def test_the_domain_a_company_has_registered(website, domain):
    assert registrable(website) == domain


def test_the_list_holds_fingerprints_and_says_what_it_is():
    lines = (pathlib.Path(removed.__file__).parent / "removed.txt").read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("# ")
    assert all(line.startswith("#") or re.fullmatch("[0-9a-f]{32}", line) for line in lines)
    assert removed._fingerprints() == {line for line in lines if not line.startswith("#")}


def test_nobody_has_asked_yet():
    assert not is_removed("Ann Lee", "acme.com")


@pytest.mark.parametrize("written, gone", [("Ann Lee", True), ("Ann M. Lee", True), ("A. Lee", True), ("Lee, Ann", True), ("Marie Lee", True), ("Dr. Ann Marie Lee, MBA", True), ("Bo Lee", False), ("Ann Ray", False), ("M. Ray", False)])
def test_all_lines_for_one_who_asks(monkeypatch, written, gone):
    monkeypatch.setattr(removed, "_fingerprints", lambda: frozenset(removed.lines_for("Ann Marie Lee", "www.acme.com")))
    assert is_removed(written, "acme.com") is gone and not is_removed(written, "globex.com")
