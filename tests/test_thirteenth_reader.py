"""What a thirteenth reader found in the narrowing after the twelfth. Every person and company in here is invented. `open_`: found, and left as it is."""
import time

import pytest
from made_up import Website, cards, links

from whorunsit.find import whorunsit

open_ = pytest.mark.xfail(reason="found by the thirteenth reader and not cured", strict=True)
LONG = "We began in a garage with one pump and no idea of how many people would want one, and today we build them for half the country and still answer every letter."


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


def crew(*people, head="Our team", tag="h1"):
    return f"<{tag}>{head}</{tag}>" + "".join(f"<div><h3>{who}</h3>" + "".join(f"<p>{line}</p>" for line in lines) + "</div>" for who, *lines in people)


KIM = ("Kim Fox", "Accounts")


# 1. "A first name alone above a job keeps that job", though we have the full name. (0.1.1 and before/ had all of these right.)

@pytest.mark.parametrize("site, page, people, name", [
    ("acme.com", "team", (("Ann", "Founder & CEO", "Ann Lee is a potter from Leeds."), ("Bo", "Designer", "Bo Ray is a designer from York.")), "Ann Lee"), ("acme.com", "about", (("Ann", "Owner", "Ann Lee is a potter from Leeds."),), "Ann Lee"),
    ("acme.nl", "team", (("Anna", "Eigenaar", "Anna Bos is bloemist in Breda."), ("Jan", "Werkplaats", "Jan Smit is timmerman in Breda.")), "Anna Bos"), ("acme.com", "team", (("Ann", "Founder & CEO", "Ann Lee"), ("Bo", "Designer", "Bo Ray")), "Ann Lee")])
def test_1_her_full_name_stands_below_the_job(site, page, people, name):
    assert rules(site, **{page: crew(*people)}).name == name


@pytest.mark.parametrize("site, page, name, town, job", [
    ("acme.com", "team", "Ann Lee", "Austin", "Founder &amp; CEO"), ("acme.com", "people", "Ann Lee", "Sydney", "Managing Director"), ("acme.com", "leadership", "Ann Lee", "Charlotte", "Chief Executive Officer"), ("acme.com", "team", "Ann Lee", "Paris", "Managing Partner"),
    ("acme.fr", "equipe", "Julie Morel", "Nancy", "Gérante"), ("acme.es", "equipo", "Marta Gil", "León", "Directora general"), ("acme.es", "equipo", "Marta Gil", "Santiago", "Gerente"), ("acme.nl", "team", "Anna Bos", "Sofia", "Directeur"), ("acme.com", "team", "Annabel Lee", "Annie", "Owner")])
def test_1_a_town_or_a_nickname_between_name_and_job(site, page, name, town, job):
    assert rules(site, **{page: crew((name, town, job), ("Bo Ray", "Leeds", "Designer"))}).name == name


def test_1_the_card_before_ends_with_a_town():
    assert rules(team="<h1>Our team</h1>" + cards(("Chairman", "Bo Ray", "Paris"), ("CEO", "Ann Lee", "Austin"), ("Sales Manager", "Tim Roe", "Leeds"))).name == "Ann Lee"


def test_1_open_the_firm_is_called_clara():
    assert rules("clara.com", "<h1>Clara</h1>", about="<h1>Clara</h1><p>Founder</p><p>Ann Lee</p>").name == "Ann Lee"


# 2. The founder has handed over, and now/ names him. (0.1.1 and before/ named nobody.)

@pytest.mark.parametrize("site, page, said", [
    *(("acme.com", "about", f"Acme was founded in 2012 by Bo Ray, who handed {what} to his daughter in 2020.") for what in ("the reins", "the business", "it", "the company over")),
    *(("acme.es", "quienes_somos", f"Acme fue fundada en 2012 por Pablo Soto y {what}.") for what in ("actualmente está en manos de su hija", "actualmente la dirige su hija", "actualmente la gestionan sus hijos", "actualmente forma parte de Globex", "está dirigida en la actualidad por su hija")),
    *(("acme.nl", "over_ons", f"Acme werd in 2012 opgericht door Jan Bos en maakt deel uit van de {what}.") for what in ("Globex-groep", "Globexgroep")), ("acme.com", "about", "Acme was founded in 2012 by Bo Ray, who passed the business on to his daughter in 2020.")])
def test_2_the_founder_has_handed_over(site, page, said):
    assert not rules(site, **{page: f"<h1>Acme</h1><p>{said}</p>"})


@pytest.mark.parametrize("site, page, said", [
    ("acme.fr", "a_propos", "Fondée en 2012 par Paul Blanc, Acme fait partie de Globex."), ("acme.it", "chi_siamo", "Fondata nel 2012 da Paolo Conti, Acme fa parte di Globex."), ("acme.nl", "over_ons", "Acme werd in 2012 opgericht door Jan Bos en maakt deel uit van Globex.")])
def test_2_open_part_of_globex(site, page, said):
    assert not rules(site, **{page: f"<h1>Acme</h1><p>{said}</p>"})


# 3. One person behind both signs of a legal line. (0.1.1 had all of these right.)

