"""What a second reader found by breaking 0.1.1 on purpose before it was out: most of it are right answers that the cures of the first reader's findings had taken away. Every person, company and
page is invented."""
import csv
import os
import re
import time

import pytest
from made_up import HOME, Says, Website, cards, links, rows

from whorunsit import ask, batch, core, gone, names, proof, registers, removed, titles
from whorunsit.find import Answer, whorunsit

DANA, KIM = ("Dana Cole", "Head of Sales"), ("Kim Fox", "Office Manager")


class Honest(Says):
    """The right excerpt: the one that holds the name and the job."""

    def ask(self, system, user):
        if system in (ask.LAST, ask.DOUBT):
            return super().ask(system, user)
        some = [row for row in user.splitlines() if re.match(r"\d+ \(", row)]
        said = []
        for name, job, kind in self.picks:
            number = next((at for at, row in enumerate(some, 1) if name.split()[0].lower() in row.lower() and job.lower() in row.lower()), 1)
            said.append(f"{number};{name};{job};{kind}")
        return "\n".join(said)


def answer(*picks, model=True, doubts="YES;THIS;TOP;YES;NO;95", register=False, site="acme.com", company=None, front="", at=None, **pages):
    web = Website(front + links(*pages), at=at or f"https://{site}/", **pages)
    return whorunsit(site, company, reader=web, model=Honest(*picks, doubts=doubts) if model else None, register=register)


# "sure" of something no page says.

@pytest.mark.parametrize("line", ["Geschäftsführer: Ann Lee, Bo Cole", "Managing Directors: Ann Lee, Bo Cole"])
def test_a_person_made_of_two_in_a_row(line):
    """"Lee, Bo" out of "Ann LEE, BO Cole" is a Bo Lee"""
    job = line.partition(":")[0]
    assert not answer(("Bo Lee", job, "TOP"), team=f"<p>{line}</p>")


@pytest.mark.parametrize("body", ["<p>Bo Ray (CEO), Ann Lee (CFO)</p>", "<p>Acme is led by CEO Bo Ray and office manager Ann Lee.</p>",
                                  rows(("Ann Lee", "Office Manager"), ("Anders Lee", "CEO"), ("Bo Ray", "Sales")), rows(("Office Manager", "Ann Lee"), ("CEO", "Bo Ray"), ("Sales", "Dana Cole"))])
def test_the_job_of_the_neighbour_in_every_shape(body):
    """nobody owns the job where the page has no card, and that counts as hers"""
    assert answer(("Ann Lee", "CEO", "TOP"), team=body).level != "sure"


@pytest.mark.parametrize("title, job", [("President, North America", "President"), ("CEO of Globex", "CEO"), ("CEO, Globex", "CEO"), ("Product Owner", "Owner"), ("Managing Director Sales", "Managing Director"), ("Speechwriter for the CEO", "CEO")])
def test_a_job_cut_out_of_a_smaller_one(title, job):
    """the quote under "sure" says the opposite"""
    assert answer(("Ann Lee", job, "TOP"), team=cards(("Ann Lee", title), ("Bo Ray", "Chief Executive Officer"))).level != "sure"


@pytest.mark.parametrize("about", ["Ann Lee led Acme as CEO from 2012 to 2019, and Bo Ray is CEO now.", "Ann Lee was CEO from 2012 to 2019; her son Bo Lee is CEO today.",
                                   "Ann Lee was CEO of Acme from 2012 to 2019. She is President and founder of the Lee Foundation."])
def test_the_successor_is_the_chief_today_and_not_she(about):
    """the "is CEO" of whoever came after her counts as hers"""
    assert answer(("Ann Lee", "CEO", "TOP"), team=cards(("Ann Lee", "CEO"), DANA), about=f"<p>{about}</p>").level != "sure"


