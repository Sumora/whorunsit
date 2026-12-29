"""Without a model: only what cannot be misread."""
import pytest
from made_up import HOME, cards, page, rows

from whorunsit import passages, rules, titles
from whorunsit.lines import read

ACME = ["Acme", "acme"]
TEAM = (("Ann Lee", "Founder & CEO"), ("Bo Ray", "Head of Sales"), ("Dana Cole", "Intern"))


def clear(kind, html, ours=ACME, role=None):
    want = titles.wanted(role) if role else None
    return [(one.name, one.job) for one in rules.clear(passages.passages(HOME + kind, kind, read(page(html)), ours, want), ours, want)]


@pytest.mark.parametrize("kind, html", [
    ("team", cards(*TEAM)), ("team", rows(*TEAM)), ("about", cards(*TEAM)), ("home", "<h2>Our team</h2>" + cards(*TEAM)), ("home", cards(("Ann Lee", "Founder & CEO, Acme"))), ("team", "<p>Ann Lee, Founder & CEO</p>"), ("about", "<p>Founder & CEO Ann Lee</p>"),
])
def test_a_clear_card(kind, html):
    assert clear(kind, html) == [("Ann Lee", "Founder & CEO")]


def test_a_card_that_names_the_company_counts_under_a_quotation_too():
    assert clear("about", "<p>“We wanted bread that tastes like bread again.”</p>" + cards(("Ann Lee", "Founder, Acme"))) == [("Ann Lee", "Founder")]


@pytest.mark.parametrize("kind, html", [
    ("home", cards(("Dana Cole", "CEO"))), ("about", "<h2>Our customers</h2>" + cards(("Dana Cole", "CEO"))), ("about", "<h2>Partners</h2>" + cards(("Dana Cole", "Managing Director"))), ("team", "<h2>Authors</h2>" + cards(("Dana Cole", "Founder"))),
    ("about", "<p>“Acme saved us three weeks in our first month.”</p>" + cards(("Dana Cole", "CEO"))), ("team", "<h2>Former leadership</h2>" + cards(("Dana Cole", "CEO"))), ("news", cards(("Dana Cole", "CEO"))), ("contact", cards(("Dana Cole", "CEO"))),
    ("team", cards(("Dana Cole", "CEO, Globex"))), ("team", cards(("Cloud Kitchen", "Owner"))), ("about", "<h2>Owners</h2><p>Pay Bills Online</p><p>Book Repairs</p>"), ("team", "<p>Dana Cole and our CEO went to town.</p>"), ("about", "<p>Yesterday Dana Cole met the founder of Acme.</p>"),
])
def test_what_could_be_misread_is_left_alone(kind, html):
    assert clear(kind, html) == []


def test_a_first_name_nobody_knows_counts_where_others_stand_in_the_same_way():
    assert clear("about", cards(("Quarx Zyxtel", "CEO"))) == []
    assert clear("about", cards(("Quarx Zyxtel", "CEO"), ("Bo Ray", "Driver"), ("Dana Cole", "Baker"))) == [("Quarx Zyxtel", "CEO")]
    assert clear("about", "<h2>Leadership</h2>" + cards(("Quarx Zyxtel", "CEO"))) == [("Quarx Zyxtel", "CEO")]


@pytest.mark.parametrize("html, people", [
    ("<p>Geschäftsführer: Ann Lee, Bo Ray</p>", ["Ann Lee", "Bo Ray"]), ("<p>Vertreten durch:</p><p>Ann Lee</p><p>Bo Ray</p><p>Hauptstr. 1</p>", ["Ann Lee", "Bo Ray"]), ("<p>Vertreten durch die Geschäftsführerin Ann Lee</p>", ["Ann Lee"]),
    ("<p>Directeur de la publication : Ann Lee – ann@acme.com</p>", ["Ann Lee"]), ("<p>Geschäftsführung: Dr. Ann Lee (CEO), Bo Ray und Dana Cole</p>", ["Ann Lee", "Bo Ray", "Dana Cole"]), ("<p>Managing Directors: Ann Lee, Bo Ray, and Dana Cole</p>", ["Ann Lee", "Bo Ray", "Dana Cole"]),
    ("<p>Angaben gemäß § 5 DDG</p><p>Malerbetrieb</p><p>Ann Lee</p><p>Hauptstr. 1</p>", ["Ann Lee"]), ("<p>Titular: Ann Lee</p>", ["Ann Lee"]), ("<p>Jednatel: Quarx Zyxtel</p>", ["Quarx Zyxtel"]), ("<p>Geschäftsführerin:</p><p>Ann Lee, Steuerberaterin</p>", ["Ann Lee"]),
    ("<p>Publisher: Acme Foods, a limited company</p>", []), ("<p>Gérante : Ann Lee – ann@acme.com</p>", ["Ann Lee"]), ("<p>Datenschutzbeauftragte: Ann Lee</p>", []), ("<p>Webdesign: Ann Lee</p>", []), ("<p>Aufsichtsratsvorsitzende: Ann Lee</p>", []),
    ("<p>Angaben gemäß § 5 DDG</p><p>Globex GmbH</p><p>Hauptstr. 1</p>", []), ("<p>Geschäftsführer / Juristische Person</p>", []),
])
def test_the_fixed_words_of_a_legal_page(html, people):
    assert [name for name, _ in clear("law", html)] == people


def test_a_footer_and_a_sentence_that_leave_no_doubt():
    footer = "<p>Acme Inc. | Business Registration No. 000-00-00000 | CEO Ann Lee | Mail-order Sales Registration No. 0000-0000 Copyright 2023 Acme Inc. All rights reserved and more</p>"
    assert clear("about", footer) == [("Ann Lee", "CEO")]
    assert clear("about", "<p>In a long talk with the local paper Ann Lee, founder of Acme, said that bread needs time and nothing else, and that she likes it.</p>") == [("Ann Lee", "founder of Acme")]
    assert clear("about", "<p>In a long talk with the local paper Dana Cole, founder of Globex, said that bread needs time and nothing else, and that she likes it.</p>") == []


def test_everybody_under_a_heading():
    assert clear("team", "<h2>Meet our founders</h2><p>Ann Lee</p><p>Bo Ray</p>") == [("Ann Lee", "founders"), ("Bo Ray", "founders")]


def test_the_job_that_is_asked_for():
    assert clear("team", cards(*TEAM), role="head of sales") == [("Bo Ray", "Head of Sales")]
    assert clear("about", cards(*TEAM), role="Vertriebsleiter") == [("Bo Ray", "Head of Sales")]
    assert clear("team", cards(*TEAM), role="head of finance") == []
