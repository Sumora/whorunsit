"""What a sixth reader found without a key: ordinary pages that the invented websites do not make. Every person and company in here is invented."""
import time

import pytest
from made_up import Website, cards, links

from whorunsit import passages
from whorunsit.find import whorunsit


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


def flat(*people, name="p"):
    """No boxes: the name as a paragraph, in bold or as a small heading, and everything else below it."""
    return "".join(f"<{name}>{who}</{name}>" + "".join(f"<p>{line}</p>" for line in more) for who, *more in people)


FOOTER = "<footer><h4>Contact</h4><p>1 Sample Street</p><p>Tel. 01234 471100</p></footer>"


@pytest.mark.parametrize("father, founded, heir, runs, site", [
    ("Heinz Huber", "Firmengründer", "Peter Huber", "Inhaber", "acme.de"), ("Antonio Ortega", "Fundador", "Javier Ortega", "Gerente", "acme.es"), ("Mario Ferri", "Fondatore", "Luca Ferri", "Titolare", "acme.it"), ("Henk Bakker", "Oprichter", "Jeroen Bakker", "Eigenaar", "acme.nl"),
    ("Göran Lund", "Grundare", "Erik Lund", "Ägare", "acme.se"), ("Jan Wilk", "Założyciel", "Marek Wilk", "Właściciel", "acme.pl"), ("Josef Kolář", "Zakladatel", "Petr Kolář", "Majitel", "acme.cz"), ("Kovács István", "Alapító", "Kovács Péter", "Tulajdonos", "acme.hu"),
    ("Νίκος Παππάς", "Ιδρυτής", "Γιώργος Παππάς", "Ιδιοκτήτης", "acme.gr")])
def test_f1_the_father_founded_it_and_the_son_runs_it(father, founded, heir, runs, site):
    assert rules(site, team="<h1>Team</h1>" + cards((father, founded), (heir, runs))).name == heir


@pytest.mark.parametrize("page", ["<table><tr><td>Ann Lee</td><td>Kim Fox</td><td>Bo Ray</td></tr><tr><td>Managing Director</td><td>Accounts</td><td>Sales</td></tr></table>",
                                  "<div><h4>Ann Lee</h4><h4>Kim Fox</h4><h4>Bo Ray</h4></div><div><p>Managing Director</p><p>Accounts</p><p>Sales</p></div>"])
def test_f2_names_in_one_row_and_jobs_in_the_next(page):
    assert rules(team="<h1>Our team</h1>" + page).name == "Ann Lee"


def test_f3_contact_details_are_nobody():
    page = "<h1>İletişim</h1><h3>İletişim Bilgileri</h3><p>Genel Müdür</p><p>Mehmet Aydın</p><p>Tel: 0212 471 11 00</p><h3>İnsan Kaynakları</h3><p>Müdür</p><p>Zeynep Kaya</p>"
    assert rules("acme.com.tr", iletisim=page).name == "Mehmet Aydın"


def test_f4_the_first_chairman_of_a_club():
    board = "".join(f"<tr><td>{job}</td><td>{name}</td></tr>" for job, name in (("1. Vorsitzender", "Peter Lee"), ("2. Vorsitzender", "Tim Ray"), ("Kassenwart", "Kim Fox"), ("Schriftführerin", "Laura Cole")))
    assert rules("tsv-acme.de", vorstand=f"<h1>Vorstand</h1><table>{board}</table>").name == "Peter Lee"


def test_f6_the_dentist_and_the_manager_of_her_practice():
    assert rules("acmedental.co.uk", team="<h1>Meet the team</h1>" + cards(("Dr Ann Lee BDS", "Principal Dentist"), ("Kim Fox", "Practice Manager"), ("Laura Cole", "Dental Nurse"))).name == "Ann Lee"


def test_f7_a_customer_under_stars():
    page = "<h1>About us</h1>" + cards(("Ann Lee", "Director"), ("Kim Fox", "Designer")) + "<div><p>★★★★★</p><p>Working with them changed our business.</p><h4>Bo Ray</h4><p>Managing Director</p></div>"
    found = rules(about=page)
    assert found.name == "Ann Lee" and not found.others