@pytest.mark.parametrize("page, register", [("Paul Lee", "Pauline Lee"), ("Per Dahl", "Pernille Dahl"), ("Henri Lee", "Henriette Lee"), ("Tor Dahl", "Torunn Dahl")])
def test_the_register_names_the_sister(monkeypatch, page, register):
    """one first name begins the other, so the brother gets the "sure" of the sister"""
    def fetch(address):
        if address.endswith("/roller"):
            first, last = register.split()
            return {"rollegrupper": [{"roller": [{"type": {"kode": "DAGL"}, "person": {"navn": {"fornavn": first, "etternavn": last}}}]}]}
        return {"navn": "ACME AS"} if "enheter/974760673" in address else {}
    monkeypatch.setattr(registers, "fetch", fetch)
    found = answer((page, "Styreleder", "CHAIR"), doubts="YES;THIS;CHAIR;YES;NO;90", register=True, site="acme.no", front="<p>Acme AS, org.nr. 974 760 673</p>", team=cards((page, "Styreleder"), DANA))
    assert (found.name, found.level) != (page, "sure")
    assert found.name == register


def test_somebody_of_the_family_stands_above():
    """the sceptic says who stands above, and Peter is taken for Paul himself"""
    found = answer(("Paul Lee", "Managing Director", "TOP"), doubts="YES;THIS;TOP;YES;Peter Lee;95", team=cards(("Paul Lee", "Managing Director"), ("Peter Lee", "CEO"), DANA))
    assert (found.level, found.but) == ("likely", "somebody else may stand above")


def test_the_chief_is_no_double_of_the_chairman():
    """one last name and one first letter, and the second of the list is dropped"""
    found = answer(("Paul Lee", "Chairman", "CHAIR"), ("Peter Lee", "CEO", "TOP"), team=cards(("Paul Lee", "Chairman"), ("Peter Lee", "CEO"), DANA))
    assert found.name == "Peter Lee"


# Right answers that the cures take away. All of these are "sure" in 0.1.0.

@pytest.mark.parametrize("name, job, body", [
    ("Ann Lee", "CEO", cards(("Bo Ray", "Deputy CEO"), ("Ann Lee", "Berlin", "CEO"))), ("Ann Lee", "CEO", cards(("Kim Fox", "Assistant to the CEO"), ("Ann Lee", "+44 20 123456", "CEO"))),
    ("Ann Lee", "President", cards(("Bo Ray", "Vice President"), ("Ann Lee", "Boston, MA", "President"))), ("Ann Lee", "CEO", "<p>Bo Ray (Deputy CEO), Ann Lee (CEO)</p>"),
    ("Ann Lee", "CEO", "<p>Bo Ray, deputy CEO, and Ann Lee, CEO, look forward to meeting you.</p>"), ("Ann Lee", "CEO", cards(("Ann Lee", "Vice Chairman and CEO"), DANA)),
])
def test_the_chief_beside_a_deputy(name, job, body):
    """the deputy's or the assistant's title decides over the chief"""
    assert (answer((name, job, "TOP"), team=body).name, answer((name, job, "TOP"), team=body).level) == (name, "sure")


def test_nobody_else_is_sure_in_the_place_of_the_chief():
    """and whoever comes second on an honest list is "sure\""""
    found = answer(("Ann Lee", "CEO", "TOP"), ("Bo Ray", "President", "TOP"), team=cards(("Ann Lee", "Vice Chairman & CEO"), ("Bo Ray", "President")))
    assert found.name == "Ann Lee"


@pytest.mark.parametrize("line", ["Ann Lee, CEO, studied engineering at the University of Essen (1990-1995).", "Ann Lee, CEO of Acme, played basketball for Norway (1988-1992).", "Ann Lee, CEO, worked for Globex (2001-2005) and Initech (2006-2010)."])
def test_years_in_brackets_are_a_life_and_no_farewell(line):
    """any years in brackets behind the name mean that she has left"""
    assert not gone.has_gone("Ann Lee", [[line]], ["acme"])
    assert answer(("Ann Lee", "CEO", "TOP"), about=f"<p>{line}</p>").level == "sure"


@pytest.mark.parametrize("name, body", [("Bo Lee", cards(("Ann & Bo Lee", "Owners"), DANA)), ("Ann Lee", cards(("Lee, Ann", "Owners"), DANA))])
def test_the_next_card_does_not_take_the_job(name, body):
    """where nobody can read the name on a card, its job goes to the next one"""
    assert answer((name, "Owners", "TOP"), team=body).level == "sure"


