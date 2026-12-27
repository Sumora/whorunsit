"""Which lines of a page are looked at, and whose job it is."""
import time

import pytest
from made_up import HOME, cards, page, rows

from whorunsit import passages, titles
from whorunsit.lines import read
from whorunsit.passages import best, is_of_others, person_in


def found(kind, html, ours=("Acme",), role=None):
    return best(passages.passages(HOME + kind, kind, read(page(html)), ours, titles.wanted(role) if role else None))


def owners(html, kind="team"):
    """Whose job is what, as the page shows it."""
    return {person_in(one.who): [line for line in one.lines if line != one.who] for one in found(kind, html) if one.who}


THREE = (("Ann Lee", "Founder & CEO", "Ann began in a garage."), ("Bo Ray", "Head of Sales"), ("Dana Cole", "Intern"))


def test_one_passage_for_each_person_with_the_heading_above():
    first, second = found("team", "<h2>Our team</h2>" + cards(*THREE))
    assert (first.lines, first.head, first.who, first.kind, first.url) == (("Ann Lee", "Founder & CEO"), "Our team", "Ann Lee", "team", HOME + "team")
    assert second.text == "Bo Ray | Head of Sales" and first.score < second.score


def test_on_other_pages_only_whoever_runs_it():
    assert [one.text for one in found("about", cards(*THREE))] == ["Ann Lee | Founder & CEO"]
    assert next(one.text for one in found("about", cards(*THREE), role="head of sales")) == "Bo Ray | Head of Sales"


NEIGHBOURS = (("Ann Lee", "Dipl.-Ing.", "Geschäftsführerin"), ("Bo Ray", "B. Eng."), ("Dana Cole", "Dipl.-Ing.", "Geschäftsführerin"), ("Eva Holm", "Dipl.-Ing."))


@pytest.mark.parametrize("html", [cards(*NEIGHBOURS), rows(*NEIGHBOURS), cards(*NEIGHBOURS, box="li"), "<table>" + "".join("<tr><td>" + "<td>".join(person) for person in NEIGHBOURS) + "</table>"], ids=["boxes", "lines", "list", "table"])
def test_the_neighbour_does_not_get_the_job(html):
    """"Ann Lee | Dipl.-Ing. | Geschäftsführerin | Bo Ray": the job stands nearer to him, and it is hers."""
    assert owners(html) == {"Ann Lee": ["Dipl.-Ing.", "Geschäftsführerin"], "Dana Cole": ["Dipl.-Ing.", "Geschäftsführerin"]}


def test_jobs_may_stand_above_their_names():
    people = (("Geschäftsführer", "Bo Ray"), ("Vertriebsleiterin", "Dana Cole"), ("Geschäftsführerin", "Ann Lee"))
    assert owners(rows(*people)) == owners(cards(*people)) == {"Bo Ray": ["Geschäftsführer"], "Ann Lee": ["Geschäftsführerin"], "Dana Cole": ["Vertriebsleiterin"]}


def test_a_card_whose_name_cannot_be_read_does_not_borrow_the_next_one():
    html = cards(*((name, job, "A long and happy story about their work here.", "View profile") for name, job in (("ann", "Chief Executive Officer"), ("Bo Ray", "Head of Sales"), ("Dana Cole", "Head of Finance"))))
    assert owners(html) == {"Bo Ray": ["Head of Sales"], "Dana Cole": ["Head of Finance"]}


def test_a_known_first_name_counts_more_than_two_words_with_capitals():
    assert list(owners(cards(("Ann Lee", "Chief Executive Officer", "Cooking Lessons")))) == ["Ann Lee"]
    assert list(owners("<div><img alt='Acme Portrait Ann Lee'><p>Ann Lee</p><p>CEO</p></div>")) == ["Ann Lee"]


def test_initials_in_the_place_of_a_picture_are_no_job():
    """VD is the chief executive in Sweden, and here it is Vera Dahl."""
    assert owners(cards(("VD", "Vera Dahl", "Head of Sales"), ("AL", "Ann Lee", "CEO"))) == {"Vera Dahl": ["Head of Sales"], "Ann Lee": ["CEO"]}
    assert owners(cards(("Ann Lee", "VD"))) == {"Ann Lee": ["VD"]}


def test_everybody_under_our_founders():
    one, = found("team", "<h2>Meet our founders</h2><p>Ann Lee</p><p>Bo Ray</p>")
    assert one.everybody and not one.who and one.lines == ("Meet our founders", "Ann Lee", "Bo Ray")
    assert not found("team", "<p>Geschäftsführer</p><p>Ann Lee</p>")[0].everybody           # in German that is the word for one as well


def test_whose_chief_stands_under_the_job():
    assert found("team", cards(("Ann Lee", "President & CEO", "Globex Power Group")))[0].lines == ("Ann Lee", "President & CEO", "Globex Power Group")


