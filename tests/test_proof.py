"""What we believe of what a model, or a rule, says about a page."""
import pytest
from made_up import HOME, cards, page, rows

from whorunsit import passages, proof
from whorunsit.lines import read
from whorunsit.proof import quote, settle, without_contacts

ACME = ["Acme", "acme"]


def shown(kind, html, ours=ACME):
    return passages.best(passages.passages(HOME + kind, kind, read(page(html)), ours))


def believed(kind, html, name, job, ours=ACME):
    """Name and job as they are believed, whichever passage they are said to stand in."""
    found = [one for passage in shown(kind, html, ours) for one in [proof.prove(passage, name, job, ours)] if one]
    return (found[0].name, found[0].job, found[0].rank) if found else None


def said_against(kind, html, name, job, ours=ACME):
    return [proof.against(passage, name, job, ours) for passage in shown(kind, html, ours)]


# What stands there.

def test_name_and_job_as_the_page_writes_them():
    html = cards(("Dr. Ann Lee, PhD", "Founder & CEO"), ("Bo Ray", "Head of Sales"))
    assert believed("team", html, "Ann Lee", "Founder & CEO") == ("Ann Lee", "Founder & CEO", 1)
    assert believed("team", html, "Dr. Ann Lee", "founder & ceo") == ("Ann Lee", "founder & ceo", 1)
    assert believed("team", html, "Bo Ray", "Head of Sales") == ("Bo Ray", "Head of Sales", 0)


@pytest.mark.parametrize("name, job", [
    ("Ann Smith", "Founder & CEO"), ("Ann Lee", "Chairwoman"), ("Bo Ray", "Founder & CEO"), ("Ann Lee", "Head of Sales"), ("Founder", "CEO"), ("Ann", "Founder & CEO"), ("", ""), ("Ann Lee", ""), ("Ann Lee", "Bo Ray"), ("Dana Cole", "CEO"),
    ("Ann Lee", "Founder & CEO" + " of Acme" * 30), ("Ann Lee", "Lee"),
])
def test_nothing_is_believed_that_does_not_stand_there(name, job):
    assert believed("team", cards(("Ann Lee", "Founder & CEO"), ("Bo Ray", "Head of Sales")), name, job) is None


def test_a_name_with_a_nickname_in_it():
    assert believed("team", cards(("Annabel (Ann) M. Lee", "CEO")), "Annabel M. Lee", "CEO") == ("Annabel M. Lee", "CEO", 1)
    assert believed("team", cards(("Annabel (Ann) M. Lee", "CEO")), "Annabel (Ann) M. Lee", "CEO") == ("Annabel M. Lee", "CEO", 1)


def test_the_job_and_not_the_degree():
    assert believed("team", cards(("Ann Lee", "Dipl.-Ing.", "Geschäftsführerin")), "Ann Lee", "Dipl.-Ing.") == ("Ann Lee", "Geschäftsführerin", 1)
    assert believed("team", cards(("Ann Lee", "CEO", "Co-Founder")), "Ann Lee", "CEO | Co-Founder") == ("Ann Lee", "CEO", 1)


@pytest.mark.parametrize("html", [cards(("Ann Lee", "Dipl.-Ing.", "Geschäftsführerin"), ("Bo Ray", "B. Eng."), ("Dana Cole", "Geschäftsführerin")), rows(("Ann Lee", "Dipl.-Ing.", "Geschäftsführerin"), ("Bo Ray", "B. Eng."), ("Dana Cole", "Geschäftsführerin"))])
def test_the_job_of_the_neighbour_is_not_believed(html):
    assert believed("team", html, "Ann Lee", "Geschäftsführerin") and believed("team", html, "Dana Cole", "Geschäftsführerin")
    assert believed("team", html, "Bo Ray", "Geschäftsführerin") is None


# Sentences.

@pytest.mark.parametrize("text, name, job, rank", [
    ("“We are proud”, said Ann Lee, CEO of Acme, on Monday.", "Ann Lee", "CEO of Acme", 1), ("Our founder and CEO Ann Lee has two children.", "Ann Lee", "founder and CEO", 1), ("Led by CEO Ann Lee, our people bake bread all night long in two shops.", "Ann Lee", "CEO", 1),
    ("The salon was founded by Ann Lee in 2016 and has two chairs.", "Ann Lee", "Founder", 4), ("Das Haus wurde gegründet von Ann Lee und hat heute zwei Etagen mit Blick auf den See.", "Ann Lee", "Gründerin", 4),
    ("Ann Lee CEO Bo Ray CTO", "Ann Lee", "CEO", 1), ("In May Acme CEO Ann Lee opened a second shop in the old town.", "Ann Lee", "CEO", 1),
])
def test_what_a_sentence_says(text, name, job, rank):
    found = believed("about", f"<p>{text}</p>", name, job)
    assert found and (found[0], found[2]) == (name, rank)