def test_a_name_on_two_lines_that_both_look_like_one():
    """Juan Carlos / Garcia Lopez"""
    assert answer(("Juan Carlos García López", "CEO", "TOP"), team=cards(("Juan Carlos", "García López", "CEO"), DANA)).level == "sure"


def test_a_couple_with_two_first_names():
    """Ann Marie and Bo Lee are a couple as well."""
    assert names.as_written("Ann Marie Lee", "Ann Marie and Bo Lee, owners") != ""


def test_the_brand_is_not_the_legal_name(monkeypatch):
    """the number stands in the company's own footer, beside its legal name"""
    monkeypatch.setattr(registers, "fetch", lambda address: {"rollegrupper": [{"roller": [{"type": {"kode": "DAGL"}, "person": {"navn": {"fornavn": "Ann", "etternavn": "Lee"}}}]}]} if address.endswith("/roller") else {"navn": "NORDIC PUMPS AS"})
    found = answer(register=True, site="acme.no", front="<p>We make pumps.</p><footer>© 2026 Nordic Pumps AS · Org.nr. 974 760 673</footer>", team="<p>Welcome</p>")
    assert (found.name, found.level) == ("Ann Lee", "sure")


@pytest.mark.parametrize("line", ["- YES;THIS;TOP;YES;NO;95", "1. YES;THIS;TOP;YES;NO;95", "Answer: YES;THIS;TOP;YES;NO;95"])
def test_a_model_that_writes_a_list(line):
    """nobody, for every company, and not a word why"""
    assert answer(("Ann Lee", "CEO", "TOP"), doubts=line, team=cards(("Ann Lee", "CEO"), DANA)).level == "sure"


def test_an_answer_that_cannot_be_read_is_spoken_of():
    """"JA" is no NO"""
    assert ask.doubted("JA;THIS;TOP;JA;NEIN;95", "Ann Lee") is None


# In both versions.

@pytest.mark.parametrize("name", ["Ann O'Brien", "Ann O’Neill", "Bo D'Angelo", "Kim N'Diaye"])
def test_a_name_with_an_apostrophe(name):
    """nobody can be called O'Brien where a model is asked"""
    found = answer((name, "CEO", "TOP"), team=cards((name, "CEO"), DANA))
    assert (found.name, found.level) == (name, "sure")
    assert gone.has_gone(name, [[f"{name} has retired."]], ["acme"])


def test_a_couple_does_not_make_an_owner_of_the_next_one():
    """Ann & Bo Lee, Owners, and below them the staff."""
    assert answer(model=False, team=cards(("Ann & Bo Lee", "Owners"), DANA, KIM)).name != "Dana Cole"


def test_the_contact_person_is_not_the_managing_director():
    """A label that nobody knows, a name, a job, a name: the jobs stand above the names."""
    assert answer(model=False, team=rows(("Your contact", "Kim Fox"), ("Managing Director", "Ann Lee"))).name != "Kim Fox"


def test_a_branch_in_a_menu_is_nobody():
    """toyota.com"""
    assert not answer(model=False, about=rows(("Acme Fleet", "Southeast Acme Finance", "Acme Insurance", "OWNERS", "Owners Resources", "Austin Healey", "Jordan River")))


def test_a_colleagues_address():
    """María's `profile` is that of José María"""
    body = "<div><h3>María García</h3><p>CEO</p></div><div><h3>José María García</h3><p>CFO</p><a href='https://www.linkedin.com/in/jose-maria-garcia'>LinkedIn</a></div>"
    assert answer(("María García", "CEO", "TOP"), team=body).profile == ""


