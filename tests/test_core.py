"""A whole website, a small model that says what the test wants, and how sure that makes us."""
from datetime import date, timedelta

import pytest
from made_up import HOME, Says, Website, cards, links, page, rows

from whorunsit import ask, core, lines, pages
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
    assert look(Website(links("team"), team=TEAM), Says(ANN)) == [Person("Ann Lee", "Founder & CEO", SURE, (Proof(HOME + "team", "Ann Lee | Founder & CEO"),))]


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


# What a small model mixes up.

@pytest.mark.parametrize("team", [cards(("Ann Cole", "CEO"), ("Bo Lee", "CFO")), rows(("Ann Cole", "CEO"), ("Bo Lee", "CFO")), rows(("Ann Cole", ), ("Bo Lee", "CEO")), "<p>Ann Cole CEO Bo Lee CFO</p>"])
def test_nobody_is_made_of_two(team):
    """The page has Ann Cole and Bo Lee, and Ann Lee is nobody."""
    assert who(Website(links("team"), team=team), Says((1, "Ann Lee", "CEO", "TOP"))) == []


@pytest.mark.parametrize("there, said, shown", [("Ann Lee", "Ann Dana Cole Ray Lee", "Ann Lee"), ("Jörg Müller", "Jorg Muller", "Jörg Müller"), ("ANN McLEE", "Ann McLee", "Ann McLee"), ("ann lee", "Ann Lee", "Ann Lee"), ("Ann Lee", "ann lee", "Ann Lee"),
                                                ("Annabel (Ann) M. Lee", "Annabel M. Lee", "Annabel M. Lee"), ("Dr. Ann Lee, PhD", "Dr. Ann Lee", "Ann Lee"), ("Lee, Ann", "Lee, Ann", "Ann Lee")])
def test_a_name_is_shown_as_the_page_writes_it(there, said, shown):
    assert who(Website(links("team"), team=cards((there, "CEO"))), Says((1, said, "CEO", "TOP"))) == [(shown, "CEO", SURE)]


def test_a_name_on_two_lines():
    assert who(Website(links("team"), team=rows(("Ann", "Lee, MBA", "Owner"))), Says((1, "Ann Lee", "Owner", "TOP"))) == [("Ann Lee", "Owner", SURE)]


@pytest.mark.parametrize("there, said", [("Vice President", "President"), ("Assistant to the CEO", "CEO"), ("CEO's Assistant", "CEO"), ("Deputy Managing Director", "Managing Director"), ("Former CEO", "CEO"), ("Stellvertretende Geschäftsführerin", "Geschäftsführerin")])
def test_a_job_cut_out_of_a_smaller_one(there, said):
    """The page itself says that she does not run it."""
    assert who(Website(links("team"), team=cards(("Ann Lee", there), ("Bo Ray", "Clerk"))), Says((1, "Ann Lee", said, "TOP"))) == []


@pytest.mark.parametrize("line, said", [("CEO and former Vice President of Globex", "CEO"), ("Vice President until 2019, now President", "President"), ("Managing Directors", "Managing Director"), ("Founder & CEO", "CEO"), ("CEO, assistant to nobody", "CEO")])
def test_a_job_beside_a_smaller_one(line, said):
    assert who(Website(links("team"), team=cards(("Ann Lee", line), ("Bo Ray", "Clerk"))), Says((1, "Ann Lee", said, "TOP")))[0][:2] == ("Ann Lee", said)


def test_a_job_put_together_from_the_words_of_others_is_struck_out():
    team = cards(("Dana Cole", "Sales Director"), ("Bo Ray", "Managing Partner"))
    assert who(Website(links("team"), team=team), Says((1, "Dana Cole", "Managing Director", "TOP"))) == [("Dana Cole", "", LIKELY)]


@pytest.mark.parametrize("team, name", [(rows(("Ann Lee", "Office Manager"), ("Bo Ray", "CEO")), "Ann Lee"), (rows(("Ann Lee", "CEO"), ("Bo Ray", "Office Manager")), "Bo Ray"),
                                        (rows(("CEO", "Ann Lee"), ("Office Manager", "Bo Ray")), "Bo Ray"), (rows(("CEO", "Ann Lee"), ("Head of Sales", "Bo Ray")), "Bo Ray")])
def test_the_job_of_the_neighbour(team, name):
    """One line too far is the most ordinary mistake on a page without boxes. How its other cards are built tells whose job it is."""
    (one,) = look(Website(links("team"), team=team), Says((name, name, "CEO", "TOP")))
    assert (one.level, one.but) == (LIKELY, "the page may give this job to somebody else")


@pytest.mark.parametrize("team", [rows(("Ann Lee", "CEO"), ("Bo Ray", "Office Manager")), rows(("CEO", "Ann Lee"), ("Office Manager", "Bo Ray")), cards(("Ann Lee", "CEO"), ("Bo Ray", "Office Manager")), "<p>Bo Ray (CFO) & Ann Lee (CEO)</p>", "<p>Ann Lee | CEO</p><p>Bo Ray</p>",
                                  "<p>CEO: Ann and Bo Lee</p>"])