def test_f8_a_vacancy_below_the_team():
    """Not cured."""
    page = "<h1>Our team</h1>" + cards(("Ann Lee", "Founder"), ("Kim Fox", "People Partner")) + "<h2>Join us</h2><h3>Chief Executive Officer</h3><p>Apply to Kim Fox by 31 January</p>"
    assert rules(team=page).name in ("Ann Lee", "")


def test_f9_the_managing_director_of_a_partner():
    page = "<h1>Über uns</h1><p>Zimmerei in dritter Generation.</p><h2>Wir empfehlen</h2><p>Dachdeckerei Ray</p><p>Geschäftsführer: Bo Ray</p>"
    assert rules("zimmerei-acme.de", ueber_uns=page, impressum="<h1>Impressum</h1><p>Zimmerei Acme GmbH</p><p>Vertreten durch: Ann Lee</p>").name == "Ann Lee"


def test_f10_a_sentence_of_a_legal_page_names_him():
    page = "<h1>Impressum</h1><p>Acme GmbH</p><p>Geschäftsführer der Acme GmbH ist Herr Peter Lee.</p><p>Ansprechpartner</p><p>Tim Ray</p>"
    assert rules("acme.de", impressum=page).name == "Peter Lee"


@pytest.mark.parametrize("page", ["<h2>Globex " + "AG " * 60_000 + "</h2><p>Ann Lee</p><p>CEO</p>",
                                  "".join(f"<h3>Globex{at} Ltd</h3>" for at in range(17_000)) + "".join(f"<h3>Globex{at} Ltd</h3><p>Ann Lee{'abcdefghij'[at % 10]}{'abcdefghij'[at // 10 % 10]}{'abc'[at // 100]}</p><p>CEO</p>" for at in range(300))])
def test_f11_f12_no_heading_costs_more_than_a_few_seconds(page):
    began = time.process_time()
    rules(team=page)
    assert time.process_time() - began < 25


@pytest.mark.xfail(strict=True, reason="a gap we know: praise without a sign that it is praise, and a company without a legal form")
@pytest.mark.parametrize("card", ["<h4>Bo Ray</h4><p>CEO</p><p>Globex</p>", "<h4>Bo Ray</h4><p>Globex</p><p>CEO</p>", "<p>Bo Ray, CEO</p><p>Globex</p>"])
def test_f13_a_customer_with_the_bare_name_of_his_company(card):
    page = "<h1>About us</h1>" + cards(("Ann Lee", "Owner"), ("Kim Fox", "Designer")) + f"<div><p>Working with them changed our business.</p>{card}</div>"
    assert rules(about=page).name == "Ann Lee"


@pytest.mark.parametrize("head", ["Kind words", "Feedback", "Stimmen", "Was andere über uns sagen", "Kundenfeedback", "Ils nous recommandent", "Lo que dicen de nosotros", "Parlano di noi", "Kundomdömen", "Referenser", "Referanser", "Referencer", "Řekli o nás", "Rólunk mondták", "Ce spun clienții",
                                  "Нам доверяют", "Müşteri Yorumları", "客户评价"])
def test_f14_headings_over_customers(head):
    assert passages.is_of_others(head)


@pytest.mark.parametrize("name", ["p", "h4"])
@pytest.mark.parametrize("site, chief, title, other, job", [("acme.lt", "Tomas Petrauskas", "Direktorius", "Rasa Jonaitienė", "Buhalterija"), ("acme.lt", "Tomas Petrauskas", "Savininkas", "Rasa Jonaitienė", "Buhalterija"),
                                                            ("acme.lv", "Jānis Ozols", "Valdes loceklis", "Ilze Kalniņa", "Grāmatvedība"), ("acme.hu", "Kovács Péter", "Tulajdonos", "Szabó Anna", "Iroda")])
def test_f16_a_title_that_ends_in_s_is_one_person(name, site, chief, title, other, job):
    found = rules(site, team="<h1>Team</h1>" + flat((chief, title), (other, job), name=name))
    assert found.name == chief and not found.others