def test_two_rows_that_only_the_country_tells_apart(monkeypatch, tmp_path):
    """the French chief in the row of the Norwegian company"""
    broken = [True]

    def ask_one(website, company, *, country="", **_):
        return Answer(website, company, why="the model gave no answer") if country == "Norway" and broken[0] else Answer(website, company, name=f"Ann {country}", job="CEO", level="sure")
    monkeypatch.setattr(batch, "whorunsit", ask_one)
    table, out = tmp_path / "in.csv", tmp_path / "out.csv"
    table.write_text("website,company,country\nacme.com,Acme,Norway\nacme.com,Acme,France\n", encoding="utf-8")
    options = {"model": None, "register": False}
    batch.run(str(table), str(out), 2, options)
    broken[0] = False
    batch.run(str(table), str(out), 2, options)
    assert [row[2] for row in csv.reader(out.read_text(encoding="utf-8").splitlines())][1:] == ["Ann Norway", "Ann France"]


def test_a_second_question_about_a_slow_website(monkeypatch):
    """robots.txt wants ten seconds between two pages: three pages for each question, and not for the life of the program."""
    import test_web

    from whorunsit import web
    monkeypatch.setattr(web, "PAUSE", 0.0)
    monkeypatch.setattr(web.time, "sleep", lambda _: None)
    net = test_web.Internet()
    try:
        net.pages["acme.example/robots.txt"] = test_web.reply("User-agent: *\nCrawl-delay: 10", Content_Type="text/plain")
        net.pages["acme.example/"] = test_web.reply("<title>Acme</title><a href='/team'>Team</a>")
        net.pages["acme.example/team"] = test_web.reply(cards(("Ann Lee", "CEO"), DANA))
        reader = web.Reader(_internet=net)
        asked = [whorunsit("http://acme.example", company, reader=reader, model=None, register=False) for company in (None, "Acme Ltd")]
    finally:
        net.shutdown()
        net.server_close()
    assert [one.name for one in asked] == ["Ann Lee", "Ann Lee"]


# A title is made smaller by a word that we know, and by no other.

@pytest.mark.parametrize("title, job, smaller", [
    ("President, North America", "President", "President, North America"), ("Managing Director, Asia Pacific", "Managing Director", "Managing Director, Asia Pacific"), ("Managing Director Sales", "Managing Director", "Managing Director Sales"),
    ("Country Managing Director", "Managing Director", "Country Managing Director"), ("Regional President", "President", "Regional President"), ("President of the Works Council", "President", "President of the Works Council"),
    ("CEO, Globex", "CEO", "CEO, Globex"), ("CEO (Globex)", "CEO", "CEO (Globex)"), ("CEO at Globex", "CEO", "CEO at Globex"), ("CEO, Acme Germany", "CEO", "CEO, Acme Germany"), ("Speechwriter for the CEO", "CEO", "Speechwriter for the CEO"),
    ("Product Owner", "Owner", "Product Owner"), ("Process Owner", "Owner", "Process Owner"), ("Franchise Owner", "Owner", "Franchise Owner"), ("Geschäftsführer der Globex GmbH", "Geschäftsführer", "Geschäftsführer der Globex GmbH"),
    ("Gérant de Globex SARL", "Gérant", "Gérant de Globex SARL"), ("President & CEO, Globex Foundation", "President & CEO", "President & CEO, Globex Foundation"),
    ("Acting CEO", "CEO", ""), ("Store Owner", "Owner", ""), ("CEO Management Team", "CEO", ""), ("Owner: BSEE", "Owner", ""), ("Firmeninhaber: DI", "Firmeninhaber", ""), ("CEO, MBA", "CEO", ""), ("CEO, Acme Ltd", "CEO", ""),
    ("CEO of Acme Robotics", "CEO", ""), ("President & CEO Chairman, Globex Foundation", "President & CEO", ""), ("Noms des dirigeants de l’entreprise", "dirigeants", ""), ("Vertreten durch die Geschäftsführer", "Geschäftsführer", ""),
    ("Directeur de la publication : M. , Gérant", "Gérant", ""), ("CEO and proud father of three", "CEO", ""), ("CEO, Sales Director", "CEO", ""), ("CEO, Keynote Speaker", "CEO", ""), ("Geschäftsführer Vertrieb", "Geschäftsführer", ""),
    ("Kaufmännischer Geschäftsführer", "Geschäftsführer", ""), ("Owner, Sales", "Owner", ""), ("Founder and CEO", "CEO", ""), ("Group Managing Director", "Managing Director", ""), ("CEO, Springfield, IL", "CEO", ""), ("Inhaberin, Yogalehrerin", "Inhaberin", ""),
])
def test_what_makes_a_title_smaller(title, job, smaller):
    assert titles.smaller(title, core._way(job), ["acme"]) == smaller


