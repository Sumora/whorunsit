"""What a third reader found in the cures of the second reader's findings, before 0.1.1 was out. Every person, company and page is invented."""
import csv
import os
import re
import subprocess
import sys
import time

import pytest
from made_up import Says, Website, cards, links, rows

from whorunsit import ask, batch, core, find, gone, names, registers, removed
from whorunsit.core import Proof
from whorunsit.find import Answer, whorunsit
from whorunsit.words import fold

DANA, KIM = ("Dana Cole", "Head of Sales"), ("Kim Fox", "Office Manager")


class Honest(Says):
    """The excerpt that holds the name and the job."""

    def ask(self, system, user):
        if system in (ask.LAST, ask.DOUBT):
            return super().ask(system, user)
        some = [fold(row) for row in user.splitlines() if re.match(r"\d+ \(", row)]
        return "\n".join(f"{next((at for at, row in enumerate(some, 1) if fold(name.split()[0]) in row and fold(job) in row), 1)};{name};{job};{kind}" for name, job, kind in self.picks)


def answer(*picks, model=True, doubts="YES;THIS;TOP;YES;NO;95", register=False, site="acme.com", company=None, front="", title="Acme", **pages):
    web = Website(front + links(*pages), at=f"https://{site}/", title=title, **pages)
    return whorunsit(site, company, reader=web, model=Honest(*picks, doubts=doubts) if model else None, register=register)


# HIGH. Wrong and "sure".

@pytest.mark.parametrize("title", ["President, North America", "CEO of Globex", "Product Owner", "Regional President", "Speechwriter for the CEO", "President of the Works Council", "Managing Director Sales"])
def test_the_smaller_job_copied_word_for_word(title):
    """"President, North America", "CEO of Globex" and "Product Owner" are no more than "likely", says the CHANGELOG. The guard asks only about a title that the model has cut."""
    assert answer(("Ann Lee", title, "TOP"), team=cards(("Ann Lee", title), DANA)).level == "likely"


@pytest.mark.parametrize("line", [
    "CEO – Bo Ray, CFO – Ann Lee", "CEO Bo Ray, Ann Lee (CFO)", "CEO: Bo Ray, Ann Lee (CFO), Dana Cole", "Ann Lee runs the office. Bo Ray is CEO of Acme.",             # "likely" or nobody before the last cures
    "Bo Ray is CEO of Acme. Ann Lee runs the office.", "Ann Lee runs the office, and Bo Ray is the CEO.", "Bo Ray, who is CEO, and Ann Lee, who runs the office, are twins.",
    "Our CEO, Bo Ray, and Ann Lee from the office are here for you.", "CEO Bo Ray and Ann Lee opened the new hall.", "Bo Ray CEO Ann Lee CFO"])
def test_the_job_of_somebody_else_in_the_same_line(line):
    """"in the same line or in the same sentence, the answer is no more than "likely\""""
    assert answer(("Ann Lee", "CEO", "TOP"), about=f"<p>{line}</p>").level != "sure"


@pytest.mark.parametrize("label", ["Inhaltlich verantwortlich gemäß § 18 MStV", "Prokuristin"])
def test_a_label_between_two_names_on_a_legal_page(label):
    page = f"<p>Geschäftsführer: Bo Ray</p><p>{label}</p><p>Ann Lee</p>"
    assert answer(("Ann Lee", "Geschäftsführer", "TOP"), site="acme.de", impressum=page).level != "sure"
    assert answer(("Ann Lee", "Geschäftsführer", "TOP"), site="acme.de", impressum="<p>Geschäftsführer: Bo Ray</p><p>Ann Lee</p>").level == "sure"


def test_her_colleague_is_the_chief():
    team = cards(("Ann Lee", "Office Manager", "Ann works with our CEO Bo Ray."), ("Bo Ray", "Chief Executive Officer"))
    assert answer(("Ann Lee", "CEO", "TOP"), team=team).level != "sure"


def _register(monkeypatch, called):
    monkeypatch.setattr(registers, "fetch", lambda address: {"rollegrupper": [{"roller": [{"type": {"kode": "DAGL"}, "person": {"navn": {"fornavn": "Ann", "etternavn": "Lee"}}}]}]} if address.endswith("/roller") else {"navn": called})


@pytest.mark.parametrize("line", ["Kunde: Globex AS, org.nr. 974 760 673", "Reference: Globex AS, org.nr. 974 760 673, has bought 40 pumps.", "Databehandler: Globex AS, org.nr. 974 760 673", "Payments are handled by Globex AS, org.nr. 974 760 673.",
                                  "Nettside: Globex AS, org.nr. 974 760 673", "Reklamebyrå: Globex AS, org.nr. 974 760 673", "Driftes av Globex AS, org.nr. 974 760 673", "Theme © Globex AS, org.nr. 974 760 673", "Foto: © Globex AS, org.nr. 974 760 673",
                                  "Acme er en del av Globex AS, org.nr. 974 760 673"])