@pytest.mark.parametrize("site, page, line, name", [
    ("acme.de", "impressum", "Inhaber: Karl Brandt, Ansprechpartner: Karl Brandt", "Karl Brandt"), ("acme.de", "impressum", "Geschäftsführer: Karl Brandt, Datenschutzbeauftragter: Karl Brandt", "Karl Brandt"), ("acme.de", "impressum", "Inhaber: Elektro Karl Brandt, Ansprechpartner: Karl Brandt", "Karl Brandt"),
    ("acme.fr", "mentions_legales", "Gérant : Paul Blanc, Contact : Paul Blanc", "Paul Blanc"), ("acme.fr", "mentions_legales", "Gérant : Paul Blanc, Délégué à la protection des données : Paul Blanc", "Paul Blanc"), ("acme.es", "aviso_legal", "Titular: Talleres Pablo Soto, Contacto: Pablo Soto", "Pablo Soto"),
    ("acme.it", "note_legali", "Titolare: Paolo Conti, Responsabile del trattamento dei dati: Paolo Conti", "Paolo Conti"), ("acme.nl", "colofon", "Eigenaar: Jan Bos, Contactpersoon: Jan Bos", "Jan Bos"), ("acme.com", "imprint", "Owner: Ann Lee Ceramics, Contact: Ann Lee", "Ann Lee")])
def test_3_one_person_behind_both_signs(site, page, line, name):
    assert rules(site, **{page: f"<h1>Impressum</h1><p>Acme</p><p>{line}</p>"}).name == name


# 4. A small label above the job is no name. (0.1.1 and before/ had these right.)

@pytest.mark.parametrize("site, page, label, job, name", [
    ("acme.com", "about", "Welcome", "Owner", "Ann Lee"), ("acme.com", "about", "Leeds", "Founder and owner", "Ann Lee"), ("acme.com", "about", "A few words from the", "Managing Director", "Ann Lee"), ("acme.de", "ueber_uns", "Herzlich willkommen", "Geschäftsführerin", "Mia Wolf"),
    ("acme.fr", "a_propos", "Le mot de la", "Gérante", "Julie Morel"), ("acme.es", "quienes_somos", "Carta de la", "Directora general", "Marta Gil"), ("acme.nl", "over_ons", "Een woord van de", "Directeur", "Anna Bos")])
def test_4_a_label_above_the_job(site, page, label, job, name):
    assert rules(site, **{page: f"<h1>Acme</h1><p>{label}</p><p>{job}</p><p>{LONG}</p><p>{name}</p>"}).name == name


# 5. "Director of", and below it our name with more behind it. (0.1.1 had these right.)

@pytest.mark.parametrize("site, page, title, below", [("acme.com", "team", "Director of", "Acme Pumps Ltd"), ("acme.com", "team", "Principal of", "Acme School"), ("acme.fr", "equipe", "Directrice de", "l'agence Acme")])
def test_5_our_long_name_below(site, page, title, below):
    assert rules(site, **{page: f"<h1>Team</h1><div><h3>Ann Lee</h3><p>{title}<br>{below}</p></div>" + cards(KIM)}).name == "Ann Lee"


# 6. The president is struck out, and a plain member of the same board gets the answer. (0.1.1 named the president: wrong as well.)

@pytest.mark.parametrize("other", ["Director", "Founder"])
def test_6_a_member_of_the_board_is_not_the_answer(other):
    page = "<h1>About Acme</h1>" + crew(("Ann Lee", "President"), ("Dana Cole", other), head="Board of Directors", tag="h2") + crew(("Bo Ray", "Executive Director"), KIM, head="Staff", tag="h2")
    assert rules("acme.org", about=page).name == "Bo Ray"


# 7. The governors of a school are partners elsewhere. (0.1.1 had it right.)

def test_7_a_school_and_its_governors():
    assert rules(staff=crew(("Ann Lee", "Principal"), ("Bo Ray", "Vice Principal"), head="Our staff") + crew(("Tim Roe", "Partner", "Globex Law"), ("Dana Cole", "Partner", "Initech"), head="Our governors", tag="h2")).name == "Ann Lee"


# 8. Every executive director reads all headings above him: 6,000 headings and 40 of them.

def test_8_many_headings_above_many_executive_directors():
    first, last = "Ann Bo Kim Tim Dana Max Ina Tom Eva Leo".split(), "Lee Ray Fox Roe".split()
    page = "<h1>Team</h1>" + "".join(f"<h2>Chapter {chr(65 + at % 26)}{chr(97 + at // 26 % 26)}{chr(97 + at // 676)} of the garden</h2>" for at in range(17_000)) + cards(*((f"{a} {b}", "Executive Director") for a in first for b in last))
    began = time.process_time()
    rules(team=page)
    assert time.process_time() - began < 15


# Not cured.

@pytest.mark.parametrize("line", ["CEO – Tjark Harmsen", "Founder &amp; CEO – Tjark Harmsen", "Owner – Sevda Demir"])
@open_
def test_open_a_dash_behind_an_english_job(line):
    assert rules(team=f"<h1>Team</h1><p>{line}</p><p>Office – Kim Fox</p>").name


@pytest.mark.parametrize("site, page, head, line, name", [("acme.es", "aviso_legal", "Alojamiento", "Titular: Pablo Soto", "Pablo Soto"), ("acme.fr", "mentions_legales", "Hébergement", "Propriétaire : Julie Morel", "Julie Morel"), ("acme-hosting.de", "impressum", "Hosting", "Geschäftsführer: Karl Brandt", "Karl Brandt")])
def test_open_a_house_that_lodges_people(site, page, head, line, name):
    assert rules(site, **{page: f"<h1>Impressum</h1><h2>{head}</h2><p>Acme</p><p>{line}</p>"}).name == name


@open_
def test_open_two_pieces_of_the_latin_on_a_real_crew_page():
    latin = "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua."
    assert rules(team=crew(("Ann Lee", "Founder & CEO", latin), ("Bo Ray", "Designer", latin), (*KIM, latin))).name == "Ann Lee"