@pytest.mark.parametrize("site, title, place", [("acme.fr", "Gérant", "Agence de Lyon"), ("acme.de", "Inhaber", "Praxis Essen"), ("acme.it", "Titolare", "Studio di Milano"), ("acme.com", "Owner", "Leeds Studio")])
@pytest.mark.parametrize("turned", [0, 1])
def test_f17_a_place_of_work_that_two_share(site, title, place, turned):
    crew = [((title, "Ann Lee") if turned else ("Ann Lee", title)) + (place,), (("Office", "Kim Fox") if turned else ("Kim Fox", "Office")) + (place,)]
    assert rules(site, team="<h1>Team</h1>" + cards(*crew)).name == "Ann Lee"


@pytest.mark.parametrize("line", ["Contact for all customer enquiries", "Golf Club member and keen cook", "Sales and customer service", "Volunteer at the local hospital", "Three kids, two cats, one startup", "Zuständig für Hotel und Restaurant", "Ansprechpartner für Agentur und Presse",
                                  "Au service de chaque client", "Atención al cliente", "Ansvar for hotel og restaurant"])
def test_f18_a_third_line_that_is_no_company(line):
    assert rules(team="<h1>Team</h1>" + cards(("Ann Lee", "Owner", line), ("Kim Fox", "Office", "Read more"))).name == "Ann Lee"


def test_f19_a_mail_address_between_name_and_job():
    crew = flat(("Bo Ray", "bo@acme.no", "Prosjektleder"), ("Ann Lee", "ann@acme.no", "Daglig leder"), ("Kim Fox", "kim@acme.no", "Regnskap"))
    assert rules("acme.no", ansatte="<h1>Ansatte</h1>" + crew).name == "Ann Lee"


def test_f20_jobs_above_names_and_a_footer():
    crew = "".join(f"<dt>{job}</dt><dd>{name}</dd>" for job, name in (("Workshop", "Bo Ray"), ("Customer Service", "Tim Roe"), ("Managing Director", "Ann Lee")))
    assert rules(team=f"<h1>Our team</h1><dl>{crew}</dl>" + FOOTER).name == "Ann Lee"


@pytest.mark.parametrize("site, head, title", [("acme.de", "Inhaber und Mitarbeiter", "Geschäftsführer"), ("acme.com", "Owners & Staff", "Managing Director"), ("acme.com", "Directors and Staff", "Managing Director"), ("acme.fr", "Direction et équipe", "Gérant"), ("acme.nl", "Eigenaar en medewerkers", "Eigenaar"),
                                               ("acme.pl", "Właściciele i pracownicy", "Właściciel"), ("acme.it", "Titolari e collaboratori", "Titolare"), ("acme.com.tr", "Yönetim Kadrosu", "Kurucu Ortak")])
def test_f22_a_heading_with_the_word_for_a_chief(site, head, title):
    assert rules(site, team=f"<h1>{head}</h1>" + flat(("Ann Lee", title), ("Kim Fox", "Office"), ("Bo Ray", "Workshop"))).name == "Ann Lee"


@pytest.mark.parametrize("site, title, other", [("acme.dk", "Direktør", "Bogholderi Bo Ray"), ("acme.nl", "Directeur", "Kantoor Bo Ray"), ("acme.com", "Director", "Bo Ray"), ("acme.fr", "Directeur", "Bo Ray"), ("acme.de", "Direktor", "Bo Ray")])
def test_f23_a_plain_director_before_the_name(site, title, other):
    assert rules(site, team=f"<h1>Team</h1><p>{title} Ann Lee</p><p>Tel. 47 11 10 12</p><p>{other}</p><p>Tel. 47 11 10 13</p>").name == "Ann Lee"


# What the hardest reader of the texts saw on well-known websites.

def test_a_product_owner_owns_nothing():
    """A computer paper had two of them in its imprint, and a paper with three art directors had as many directors."""
    page = "<h1>Impressum</h1><p>Acme GmbH</p><p>Geschäftsführerin: Ann Lee</p><h3>IT-Team</h3><p>Product Owner</p><p>Bo Ray</p><p>Kim Fox</p><p>Art Director: Tim Roe</p><p>Task Owner: Dana Cole</p>"
    found = rules("acme.de", impressum=page)
    assert found.name == "Ann Lee" and not found.others
    assert not rules("acme.de", impressum="<h1>Impressum</h1><p>Acme</p><p>Product Owner: Bo Ray</p>")
    assert rules("acme.de", impressum="<h1>Imprint</h1><p>Acme</p><p>Sole Owner: Ann Lee</p>").name == rules("acme.de", impressum="<h1>Imprint</h1><p>Acme</p><p>Hotel Owner: Ann Lee</p>").name == "Ann Lee"