def test_the_land_of_the_website_is_the_whole_company():
    """"Managing Director United Kingdom" runs acme.co.uk, and only a part of acme.com."""
    team = cards(("Ann Lee", "Managing Director United Kingdom"), DANA)
    assert answer(("Ann Lee", "Managing Director", "TOP"), site="acme.co.uk", team=team).level == "sure"
    found = answer(("Ann Lee", "Managing Director", "TOP"), team=team)
    assert (found.level, found.but) == ("likely", "the page says more: Managing Director United Kingdom")
    assert answer(("Ann Lee", "President", "TOP"), site="acme.co.uk", team=cards(("Ann Lee", "President, Asia Pacific"), DANA)).level == "likely"


def test_the_legal_name_is_no_other_company():
    """The website says below whose it is: "CEO of Nordic Pumps" is the chief of Acme."""
    team = cards(("Ann Lee", "CEO of Nordic Pumps"), DANA)
    assert answer(("Ann Lee", "CEO", "TOP"), front="<footer>© 2026 Nordic Pumps Ltd</footer>", team=team).level == "sure"
    assert answer(("Ann Lee", "CEO", "TOP"), front="<footer>© 2026 Acme Ltd</footer>", team=team).level == "likely"


# Names.

def test_two_people_of_one_name_beside_each_other():
    """"lee, ann" stands there, over the end of one name and the beginning of the next, and behind it "ann lee"."""
    assert names.as_written("Ann Lee", "In the footsteps of his father, Max Lee, Ann Lee founded Acme.") == "Ann Lee"


@pytest.mark.parametrize("line, name, whole", [("Juan Carlos Lopez", "Juan Carlos", "Juan Carlos Lopez"), ("Ann Marie Lee, CEO", "Ann Marie", "Ann Marie Lee"), ("Ann Lee-Cole", "Ann Lee", "Ann Lee-Cole"), ("Ann Lee.png", "Ann Lee", "Ann Lee"), ("Ann Lee--3.jpg", "Ann Lee", "Ann Lee"),
                                               ("CEO Ann Lee and Bo Ray", "Ann Lee", "Ann Lee"), ("Ann Lee", "Ann Lee", "Ann Lee"), ("Ann Lee | Berlin", "Ann Lee", "Ann Lee"), ("Ann Lee - Acme", "Ann Lee", "Ann Lee")])
def test_a_name_is_shown_to_its_end(line, name, whole):
    assert names.whole(name, line) == whole


def test_half_a_name_is_not_sure_of_itself():
    assert answer(("Juan Carlos", "CEO", "TOP"), team=cards(("Juan Carlos Lopez", "CEO"), DANA)).name == "Juan Carlos Lopez"


def test_a_job_in_japanese_is_nobody():
    """Two titles in one line have the shape of a family name and a first name."""
    team = "<div><p>代表取締役社長 社長執行役員</p><p>成澤素明</p></div><div><p>取締役 常務執行役員</p><p>山田太郎</p></div>"
    assert answer(("成澤素明", "代表取締役社長 社長執行役員", "TOP"), team=team).level == "sure"


def test_the_letters_of_the_page():
    found = answer(("Jorg Muller", "ceo", "TOP"), team=cards(("JÖRG MÜLLER", "CEO"), DANA))
    assert (found.name, found.job) == ("Jörg Müller", "CEO")


