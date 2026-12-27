"""A whole website, a small model that says what the test wants, and how sure that makes us."""
from datetime import date, timedelta

import pytest
from made_up import HOME, Says, Website, cards, links, page

from whorunsit import ask, core, pages
from whorunsit.core import LIKELY, SURE, Person, Proof
from whorunsit.reading import Reading
from whorunsit.registers import Officer
from whorunsit.web import Page

TEAM = cards(("Ann Lee", "Founder & CEO", "Ann began in a garage."), ("Bo Ray", "Head of Sales"), ("Dana Cole", "Intern"))
ANN = ("Ann Lee", "Ann Lee", "Founder & CEO", "TOP")


def read(website, address="acme.com"):
    site = website.site(address)
    return Reading(site.front, site.get)


def look(website, model=None, company="Acme", address="acme.com"):
    reading = read(website, address)
    return core.from_site(address, company, reading, model) if model else core.from_rules(address, company, reading)


def who(*args, **options):
    return [(one.name, one.job, one.level) for one in look(*args, **options) or ()]


# With a model.

def test_a_team_page_names_its_chief():
    assert look(Website(links("team"), team=TEAM), Says(ANN)) == [Person("Ann Lee", "Founder & CEO", SURE, (Proof(HOME + "team", "Ann Lee | Founder & CEO | Ann began in a garage. | Bo Ray | Head of Sales"),))]


def test_the_three_questions():
    model = Says(ANN)
    look(Website(links("team"), team="<h2>Our team</h2>" + TEAM), model, company="Acme GmbH")
    (first, pages_), (second, claim), (third, letter) = model.asked
    assert (first, second, third) == (ask.WHO, ask.DOUBT, ask.LAST)                          # no word of a page stands in what we want
    assert "COMPANY: Acme GmbH" in pages_ and "1 (team page, under: Our team) Ann Lee | Founder & CEO" in pages_
    assert all("CLAIM: Ann Lee | Founder & CEO | from excerpt 1" in one for one in (claim, letter))
    assert "THE FIRST LINES OF THE WEBSITE: Acme" in letter and "1 (acme.com/team, under: Our team) Ann Lee" in letter


@pytest.mark.parametrize("last, but", [("GROUP;the whole group", ask.MISTAKES["GROUP"]), ("PAST; 1979 to 1990", ask.MISTAKES["PAST"]), ("NOTHING; Ann Lee | Founder & CEO", ""), ("**NOTHING**", "")])
def test_a_reason_found_at_the_last_look_makes_it_likely(last, but):
    (one,) = look(Website(links("team"), team=TEAM), Says(ANN, last=last))
    assert (one.level, one.but) == (LIKELY if but else SURE, but)


@pytest.mark.parametrize("last", [None, "", "I do not know."])
def test_no_answer_to_the_last_question_is_no_answer(last):
    assert look(Website(links("team"), team=TEAM), Says(ANN, last=last)) is None


def test_an_invented_person_of_a_template_is_nobody():
    assert who(Website(links("team"), team=TEAM), Says(ANN, last="TEMPLATE; Lorem ipsum")) == []


def test_the_last_question_is_only_about_a_sure_one():
    model = Says(ANN, doubts="YES;GROUP;TOP;YES;NO;95", last=None)
    assert who(Website(links("team"), team=TEAM), model)[0][2] == LIKELY and len(model.asked) == 2


def test_an_address_that_a_gambling_page_has_bought():
    casino = links("team") + "<p>Poker</p><p>Slots</p><p>Casino</p><p>Lotto</p><p>Jackpot</p>"
    assert who(Website(casino, title="Win888", team=TEAM), Says(ANN), company="Bright Dental Care") == []
    assert who(Website(casino, title="Win888", team=TEAM), company="Bright Dental Care") == []
    assert who(Website(casino, title="Acme Casino", team=TEAM), Says(ANN)) == [("Ann Lee", "Founder & CEO", SURE)]


def test_an_address_that_leads_to_another_company():

    assert core._is_a_member("Red Zorbo", ["acme"], ["acme shared cars"], moved=True) and not core._is_a_member("Red Zorbo", ["acme"], ["acme shared cars"])


def test_no_question_where_nobody_is_named():
    model = Says(ANN)
    assert who(Website("<p>We sell bread.</p>"), model) == [] and not model.asked