@pytest.mark.parametrize("text, name, job", [
    ("Our former CEO Ann Lee now grows olives in the south.", "Ann Lee", "CEO"), ("Globex Foods CEO Dana Cole has been a customer for years.", "Dana Cole", "CEO"), ("“They saved us weeks”, says Dana Cole, CEO of Globex.", "Dana Cole", "CEO"),
    ("“They saved us weeks”, says Dana Cole, Founder, Globex Foods.", "Dana Cole", "Founder"), ("The shop was founded by Ann Lee in 1986 and has two rooms.", "Ann Lee", "Founder"), ("Two sisters, founders Ann Lee and Eva Lee, began in 1975 with one oven.", "Ann Lee", "founders"),
    ("The CEO met Bo Ray and then his old friend Ann Lee in the garden behind the house.", "Ann Lee", "CEO"), ("As assistant to the CEO Ann Lee plans the days of others.", "Ann Lee", "CEO"),
    ("Website by Dana Cole, Founder of Pixel Studio", "Dana Cole", "Founder"),
])
def test_what_a_sentence_does_not_say(text, name, job):
    assert believed("about", f"<p>{text}</p>", name, job) is None


# Legal pages.

@pytest.mark.parametrize("html, said, rank", [
    ("<p>Acme GmbH</p><p>Hauptstr. 1</p><p>Vertreten durch:</p><p>Ann Lee</p>", "Vertreten durch", 2), ("<p>Geschäftsführer: Ann Lee, Bo Ray</p><p>HRB 1234</p>", "Geschäftsführer", 1), ("<p>Angaben gemäß § 5 DDG</p><p>Malerbetrieb</p><p>Ann Lee</p>", "Angaben gemäß", 8),
    ("<p>Titular: Ann Lee</p><p>NIF 1234</p>", "Titular", 2), ("<p>Legale rappresentante: Ann Lee</p>", "Legale rappresentante", 2),
    ("<p>Zastoupená: Ann Lee</p>", "Zastoupená", 2), ("<p>Geschäftsführung/Juristische Person</p><p>Ann Lee</p>", "Geschäftsführung", 1),
])
def test_a_legal_page_names_whoever_stands_for_the_company(html, said, rank):
    """A model likes to say "Inhaber" or "CEO" where the page has other words. The words of the page are taken."""
    assert believed("law", html, "Ann Lee", said) == ("Ann Lee", said, rank)
    assert (believed("law", html, "Ann Lee", "Inhaber") or ("", "", 0))[1][:9] == said[:9]


@pytest.mark.parametrize("html, job", [
    ("<p>Acme GmbH, vertreten durch Ann Lee</p><p>Datenschutzbeauftragter: Dana Cole</p>", "Datenschutzbeauftragter"), ("<p>Betreiber: Acme GmbH</p><p>Umsetzung und Webdesign: Dana Cole</p>", "Webdesign"),
    ("<p>Geschäftsführer: Ann Lee</p><p>Fotos: Dana Cole</p>", "Geschäftsführer"),
])
def test_who_else_a_legal_page_names(html, job):
    assert believed("law", html, "Dana Cole", job) is None


# Whom a page names as well.

@pytest.mark.parametrize("kind, html, name, job", [
    ("home", "<p>“Acme is the best thing that ever happened to our team.”</p><p>Dana Cole, CEO Globex Foods</p>", "Dana Cole", "CEO"), ("home", "<p>“Acme saved us three weeks in our first month.”</p><p>Dana Cole</p><p>Founder, Globex Foods</p>", "Dana Cole", "Founder"),
    ("home", "<h2>What our customers say</h2>" + cards(("Dana Cole", "CEO")), "Dana Cole", "CEO"), ("about", "<h2>Our investors</h2>" + cards(("Dana Cole", "Managing Partner")), "Dana Cole", "Managing Partner"), ("team", cards(("Dana Cole", "CEO, Globex Institute")), "Dana Cole", "CEO"),
    ("team", cards(("Dana Cole", "Founder of a talent company")), "Dana Cole", "Founder"), ("team", cards(("Dana Cole", "Former CEO")), "Dana Cole", "CEO"), ("team", cards(("Dana Cole", "Assistant to the CEO")), "Dana Cole", "CEO"),
    ("team", "<h2>In memoriam</h2>" + cards(("Dana Cole", "Founder")), "Dana Cole", "Founder"), ("team", cards(("Dana Cole", "President & CEO", "Globex Power Group")), "Dana Cole", "President & CEO"),
], ids=str)
def test_the_people_of_others_are_never_taken(kind, html, name, job):
    assert believed(kind, html, name, job) is None


def test_a_name_may_be_the_name_of_the_company_too():
    assert believed("team", cards(("Ann Lee", "Inhaberin")), "Ann Lee", "Inhaberin", ["Bäckerei Ann Lee e.K.", "baeckerei-lee"]) == ("Ann Lee", "Inhaberin", 5)