def test_the_number_of_somebody_else(monkeypatch, line):
    """any line with any number is "its own footer": the chief of a customer, of the web agency and of the data processor is "sure\""""
    _register(monkeypatch, "GLOBEX AS")
    assert answer(register=True, site="acme.no", front=f"<p>We make pumps.</p><p>{line}</p>", team="<p>Welcome</p>").level == "likely"


# HIGH. Right, and taken away.

@pytest.mark.parametrize("footer", ["Nordic Pumps AS<br>Org.nr. 974 760 673", "Nordic Pumps AS<br>Storgata 1<br>0155 Oslo<br>Org.nr. 974 760 673", "© 2026 Nordic Pumps AS · Org.nr. 974 760 673 · Laget av Globex",
                                    "Webdesign: Globex</p><p>© 2026 Nordic Pumps AS · Org.nr. 974 760 673"])
def test_its_own_number(monkeypatch, footer):
    """the commonest footer: the name in one line, and the number in the next"""
    _register(monkeypatch, "NORDIC PUMPS AS")
    found = answer(register=True, site="acme.no", front=f"<p>We make pumps.</p><p>{footer}</p>", team="<p>Welcome</p>")
    assert (found.name, found.level) == ("Ann Lee", "sure")


@pytest.mark.parametrize("card", ["<img src='a.jpg' alt='Ann Lee Headshot'><h3>Ann Lee</h3>", "<img src='a.jpg' alt='Ann Lee Portrait'><h3>Ann Lee</h3>", "<img src='a.jpg' alt='Ann Lee Bo Ray'><h3>Ann Lee</h3>", "<h3>Ann Schmidt <span>Berlin</span></h3>", "<h3>Ann Schmidt MRCVS</h3>"])
def test_what_stands_behind_a_name_is_no_part_of_it(card):
    """the right name of the model is replaced by "Ann Lee Headshot", "sure\""""
    name = "Ann Schmidt" if "Schmidt" in card else "Ann Lee"
    assert answer((name, "CEO", "TOP"), team=f"<div>{card}<p>CEO</p></div>" + cards(DANA)).name == name
    assert names.whole("Juan Carlos", "Juan Carlos López") == "Juan Carlos López"


@pytest.mark.parametrize("title, job", [("Inhaber der Praxis", "Inhaber"), ("Inhaberin des Studios", "Inhaberin"), ("Propriétaire de l'hôtel", "Propriétaire"), ("Propietario del Hotel", "Propietario"), ("Titolare della Farmacia", "Titolare"), ("Geschäftsführer der Unternehmensgruppe", "Geschäftsführer"),
                                        ("CEO, Certified Financial Planner", "CEO"), ("Managing Director, Gas Safe Engineer", "Managing Director"), ("CEO, Best-Selling Author", "CEO"), ("CEO, Navy Veteran", "CEO"), ("Owner, Licensed Esthetician", "Owner"),
                                        ("President, Springfield, Illinois", "President"), ("President, Springfield IL", "President"), ("Owner, Portland, Maine", "Owner")])
def test_the_house_itself_a_trade_and_a_town_make_nobody_smaller(title, job):
    """all "sure" in 0.1.0; now they are taken for the names of other companies"""
    assert answer(("Ann Lee", job, "TOP"), team=cards(("Ann Lee", title), DANA)).level == "sure"


# HIGH. Somebody who asked not to be named.

@pytest.mark.parametrize("line", ["Bo Ray, Managing Director, took over Ann Lee's company in 2016.", "Bo Ray, Managing Director, Ann Lees Bruder"])
def test_the_name_with_an_s(monkeypatch, line):
    monkeypatch.setattr(removed, "_fingerprints", lambda: {removed.fingerprint("Ann Lee", "acme.com")})
    found = answer(("Bo Ray", "Managing Director", "TOP"), team=f"<p>{line}</p>", title="Ann Lee's Flowers")
    assert found.name == "Bo Ray" and "Lee" not in str(found)


# HIGH. A page that hurts.

def test_one_page_with_many_people_and_links():
    """38 founders with 21 addresses each and 18,000 short lines: 95 seconds, ten before the last cures"""
    last = [f"Lee{chr(97 + i % 26)}{chr(97 + i // 26)}" for i in range(12)]
    page = ("".join(f"<div><h3>Ann {one}</h3><p>Founder</p></div>" for one in last) + "".join(f"<p><a href='https://www.linkedin.com/in/ann-{one.lower()}-q{n}'>in</a></p>" for one in last for n in range(10, 31))
            + "".join(f"<p>pumps valves {n} and more of them a b c d e f g</p>" for n in range(18000)) + "".join(f"<p>ann {one.lower()} {' '.join(f'q{n}' for n in range(at, at + 11))}</p>" for one in last for at in (10, 21)))
    spent, real = [0.0], core.profile

    def profile(*some):
        began = time.process_time()
        try:
            return real(*some)
        finally:
            spent[0] += time.process_time() - began
    core.profile = profile
    try:
        assert answer(model=False, team=page).name.startswith("Ann Lee")
    finally:
        core.profile = real
    assert spent[0] < 8


