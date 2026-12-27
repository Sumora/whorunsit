"""The words the package knows, in whatever language, with or without capitals and accents."""
import re

import pytest

from whorunsit import words
from whorunsit.words import find, fold, fold_with_places, listed

KINDS = tuple(words._table())


@pytest.mark.parametrize("text, plain", [
    ("Geschäftsführerin", "geschaftsfuhrerin"), ("CEO – Łódź", "ceo - lodz"), ("Straße", "strasse"), ("DIRECTEUR GÉNÉRAL", "directeur general"), ("d’entreprise", "d'entreprise"), ("Управител", "управител"),
    ("Διευθύνων Σύμβουλος", "διευθυνων συμβουλος"), ("Ægir Ødegård", "aegir odegard"), ("İnhaber", "inhaber"), ("", ""),
])
def test_small_letters_without_accents(text, plain):
    folded, places = fold_with_places(text)
    assert fold(text) == plain == folded
    assert len(places) == len(folded) and places == sorted(places)


def test_every_letter_knows_where_it_came_from():
    folded, places = fold_with_places("Große Bäckerei")
    at = folded.index("backerei")
    assert "Große Bäckerei"[places[at]:places[at + 7] + 1] == "Bäckerei"


@pytest.mark.parametrize("text, kinds", [
    ("Founder & CEO", ["founded", "runs"]), ("Co-Founder", ["founded"]), ("co founder", ["founded"]), ("Vice President", ["heads"]), ("President", ["presides"]), ("Geschaeftsfuehrerin", ["runs"]), ("GESCHÄFTSFÜHRERINNEN", ["runs"]),
    ("Propietaria", ["owns"]), ("chef d’entreprise", ["runs"]), ("ceos", []), ("priceo", []), ("managing. Then a director", ["directs"]), ("managing - director", ["directs"]), ("C.E.O.", ["runs"]),
])
def test_the_longest_phrase_counts_and_only_whole_words(text, kinds):
    assert [hit.kind for hit in find(fold(text), "runs", "managing", "presides", "founded", "owns", "heads", "directs")] == kinds


def test_a_hit_says_where_it_stands_and_what_it_is_about():
    hit, = find("head of ventes in paris", "fields")
    assert (hit.about, "head of ventes in paris"[hit.start:hit.end]) == ("sales", "ventes")


def test_a_phrase_may_be_written_in_two_ways_at_once():
    assert {"inhaber", "inhaberin", "propietario", "propietaria"} <= listed("owns")
    assert "propietari" not in listed("owns")


def test_the_file_is_written_as_it_says():
    """Whoever adds a language should learn from a test what is wrong."""
    text = words.resources.files("whorunsit").joinpath("words.txt").read_text(encoding="utf-8")
    for line in text.splitlines():
        assert line == line.strip() and "\t" not in line
        if line and line[0] not in "#[":
            assert re.match(r"[^,]+?  \S", line), line[:60]
            assert line.count("(") == line.count(")") and ",," not in line, line[:60]
    assert all(phrase for kind in KINDS for phrase in listed(kind)) and all(listed(kind) for kind in KINDS)


@pytest.mark.parametrize("kind", ["runs", "managing", "founded", "owns"])
def test_no_word_for_whoever_runs_a_company_is_hidden_by_another_one(kind):
    others = ("former", "not yet", "deputy", "helps", "chairs", "heads", "manager", "others on a legal page")
    hidden = {phrase for phrase in listed(kind) if [hit.kind for hit in find(phrase, *others, kind)] != [kind]}
    assert hidden == set()