def test_directors_of_a_part_on_a_legal_page():
    page = "<h1>Mentions légales</h1><p>Acme SAS</p><p>Directeur technique : Bo Ray</p><p>Directeur des systèmes d’information : Kim Fox</p><p>Directrice de la publication : Ann Lee</p>"
    found = rules("acme.fr", mentions_legales=page)
    assert (found.name, found.job) == ("Ann Lee", "Directrice de la publication") and not found.others


def test_the_head_of_a_table_is_no_title():
    table = "<table><tr><th>Area</th><th>Owner</th></tr><tr><td>People ops</td><td>Access and permissions</td><td>Kim Fox</td></tr></table>"
    for chores in (table, "<p>Owner</p><p>People ops</p><p>Access and permissions</p><p>Kim Fox</p><p>Onboarding</p><p>Laptops and keys</p><p>Tim Roe</p>"):
        found = rules(team="<h1>Team</h1>" + cards(("Ann Lee", "CEO"), ("Bo Ray", "Sales Manager")) + chores)
        assert found.name == "Ann Lee" and not found.others


@pytest.mark.parametrize("line", ["Inhaberin: Ann Lee Rosenweg 12 12345 Musterstadt", "Inhaberin: Ann Lee Elgendorfer Str. 57, 56410 Musterstadt", "Inhaberin: Ann Lee Am Markt 3", "Owner: Ann Lee 12 Main Street"])
def test_her_street_is_no_part_of_her_name(line):
    assert rules("acme.de", impressum=f"<h1>Impressum</h1><p>Acme</p><p>{line}</p>").name == "Ann Lee"


def test_a_street_that_begins_with_its_own_word():
    assert rules("acme.it", note_legali="<h1>Note legali</h1><p>Acme</p><p>Titolare: Ann Lee Via Roma 12</p>").name in ("Ann Lee", "")


def test_a_long_name_stays_whole():
    for name in ("Ann Marie Lee", "Anna van der Berg", "Maria José García López"):
        assert rules("acme.de", impressum=f"<h1>Impressum</h1><p>Acme</p><p>Inhaberin: {name}, Rosenweg 12</p>").name == name


@pytest.mark.parametrize("title", ["Chairman of the Board of Management", "Chair of the Executive Board", "Chairwoman of the management board", "Présidente du directoire"])
def test_the_chair_of_the_management_is_the_chief(title):
    """At a large German maker of car parts the "General partner" of the trust that holds its shares was named."""
    found = rules(team="<h1>Management</h1>" + cards(("Bo Ray", "General partner"), ("Ann Lee", title), ("Kim Fox", "Chief Financial Officer")))
    assert found.name == "Ann Lee"
    assert not rules(team="<h1>Team</h1>" + cards(("Ann Lee", "Chairman of the Board"), ("Bo Ray", "Accountant"), ("Kim Fox", "Baker")))


@pytest.mark.parametrize("life", ["Harvard Business School", "MBA, London Business School", "University of Oxford", "Former consultant at Globex Ltd", "Museum fan and hobby cook", "Hotel and restaurant lover", "Golf Club member"])
def test_a_line_of_her_life_that_names_a_house(life):
    assert rules(team="<h1>Our Team</h1>" + cards(("Ann Lee", "CEO", life), ("Bo Ray", "COO", "Runs the day."))).name == "Ann Lee"


def test_a_company_that_answers_for_the_website_is_nobody():
    page = "<h1>Mentions légales</h1><p>Site édité par : Compagnie Générale de Santé</p><p>Directeur de la publication : Ann Lee</p>"
    found = rules("acme.fr", mentions_legales=page)
    assert found.name == "Ann Lee" and not found.others