def test_their_own_job(team):
    assert who(Website(links("team"), team=team), Says((1, "Ann Lee", "CEO", "TOP"))) == [("Ann Lee", "CEO", SURE)]


def test_two_with_one_job_of_whom_one_has_a_name_we_do_not_know():
    team = rows(("Quarx Lee", "CEO"), ("Bo Ray", "CEO"))
    assert who(Website(links("team"), team=team), Says(("Quarx Lee", "Quarx Lee", "CEO", "TOP"))) == [("Quarx Lee", "CEO", SURE)]


@pytest.mark.parametrize("doubts, last", [("NEIN;THIS;TOP;YES;NO;95", "NOTHING;"), ("PERSON;THIS;TOP;YES;NO;95", "NOTHING;"), ("YES;THIS;TOP;YES;NO;95", "It is no TEMPLATE. NOTHING;")])
def test_only_a_yes_is_a_yes(doubts, last):
    assert SURE not in [one[2] for one in who(Website(links("team"), team=TEAM), Says(ANN, doubts=doubts, last=last)) or ()]


@pytest.mark.parametrize("person, level", [("YES", [SURE]), ("yes", [SURE]), ("Ann Lee", [SURE]), ("NO", []), ("NEIN", []), ("Bo Ray", [])])
def test_is_it_a_person(person, level):
    """One answer in a hundred of the model we tested with gave the name in the place of the yes."""
    assert [one[2] for one in who(Website(links("team"), team=TEAM), Says(ANN, doubts=f"{person};THIS;TOP;YES;NO;95"))] == level


@pytest.mark.parametrize("said, but", [("nothing;", ""), ("- NOTHING;", ""), ("1. Nothing; the pages support it", ""), ("Past; she left in 2019", ask.MISTAKES["PAST"]), ("It is no TEMPLATE. NOTHING;", None), ("", None), ("Nobody knows", None)])
def test_how_the_last_answer_is_read(said, but):
    assert ask.mistake(said) == but


@pytest.mark.parametrize("model", [Says(("| 1 | Ann Lee", "CEO |", "", "TOP |")), Says(ANN, doubts="person: YES; house: THIS; role: TOP; now: YES; above: NO; sure: 95"), Says(ANN, last="I think so.")])
def test_an_answer_that_nobody_can_read_is_spoken_of(model):
    """Whoever tries a model of their own has to learn that it had no part in the answer."""
    assert look(Website(links("team"), team=TEAM), model) is None and model.troubles == ["the model's answer could not be read"]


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


def test_a_brother_in_the_register_is_somebody_else():
    chair = Person("Ann Lee", "Chair of the Board", LIKELY, (Proof(HOME, "Ann Lee | Chair of the Board"),), "chairs the board")
    found = core.with_register([chair], [officer("Anders Lee"), officer("Ann Lee", "Styrets leder", False)], "Acme AS")
    assert [(one.name, one.level) for one in found] == [("Anders Lee", SURE), ("Ann Lee", LIKELY)]


@pytest.mark.parametrize("company, called, level", [("Acme AS", [], SURE), ("", ["Acme Pumps", "acme"], SURE), ("", ["Zorbo", "zorbo"], LIKELY), ("Zorbo", ["Acme", "acme"], LIKELY), ("", [], LIKELY)])
def test_whose_number_it_is(company, called, level):
    """The only number on a website may be that of the agency that made it, or of the house where it is hosted."""
    (one,) = core.with_register([], [officer()], company, called)
    assert one.level == level and one.but.startswith("" if level == SURE else "the register speaks of another company")


# Without a model.

@pytest.mark.parametrize("third", [("Dana Cole", "Managing Partner"), ("Dana Cole", "President"), ("Dana Cole", "Co-founder")])
def test_two_chiefs_do_not_make_the_third_one_chief(third):
    found = look(Website(links("team"), team=cards(("Ann Lee", "CEO"), ("Bo Ray", "CEO"), third)))
    assert [(one.name, one.but) for one in found[:2]] == [(name, "found by rules alone; several are called the chief") for name in ("Ann Lee", "Bo Ray")]


def test_nobody_gets_the_job_of_somebody_whose_name_we_do_not_know():
    """A heading, then a first name that is in no list, twice as so often (once under the picture). Bo is a founder, and no more."""
    founders = "<section><h2>Founders</h2>" + cards(("Quarx Holm", "Quarx Holm", "Founder, President and CEO", "Quarx Holm began in 1993."), ("Bo Ray", "Bo Ray", "Founder and Fellow", "Bo Ray began in 1993.")) + "</section>"
    team = founders + "<section><h2>Officers</h2>" + cards(("Dana Cole", "Chief Financial Officer"), ("Eva Brandt", "Chief Commercial Officer")) + "</section>"
    found = who(Website(links("team"), team=team))
    assert found[0] == ("Quarx Holm", "Founder, President and CEO", LIKELY) and all("CEO" not in job for name, job, _ in found if name != "Quarx Holm")