@pytest.mark.parametrize("pick", [("Ann Lee", "Eva Holm", "Founder & CEO", "TOP"), ("Ann Lee", "Acme Bread", "Founder & CEO", "TOP"), (0, "Ann Lee", "CEO", "TOP"), (99, "Ann Lee", "CEO", "TOP"), ("Ann Lee", "", "CEO", "TOP")])
def test_what_a_model_makes_up_is_not_believed(pick):
    assert who(Website(links("team"), team=TEAM), Says(pick)) == []


def test_a_job_that_is_not_written_there_is_struck_out():
    assert who(Website(links("team"), team=TEAM), Says(("Bo Ray", "Bo Ray", "Chief Executive Officer", "TOP"))) == [("Bo Ray", "", LIKELY)]


@pytest.mark.parametrize("doubts, level", [
    ("YES;THIS;TOP;YES;NO;95", SURE), ("YES;THIS;JOINT;YES;NO;90", SURE), ("YES;GROUP;TOP;YES;NO;95", LIKELY), ("YES;MEMBER;TOP;YES;NO;95", LIKELY), ("YES;UNCLEAR;TOP;YES;NO;95", LIKELY),
    ("YES;THIS;TOP;UNCLEAR;NO;95", LIKELY), ("YES;THIS;FOUNDER;YES;NO;95", LIKELY), ("YES;THIS;CHAIR;YES;NO;95", LIKELY), ("YES;THIS;TOP;YES;NO;60", LIKELY),
    ("YES;THIS;TOP;YES;NO;30", ""), ("NO;THIS;TOP;YES;NO;95", ""), ("YES;OTHER;TOP;YES;NO;95", ""), ("YES;THIS;TOP;PAST;NO;95", ""), ("YES;THIS;PART;YES;NO;95", ""),
])
def test_the_sceptic_decides_how_sure(doubts, level):
    assert [one[2] for one in who(Website(links("team"), team=TEAM), Says(ANN, doubts=doubts))] == ([level] if level else [])


def test_somebody_above():
    """Above a chief executive there is only a chair, who does not run the company. Above a director there may be somebody who does."""
    above = "YES;THIS;TOP;YES;Bo Ray;95"
    assert who(Website(links("team"), team=TEAM), Says(ANN, doubts=above))[0][2] == SURE
    assert who(Website(links("team"), team=cards(("Ann Lee", "Director"), ("Bo Ray", "Owner"))), Says(("Ann Lee", "Ann Lee", "Director", "TOP"), doubts=above))[0][2] == LIKELY


def test_what_is_against_it_is_said():
    assert look(Website(links("team"), team=TEAM), Says(ANN, doubts="YES;GROUP;TOP;YES;NO;95"))[0].but == "the page speaks of a company of the same group"


def test_after_a_no_the_next_one_is_asked_about():
    model = Says(ANN, ("Bo Ray", "Bo Ray", "Managing Director", "TOP"), doubts={"Ann Lee": "YES;THIS;TOP;PAST;NO;95", "Bo Ray": "YES;THIS;TOP;YES;NO;95"})
    assert who(Website(links("team"), team=cards(("Ann Lee", "Founder & CEO"), ("Bo Ray", "Managing Director"))), model) == [("Bo Ray", "Managing Director", SURE)]


@pytest.mark.parametrize("said", [None, "", "I cannot help with that.", "Ann Lee"])
def test_a_model_without_an_answer_is_told_apart_from_nobody(said):
    class Silent(Says):
        def ask(self, system, user):
            return said
    assert look(Website(links("team"), team=TEAM), Silent()) is None
    assert look(Website(links("team"), team=TEAM), Says()) == []


def test_a_website_of_the_whole_group_is_no_proof_for_one_member():
    site = Website(links("team"), team=TEAM)
    assert who(site, Says(ANN), company="Acme Polska Sp. z o.o.") == [("Ann Lee", "Founder & CEO", LIKELY)]
    assert who(site, Says(ANN), company="Globex Industries") == [("Ann Lee", "Founder & CEO", LIKELY)]
    assert who(site, Says(ANN), company="ACME Inc.") == [("Ann Lee", "Founder & CEO", SURE)]


def test_whoever_answers_for_a_website_does_not_run_the_company():
    law = "<p>Acme SARL</p><p>Directeur de la publication : Ann Lee</p>"
    model = Says(("Ann Lee", "Ann Lee", "Directeur de la publication", "LAW"), doubts="YES;THIS;LAW;YES;NO;90")
    assert SURE not in [one[2] for one in who(Website(links("mentions-legales"), mentions_legales=law), model)]