def test_it_says_what_speaks_against_a_claim():
    html = cards(("Ann Lee", "CEO"))
    assert said_against("team", html, "Ann Lee", "CEO") == [""]
    assert said_against("team", html, "Bo Ray", "CEO") == ["the name does not stand there"] and said_against("team", html, "Ann Lee", "CTO") == ["the job does not stand there"]
    assert said_against("team", cards(("Ann Lee", "Former CEO")), "Ann Lee", "Former CEO") == ["no job"] and said_against("about", "<h2>Our clients</h2>" + html, "Ann Lee", "CEO") == ["stands under people of others"]


# Several chiefs.

GROUP = cards(("Ann Lee", "President & CEO", "Acme Power"), ("Bo Ray", "President & CEO", "Globex Power Group"), ("Dana Cole", "President & CEO", "Acme Power Services"))


def settled(html, *people, ours=ACME):
    chosen = shown("team", html, ours)
    found = [one for name, job in people for passage in chosen for one in [proof.prove(passage, name, job, ours)] if one]
    right, torn = settle(found, chosen, ours)
    return [one.name for one in right], [one.name for one in torn]


def test_of_several_chiefs_the_one_of_this_company():
    """The website of a group shows the chiefs of its daughters, each with the same title."""
    ours = ["Acme Power", "acmepower"]
    for picked in (("Dana Cole", "Ann Lee"), ("Ann Lee",), ("Dana Cole",), ("Bo Ray",)):
        assert settled(GROUP, *((name, "President & CEO") for name in picked), ours=ours) == (["Ann Lee"], [])


def test_where_nothing_says_whose_chief_nobody_can_tell():
    two = cards(("Ann Lee", "President & CEO"), ("Bo Ray", "President & CEO"), ("Dana Cole", "Founder"))
    assert settled(two, ("Ann Lee", "President & CEO"), ("Dana Cole", "Founder")) == (["Dana Cole"], ["Ann Lee", "Bo Ray"])
    assert settled(cards(("Ann Lee", "CEO"), ("Bo Ray", "Former CEO")), ("Ann Lee", "CEO")) == (["Ann Lee"], [])


def test_two_who_say_so_themselves_and_many_managing_directors_are_no_contradiction():
    assert settled(cards(("Ann Lee", "Co-CEO"), ("Bo Ray", "Co-CEO")), ("Ann Lee", "Co-CEO"), ("Bo Ray", "Co-CEO")) == (["Ann Lee", "Bo Ray"], [])
    assert settled(cards(("Ann Lee", "Geschäftsführerin"), ("Bo Ray", "Geschäftsführer")), ("Ann Lee", "Geschäftsführerin"), ("Bo Ray", "Geschäftsführer")) == (["Ann Lee", "Bo Ray"], [])


# The words of the proof.

def passage(*lines):
    return passages.Passage(HOME, "team", lines)


def test_the_words_hold_name_and_job_and_no_more_than_needed():
    assert quote(passage("Ann Lee", "CEO"), "Ann Lee", "CEO") == "Ann Lee / CEO"
    assert quote(passage("Ann Lee", "PhD", "Oslo", "CEO"), "Ann Lee", "CEO") == "Ann Lee / ... / CEO"
    assert quote(passage("Ann Lee, CEO of Acme"), "Ann Lee", "CEO") == "Ann Lee, CEO of Acme"
    long = "We bake bread. " * 30 + "Ann Lee is our CEO since May. " + "We bake cake. " * 30
    words = quote(passage(long), "Ann Lee", "CEO")
    assert "Ann Lee is our CEO" in words and len(words) <= 170 and words.startswith("... ") and words.endswith(" ...")
    assert words[4:-4] in long


@pytest.mark.parametrize("text, left", [
    ("Ann Lee, CEO, ann.lee@acme.com", "Ann Lee, CEO"), ("Ann Lee, CEO, +47 22 33 44 55", "Ann Lee, CEO"), ("CEO Ann Lee – Tel. (030) 123 45-67", "CEO Ann Lee"), ("Ann Lee CEO ann [at] acme [dot] com", "Ann Lee CEO"), ("Ann Lee ann(at)acme.com, CEO", "Ann Lee, CEO"),
    ("Ann Lee, ann at acme dot com, CEO", "Ann Lee, CEO"), ("Ann Lee, CEO 2012 - 2019", "Ann Lee, CEO 2012 - 2019"), ("Ann Lee, born 3 May 1970, CEO", "Ann Lee, CEO"), ("Ann Lee, 14 people, CEO", "Ann Lee, 14 people, CEO"), ("Ann Lee M: 0170/1234567 CEO", "Ann Lee CEO"),
    ("Ann Lee, CEO, 0043 1 234 56 78", "Ann Lee, CEO"),
])
def test_no_address_and_no_number_of_a_person_is_ever_quoted(text, left):
    assert without_contacts(text) == left


@pytest.mark.parametrize("text", ["a@" * 50_000, "1 " * 50_000, "a at " * 20_000, "(at)" * 20_000, "geb." * 20_000, "+" * 50_000, "a" * 100_000 + " at b dot c"])
def test_a_text_built_to_hurt(text):
    assert isinstance(without_contacts(text), str)