def test_whoever_runs_the_company_of_one_country_does_not_run_the_group():
    lands = "".join(f"<p>Acme {land} {form}</p><p>{what}: {name}</p>" for land, form, what, name in (
        ("Österreich", "Gesellschaft m. b. H.", "Geschäftsführer", "Ann Lee"), ("Deutschland", "GmbH", "Geschäftsführung", "Bo Ray, Dana Cole"), ("Schweiz", "AG", "Geschäftsleitung", "Eva Brandt"), ("France", "SAS", "Président", "Max Holm")))
    assert who(Website(links("contact"), contact=lands), company="") == []
    assert who(Website(links("contact"), contact="<p>Acme Ltd</p><p>Managing Director: Ida Cole</p>" + lands), company="") == [("Ida Cole", "Managing Director", LIKELY)]
    assert ("Ann Lee", "Geschäftsführer", LIKELY) in who(Website(links("contact"), at="https://acme.at/", contact=lands), company="", address="acme.at")
    assert ("Ann Lee", "Geschäftsführer", LIKELY) in who(Website(links("contact"), at="https://acme-oesterreich.com/", contact=lands), company="Acme Österreich", address="acme-oesterreich.com")
    assert who(Website(links("contact"), contact="<p>Acme Österreich GmbH</p><p>Geschäftsführer: Ann Lee</p>"), company="") == [("Ann Lee", "Geschäftsführer", LIKELY)]


def test_a_heading_for_several_becomes_the_job_of_one():
    assert who(Website(links("team"), team="<h2>Our founders</h2><p>Ann Lee</p><p>Bo Ray</p>")) == [("Ann Lee", "Founder", LIKELY), ("Bo Ray", "Founder", LIKELY)]
    assert who(Website(links("team"), team=cards(("Ann Lee", "Business Partners CEO")))) == [("Ann Lee", "Business Partners CEO", LIKELY)]


def test_whoever_comes_after_a_chief_who_has_left_is_not_the_chief():
    team = cards(("Ann Lee", "CEO"), ("Dana Cole", "Managing Partner"), ("Bo Ray", "Co-founder"))
    site = Website(links("team", "about"), team=team, about="<p>Ann Lee has retired.</p>")
    assert who(site) == []


def test_rules_name_only_a_clear_card_and_are_never_sure():
    assert who(Website(links("team"), team=TEAM)) == [("Ann Lee", "Founder & CEO", LIKELY)]
    assert who(Website(links("team"), team="<p>Our founders began in a garage. Call Ann Lee.</p>")) == []


def test_a_row_of_directors_runs_nothing():
    assert who(Website(links("team"), team=cards(*((f"{name} Holm", "Director") for name in ("Ann", "Bo", "Eva", "Ida", "Max"))))) == []


# The address on LinkedIn that the page itself links.

@pytest.mark.parametrize("links_, shown", [
    ("<a href='https://www.linkedin.com/in/ann-lee-12345/'>in</a>", "https://www.linkedin.com/in/ann-lee-12345"), ("<a href='http://no.linkedin.com/in/annlee?trk=x'><img src=in.svg></a>", "https://www.linkedin.com/in/annlee"),
    ("<a href='https://linkedin.com/in/AnnLee#about'>in</a><a href='https://www.linkedin.com/in/annlee/'><img src=in.svg></a>", "https://www.linkedin.com/in/AnnLee"),
    # Somebody else's, the company's, two of them, one that names nobody, and none.
    ("<a href='https://www.linkedin.com/in/bo-ray'>in</a>", ""), ("<a href='https://www.linkedin.com/company/ann-lee'>in</a>", ""), ("<a href='https://www.linkedin.com/in/ann-lee-1'>in</a><a href='https://www.linkedin.com/in/ann-lee-2'>in</a>", ""),
    ("<a href='https://www.linkedin.com/in/b7a31c'>in</a>", ""), ("<a href='https://www.linkedin.com.globex.com/in/ann-lee'>in</a>", ""), ("<a href='https://www.linkedin.com/in/joann-leeds'>in</a>", ""), ("", ""),
])
def test_the_address_that_the_page_links_for_this_very_person(links_, shown):
    site = Website(links("team"), team=cards(("Ann Lee", f"Founder & CEO {links_}"), ("Bo Ray", "Clerk")))
    assert [one.profile for one in look(site, Says(ANN))] == [shown] and [one.profile for one in look(site)] == [shown]
    assert not any("linkedin" in url for url in site.asked)


@pytest.mark.parametrize("name, address, shown", [("Jörg Müller", "j%C3%B6rg-m%C3%BCller-1", True), ("Jörg Müller", "joerg-mueller", True), ("Ann Marie Lee", "ann-lee", True), ("Ann Lee", "lee-ann", True), ("Bo Li", "boli", False), ("Li Wei", "li-wei-9", True), ("山田花子", "hanako", False)])
def test_whose_address_it_is(name, address, shown):
    sheet = lines.read(f"<a href='https://www.linkedin.com/in/{address}'>in</a>")
    assert bool(core.profile(name, sheet)) is shown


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