@pytest.mark.parametrize("body, shown", [
    ("<div><h3>Ann Lee</h3><p>CEO</p><a href='https://www.linkedin.com/in/ann-lee-4711'>in</a></div>", True), ("<div><h3>Ann Lee</h3><p>CEO</p></div><div><h3>Ann Lee-Cole</h3><p>CFO</p><a href='https://www.linkedin.com/in/ann-lee-cole'>in</a></div>", False),
    ("<div><h3>Ann Lee</h3><p>CEO</p></div><div><h3>Dana Cole</h3><p>CFO</p><a href='https://www.linkedin.com/in/ann-lee'>in</a></div>", False), ("<div><h3>Ann Lee</h3><p>CEO</p><a href='https://www.linkedin.com/in/ann-lee-acme'>in</a></div>", True),
    ("<div><h3>Ann Lee</h3><p>CEO</p><a href='https://www.linkedin.com/in/ann-lee'><img src='in.png'></a></div><div><h3>Dana Cole</h3><p>CFO</p></div>", True),
    ("<div><h3>Dana Cole</h3><p>CFO</p></div><div><a href='https://www.linkedin.com/in/ann-lee'><img src='in.png'></a><h3>Ann Lee</h3><p>CEO</p></div>", True)])
def test_whose_card_the_address_stands_on(body, shown):
    assert bool(answer(("Ann Lee", "CEO", "TOP"), team=body).profile) is shown


# Registers.

@pytest.mark.parametrize("footer, is_own", [
    ("© 2026 Nordic Pumps AS · Org.nr. 974 760 673", True), ("Nordic Pumps AS, org.nr. 974 760 673", True), ("Website by Nordic Pumps AS, org.nr. 974 760 673", False), ("Nettsiden er laget av Nordic Pumps AS, org.nr. 974 760 673", False),
    ("Hosting: Nordic Pumps AS, org.nr. 974 760 673", False), ("Hosting</p><p>Nordic Pumps AS, org.nr. 974 760 673", False)])
def test_whose_number_stands_in_the_footer(monkeypatch, footer, is_own):
    monkeypatch.setattr(registers, "fetch", lambda address: {"rollegrupper": [{"roller": [{"type": {"kode": "DAGL"}, "person": {"navn": {"fornavn": "Ann", "etternavn": "Lee"}}}]}]} if address.endswith("/roller") else {"navn": "NORDIC PUMPS AS"})
    found = answer(register=True, site="acme.no", front=f"<p>We make pumps.</p><p>{footer}</p>", team="<p>Welcome</p>")
    assert (found.name, found.level) == ("Ann Lee", "sure" if is_own else "likely")


def test_two_ways_to_write_an_umlaut_in_a_register():
    assert registers.is_theirs(registers.Officer("Ann Lee", "Daglig leder", True, "", "", "MUELLER PUMPER AS"), ["Müller Pumper AS"])


# What is shown of a page.

@pytest.mark.parametrize("body, job, words", [
    ("<h1>Impressum</h1><p>Lee Pumpen<br>Inhaberin: Ann Lee<br>Rosenweg 12, 2. Stock<br>12345 Musterstadt</p>", "Inhaberin", "Inhaberin: Ann Lee"), ("<p>Inhaberin: Ann Lee, Rosenweg 12, 12345 Musterstadt</p>", "Inhaberin", "Inhaberin: Ann Lee"),
    ("<p>Inhaberin: Ann Lee, Witwe, Mitglied einer Kirche</p>", "Inhaberin", "Inhaberin: Ann Lee"), ("<p>Ann Lee, CEO since 2016, mother of three</p>", "CEO", "Ann Lee, CEO since 2016"),
    (cards(("Ann Lee", "Founder & CEO of Acme", "Ann began in a garage."), DANA), "Founder & CEO", "Ann Lee | Founder & CEO of Acme"), ("<h2>Geschäftsführung</h2><p>Ann Lee</p><p>Bo Ray</p>", "Geschäftsführung", "Geschäftsführung | Ann Lee")])
def test_the_proof_holds_the_job_and_no_private_life(body, job, words):
    found = answer(("Ann Lee", job, "TOP"), front=body)
    assert found.pages[0].words == words


@pytest.mark.parametrize("text, left", [("ann @ acme.com", ""), ("ann {at} acme.com", ""), ("ann -at- acme.com", ""), ("studied in Essen (1990-1995)", "studied in Essen (1990-1995)"), ("CEO (2016-2031)", "CEO (2016-2031)"), ("CEO @ Acme", "CEO @ Acme")])
def test_more_ways_to_write_an_address(text, left):
    assert proof.without_contacts(text) == left