def test_a_legal_page_is_shown_around_its_words():
    one, = found("law", "<h1>Impressum</h1><p>Acme GmbH</p><p>Hauptstr. 1</p><p>Vertreten durch:</p><p>Ann Lee</p><p>HRB 1234</p>")
    assert one.lines == ("Hauptstr. 1", "Vertreten durch:", "Ann Lee", "HRB 1234")
    assert found("law", "<p>Vertreten durch: Globex</p>") == []


def test_of_a_long_text_only_the_words_around_the_job():
    one, = found("about", "<p>" + "We bake bread. " * 40 + "The salon was founded by Ann Lee in 2016 and has two chairs. " + "We bake cake. " * 40 + "</p>")
    assert "founded by Ann Lee in 2016" in one.text and len(one.text) < 340 and one.sentence
    assert found("about", "<p>" + "Our owner says hello. " * 40 + "</p>") == []


@pytest.mark.parametrize("html, others", [
    ("<h2>What our customers say</h2>" + cards(("Ann Lee", "CEO")), True), ("<h2>Our investors</h2>" + cards(("Ann Lee", "CEO")), True), ("<p>“Acme saved us three weeks in our first month.”</p>" + cards(("Ann Lee", "CEO")), True),
    ("<blockquote>Acme saved us three weeks in the first month.</blockquote>" + cards(("Ann Lee", "CEO")), True), ("<h2>Our team</h2>" + cards(("Ann Lee", "CEO")), False), (cards(("Ann Lee", "CEO")), False),
    ("<h2>Our customers</h2>" + "<p>x</p>" * 20 + cards(("Ann Lee", "CEO")), False),
])
def test_who_stands_there_as_a_customer(html, others):
    one, = found("about", html)
    assert one.others is others


@pytest.mark.parametrize("head, others", [
    ("What our customers say", True), ("Backed by", True), ("Trusted by 4,000 teams", True), ("Investors", True), ("Advisory Board", True), ("Our Partners", True), ("In memoriam", True), ("Former leadership", True), ("Kundenstimmen", True),
    ("Témoignages", True), ("Founders we have backed", True), ("Case studies", True), ("Our team", False), ("Leadership", False), ("Our people", False), ("", False), ("Unser Team und Partner", False), ("Meet the founders", False),
    ("We bring growers and their customers together again", False), ("Managing Partners", False), ("Our team has seasoned portfolio managers", False),
])
def test_headings_for_people_of_others(head, others):
    assert is_of_others(head) is others


@pytest.mark.parametrize("line, who", [
    ("Ann Lee", "Ann Lee"), ("Ann Lee, PhD", "Ann Lee"), ("Ann Lee, CEO", "Ann Lee"), ("CEO Ann Lee", "Ann Lee"), ("Geschäftsführerin: Ann Lee", "Ann Lee"), ("Ann Lee – Founder of Acme", "Ann Lee"), ("Ann Lee Senior Data Scientist", "Ann Lee"),
    ("Ann Lee (she/her)", "Ann Lee"), ("Ann Lee | Managing Director", "Ann Lee"), ("Dipl.-Ing. Ann Lee", "Ann Lee"), ("Welcome Ann Lee as CEO", "Ann Lee"), ("Founder & CEO, Globex", ""), ("CEO", ""), ("Our owner", ""), ("Ann Lee 2019", ""),
    ("Dipl.-Ing.", ""), ("x" * 200, ""), ("", ""),
])
def test_whom_a_line_names(line, who):
    assert person_in(line) == who


# What goes into the question.

def test_what_stands_in_every_footer_counts_once_and_a_long_page_makes_no_long_question():
    many = [(f"Ann{chr(97 + n % 26)} Lee{chr(97 + n // 26)}", "Vice President of Sales") for n in range(400)]
    chosen = found("team", cards(("Dana Cole", "CEO"), *many))
    assert chosen[0].who == "Dana Cole" and sum(len(one.text) for one in chosen) <= passages.MOST_TEXT and len(chosen) <= passages.MOST_PASSAGES
    twice = [one for kind in ("about", "contact") for one in found(kind, cards(("Ann Lee", "CEO")))]
    assert len(twice) == 2 and len(best(twice)) == 1
    assert best(twice, room=5) == []


@pytest.mark.parametrize("html", ["<div>CEO", "<p>CEO</p>", "CEO Ann Lee ", "<div><p>Ann Lee</p>", "“", "<li>" + "Aa " * 50 + "CEO</li>", "<p>Ann Lee</p><p>CEO</p>", "<h2>Ann Lee</h2>", "Geschäftsführer: "])
def test_a_page_built_to_hurt(html):
    began = time.process_time()
    for kind in ("team", "law"):
        found(kind, html * (300_000 // len(html)))
    assert time.process_time() - began < 12