def test_whoever_has_left_by_another_page():
    news = "<p>Acme says goodbye. After twenty years Ann Lee has retired and grows olives in the south of France today.</p>"
    found = look(Website(links("team", "about"), team=TEAM, about=news), Says(ANN))
    assert [one.level for one in found] == [LIKELY] and found[0].but == "a page may say that they have left"


# With a register.

def officer(name="Ann Lee", job="Daglig leder", chief=True, company="Acme AS"):
    return Officer(name, job, chief, "Register", "https://register.example/1", company)


def test_a_register_as_a_second_witness():
    maybe = Person("Ann Lee", "Founder", LIKELY, (Proof(HOME, "Ann Lee | Founder"),), "a founder, and no page says who runs it now")
    (both,) = core.with_register([maybe], [officer()], "Acme AS")
    assert (both.level, both.but, len(both.pages)) == (SURE, "", 2)


@pytest.mark.parametrize("some, levels", [
    ([officer()], [SURE]), ([officer(), officer("Bo Ray")], [SURE, SURE]), ([officer(), officer("Bo Ray"), officer("Eva Holm")], [LIKELY] * 3), ([officer(chief=False)], [LIKELY]), ([officer(company="Globex Holding AS")], [LIKELY]), ([], []),
])
def test_a_register_as_the_only_witness(some, levels):
    assert [one.level for one in core.with_register([], some, "Acme AS")] == levels


# Without a model.

def test_rules_name_only_a_clear_card_and_are_never_sure():
    assert who(Website(links("team"), team=TEAM)) == [("Ann Lee", "Founder & CEO", LIKELY)]
    assert who(Website(links("team"), team="<p>Our founders began in a garage. Call Ann Lee.</p>")) == []


def test_a_row_of_directors_runs_nothing():
    assert who(Website(links("team"), team=cards(*((f"{name} Holm", "Director") for name in ("Ann", "Bo", "Eva", "Ida", "Max"))))) == []


# Which pages.

def test_a_page_is_read_once_and_only_a_few():
    site = Website(links("team", "our-team", "leadership", "about", "about-us", "company", "story", "contact", "kontakt", "impressum", "imprint", "news", "press", "blog", *(f"team/ann-{n}" for n in range(30))))
    for name in ("team", "about", "contact", "news"):
        site.pages[HOME + name] = page("<p>Nobody here.</p>" + name)
    read(site)
    assert len(site.asked) == len(set(site.asked)) <= pages.MOST_PAGES + 2


def test_the_tour_goes_on_from_what_it_has_read():
    site = Website(links("about"), about=links("about/management"), about__management=TEAM)
    assert who(site, Says(ANN)) == [("Ann Lee", "Founder & CEO", SURE)]


def test_an_old_article_is_not_read_as_today():
    said = "<p>“We are proud”, said Ann Lee, CEO of Acme, on Monday.</p>"
    old = (date.today() - timedelta(days=900)).isoformat()
    for day, found in ((date.today().isoformat(), [("Ann Lee", "CEO of Acme", SURE)]), (old, [])):
        site = Website(links("news/new-ceo-at-acme"), news__new_ceo_at_acme=f"<time datetime='{day}'>then</time>{said}")
        assert who(site, Says(("Ann Lee", "Ann Lee", "CEO of Acme", "TOP"))) == found


def test_pages_that_are_not_theirs_or_no_pages():
    wall = Website(links("team"), team="<h1>Making sure you're not a bot!</h1>" + TEAM)
    moved = Website(links("team"))
    moved.pages[HOME + "team"] = Page("https://globex.com/team", 200, page(TEAM))
    invented = Website(links("team"), team=TEAM + "<p>Lorem ipsum dolor sit amet</p>")
    assert [who(site, Says(ANN)) for site in (wall, moved, invented)] == [[], [], []]


def test_a_company_in_another_alphabet():
    site = Website("<a href='/pro-nas'>Про нас</a>", title="Акме", pro_nas=cards(("Олена Коваль", "Генеральна директорка"), ("Іван Петренко", "Керівник відділу продажів")))
    assert who(site, Says(("Олена", "Олена Коваль", "Генеральна директорка", "TOP")), company="Акме") == [("Олена Коваль", "Генеральна директорка", SURE)]