# MEDIUM.

@pytest.mark.parametrize("sign", [" · ", "; ", " | ", " - ", " sowie ", " u. ", " a ", " és "])
def test_the_second_of_a_row(sign):
    """"Geschäftsführer: Bo Ray · Ann Lee": the job is hers as well"""
    assert answer(("Ann Lee", "Geschäftsführer", "TOP"), site="acme.de", impressum=f"<p>Geschäftsführer: Bo Ray{sign}Ann Lee</p>").level == "sure"


@pytest.mark.parametrize("line, job, never", [("Ann Lee, Rosenweg 12, 12345 Musterstadt, Inhaberin", "Inhaberin", "Rosenweg"), ("Inhaberin: Ann Lee Rosenweg 12", "Inhaberin", "12"), ("CEO Ann Lee 12 Rose Street Boston", "CEO", "Street"), ("Ann Lee, 45, a widow, is the CEO of Acme.", "CEO", "widow"),
                                              ("Ann Lee is CEO and a proud mom of two.", "CEO", "mom"), ("Nach dem Krebs kam Ann Lee zurück und ist heute Inhaberin", "Inhaberin", "Krebs"), ("Inhaberin: Ann Lee ist verheiratet und hat zwei Kinder", "Inhaberin", "verheiratet"),
                                              ("Ann Lee, CEO, *1970", "CEO", "1970")])
def test_a_private_fact_in_the_middle_of_the_proof(line, job, never):
    """PRIVACY.md: private addresses and birth dates are never shown"""
    words = answer(("Ann Lee", job, "TOP"), about=f"<p>{line}</p>").pages[0].words
    assert never not in words and "Ann Lee" in words and job in words


def test_words_that_do_not_stand_beside_each_other():
    """"Ann Lee | CEO" stands nowhere on this page"""
    assert "Ann Lee | CEO" not in answer(("Ann Lee", "CEO", "TOP"), team=rows(("Ann Lee", "Office Manager"), ("Bo Ray", "CEO"))).pages[0].words


def test_the_address_of_jose_maria_on_a_page_without_boxes():
    team = "<h3>María García</h3><p>CEO</p><h3>José María García</h3><p>CFO</p><a href='https://www.linkedin.com/in/jose-maria-garcia'>LinkedIn</a>"
    assert answer(("María García", "CEO", "TOP"), team=team).profile == ""


@pytest.mark.parametrize("table", ["acme.com,,Norway\nacme.com,,France\nacme.com,Globex,Spain\n", "acme.com,Acme,Norway\nacme.com,,France\n"])
def test_the_french_chief_in_the_norwegian_row(monkeypatch, tmp_path, table):
    broken = [True]

    def ask_one(website, company, *, country="", **_):
        return Answer(website, company or "Acme", why="the model gave no answer") if country == "Norway" and broken[0] else Answer(website, company or "Acme", name=f"Ann {country}", job="CEO", level="sure")
    monkeypatch.setattr(batch, "whorunsit", ask_one)
    (tmp_path / "in.csv").write_text("website,company,country\n" + table, encoding="utf-8")
    for broken[0] in (True, False):
        batch.run(str(tmp_path / "in.csv"), str(tmp_path / "out.csv"), 2, {"model": None, "register": False})
    assert [row[2] for row in csv.reader((tmp_path / "out.csv").read_text(encoding="utf-8").splitlines())][1:3] == ["Ann Norway", "Ann France"]