# People who asked not to be named, in the answer that names somebody else.

@pytest.fixture
def ann_is_out(monkeypatch):
    monkeypatch.setattr(removed, "_fingerprints", lambda: {removed.fingerprint(name, place) for name, place in (("Ann Lee", "acme.com"), ("山田太郎", "acme.com"))})


@pytest.mark.parametrize("team, job", [
    ("<h1>Ann Lee</h1><p>Works with</p>" + cards(("Bo Ray", "Managing Director")), "Managing Director"), (cards(("Bo Ray", "Managing Director with Ann Lee")), "Managing Director with Ann Lee"),
    ("<p>Bo Ray, Managing Director, " + "pumps and valves " * 6 + "Founder: Ann Lee</p>", "Managing Director"), ("<p>Bo Ray, Managing Director 山田太郎 創業者</p>", "Managing Director")])
def test_whoever_asked_out_is_nowhere_in_the_answer(ann_is_out, team, job):
    found = answer(("Bo Ray", job, "TOP"), front="<a href='/team/ann-lee'>Our team</a>", team__ann_lee=team)
    assert found.name == "Bo Ray" and not re.search("(?i)ann|山田", str(found))
    assert found.pages[0].url == HOME


def test_nor_in_the_name_of_the_company(ann_is_out):
    found = whorunsit("acme.com", reader=Website("<p>Consulting</p>", title="Ann Lee"), model=None, register=False)
    assert not found and "Ann" not in str(found)


# Tables, and what a website may ask us to do.

def test_a_link_stays_a_link(monkeypatch, tmp_path):
    monkeypatch.setattr(batch, "whorunsit", lambda website, company, **_: Answer(website, company, name="Ann Lee", job="CEO", level="sure"))
    real, link = tmp_path / "real.csv", tmp_path / "link.csv"
    (tmp_path / "in.csv").write_text("website\nacme.com\nglobex.com\n", encoding="utf-8")
    real.write_text("", encoding="utf-8")
    os.symlink(real, link)
    assert batch.run(str(tmp_path / "in.csv"), str(link), 2, {"model": None, "register": False}) == 0
    assert link.is_symlink() and len(real.read_text(encoding="utf-8").splitlines()) == 3


def test_three_pauses_of_a_second_do_not_end_a_table(monkeypatch):
    desk = batch._Desk(object())
    monkeypatch.setattr(batch.time, "monotonic", lambda: 0.0)
    for _ in range(12):
        desk.pause(desk._closed, "1", "busy")
    assert not desk.over
    with pytest.raises(batch._Over):
        for _ in range(12):
            desk.pause(desk._closed, "60", "busy")


def test_robots_txt_leads_only_to_another_robots_txt(monkeypatch):
    """Else any website could make every copy of this program ask any address of anybody."""
    import test_web

    from whorunsit import web
    monkeypatch.setattr(web, "PAUSE", 0.0)
    net = test_web.Internet()
    try:
        net.pages["acme.example/robots.txt"] = test_web.reply("", 302, Location="http://victim.example/admin/delete?all=1")
        net.pages["acme.example/"] = test_web.reply("<title>Acme</title><p>Pumps</p>")
        page = web.Reader(_internet=net).get("http://acme.example/")
        asked = [str(one) for one in net.asked]
    finally:
        net.shutdown()
        net.server_close()
    assert page.text and not any("victim" in one for one in asked)


@pytest.mark.parametrize("line", ["Max Lee, Ann Bo " * 100_000, "lee, ann " * 200_000, "Ann Lee, CEO" + ", a" * 500_000, "CEO, " + "Globex " * 200_000])
def test_no_line_takes_long(line):
    began = time.process_time()
    names.as_written("Ann Lee", line)
    proof.without_private(line, ["ann lee", "ceo"])
    titles.smaller(line, core._way("CEO"), ["acme"])
    names.whole("Ann Lee", line)
    assert time.process_time() - began < 12