@pytest.mark.skipif(not os.path.islink("/dev/stdout"), reason="no such link here")
def test_the_table_goes_into_a_pipe(tmp_path):
    """--out /dev/stdout | gzip"""
    (tmp_path / "in.csv").write_text("website\nacme.com\n", encoding="utf-8")
    program = ("import sys; from whorunsit import batch; from whorunsit.find import Answer; batch.whorunsit = lambda website, company, **_: Answer(website, name='Ann Lee'); "
               "sys.exit(batch.run(sys.argv[1], '/dev/stdout', 1, {'model': None, 'register': False}))")
    done = subprocess.run([sys.executable, "-c", program, str(tmp_path / "in.csv")], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": os.path.dirname(os.path.dirname(batch.__file__))}, check=False)
    assert "Ann Lee" in done.stdout


@pytest.mark.parametrize("title, job", [("Geschäftsführer (stellv. Obermeister)", "Geschäftsführer"), ("Geschäftsführer - stellv. Obermeister", "Geschäftsführer"), ("CEO (Assistant: Bo Ray)", "CEO"), ("CEO, Former Teacher", "CEO")])
def test_the_chief_with_a_second_post_in_brackets(title, job):
    """nobody; "sure" in 0.1.0"""
    assert answer(("Ann Lee", job, "TOP"), team=cards(("Ann Lee", title), DANA)).name == "Ann Lee"


@pytest.mark.parametrize("title, job", [("Founder, CEO 2012-2019", "CEO"), ("Assisterende daglig leder", "daglig leder"), ("Wife of the owner", "owner"), ("Driver of the CEO", "CEO")])
def test_a_job_that_is_not_hers(title, job):
    assert answer(("Ann Lee", job, "TOP"), team=cards(("Ann Lee", title), DANA)).level != "sure"


@pytest.mark.parametrize("above, job", [("Avdelning Syd", "VD"), ("Homeowners first", "Owner"), ("Cutting edge", "DG")])
def test_the_job_is_a_whole_word(above, job):
    """shown as "vd", out of "Avdelning\""""
    assert answer(("Ann Lee", job, "TOP"), team=f"<div><p>{above}</p><h3>Ann Lee</h3><p>{job}</p></div>" + cards(DANA)).job == job


def test_one_job_between_two_names_without_a_model():
    """0.1.0 and the version before the last cures named Ann Lee; nobody would be right as well"""
    assert answer(model=False, team=rows(("Contact us", "Ann Lee"), ("Managing Director", "Bo Ray"))).name != "Bo Ray"


def test_a_box_with_a_job_and_a_telephone_number():
    team = "".join(f"<h3>{name}</h3><div><p>{job}</p><p>Tel. 0201 4711{at}</p></div>" for at, (name, job) in enumerate((("Ann Lee", "Managing Director"), DANA)))
    assert answer(model=False, team=team).name == "Ann Lee"


@pytest.mark.parametrize("title, job", [("CEO of Globex Ltd", "CEO"), ("CEO, Globex Inc.", "CEO"), ("Geschäftsführer der Globex GmbH", "Geschäftsführer"), ("Gérant de Globex SARL", "Gérant"), ("Daglig leder i Globex AS", "Daglig leder")])
def test_another_company_with_its_legal_form(title, job):
    """HIGH. "CEO of Globex" is likely and "CEO of Globex Ltd" is "sure": the title itself is a line with a legal form, and so Globex counts as our own name"""
    assert answer(("Ann Lee", job, "TOP"), team=cards(("Ann Lee", title), DANA)).level == "likely"


@pytest.mark.parametrize("front, title", [("<p>Our customers: Globex Ltd, Initech Inc.</p>", "Acme"), ("<footer>© 2026 Acme Ltd. Website by Globex Ltd</footer>", "Acme"), ("", "Acme - a Globex company")])
def test_a_company_that_is_only_mentioned(front, title):
    assert answer(("Ann Lee", "CEO", "TOP"), front=front, title=title, team=cards(("Ann Lee", "CEO of Globex"), DANA)).level == "likely"


# Found when all of it was run over the kept pages of 2,519 companies.

@pytest.mark.parametrize("title", ["President of the Management Board of Acme", "President of the Executive Board", "Administrateur délégué — ventes et marketing", "Managing Director - Sales & Marketing"])
def test_a_whole_title_that_is_the_chief(title):
    assert answer(("Ann Lee", title, "TOP"), team=cards(("Ann Lee", title), DANA)).level == "sure"


def test_a_name_of_six_words():
    name = "Ana María de la Cruz López"
    assert answer((name, "CEO", "TOP"), team=cards((name, "CEO"), DANA)).name == name


@pytest.mark.parametrize("line, has_gone", [("Ann Lee war von 2012 bis 2019 Geschäftsführerin.", True), ("Ann Lee war von 2012 bis 2019 Geschäftsführerin der Acme GmbH.", True), ("Ann Lee war von 2012 bis 2019 Geschäftsführerin der Globex GmbH.", False),
                                            ("Ann Lee war von 2012 bis 2019 im Vertrieb und ist heute Geschäftsführerin.", False)])
def test_the_job_behind_the_years(line, has_gone):
    assert gone.has_gone("Ann Lee", [[line]], ["acme"]) is has_gone


@pytest.mark.parametrize("address", ["/team/annlee", "/team/annlee.html", "/people/ann_lee"])
def test_a_name_in_one_word_of_an_address(monkeypatch, address):
    monkeypatch.setattr(removed, "_fingerprints", lambda: {removed.fingerprint("Ann Lee", "acme.com")})
    assert find._quiet(Proof(f"https://acme.com{address}", "Bo Ray | CEO"), lambda text: find._speaks_of_one(text, {"acme.com"})) == Proof("https://acme.com/", "Bo Ray | CEO")
