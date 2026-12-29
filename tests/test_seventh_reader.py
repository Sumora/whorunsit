"""What a seventh reader found without a key: the cures of the sixth took somebody away, or named somebody else. Every person and company in here is invented."""
import time

import pytest
from made_up import Website, links

from whorunsit.find import whorunsit


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


def el(*lines, name="h3"):
    return f"<div><{name}>{lines[0]}</{name}>" + "".join(f"<p>{line}</p>" for line in lines[1:]) + "</div>"


def flat(*lines):
    return "".join(f"<p>{line}</p>" for line in lines)


def grid(*rows):
    return "<table>" + "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows) + "</table>"


@pytest.mark.parametrize("site, page, founder, praise, owner, shop", [("acme.com", "about", "Founder", "Working with them changed our business.", "Owner", "Bella Pizza"), ("acme.de", "ueber_uns", "Gründer", "Schnell, sauber und freundlich gearbeitet.", "Inhaber", "Bäckerei Keller"),
                                                                      ("acme.fr", "a_propos", "Fondateur", "Une équipe sérieuse et à l'écoute, je recommande.", "Propriétaire", "Le Petit Bistrot"), ("acme.es", "sobre_nosotros", "Fundadora", "Muy buen trato y trabajo bien hecho.", "Propietario", "Bar La Esquina"),
                                                                      ("acme.nl", "over_ons", "Oprichter", "Snel geholpen en netjes gewerkt.", "Eigenaar", "Bakkerij Kuiper"), ("acme.com", "team", "Founder", "Working with them changed our business.", "Owner", "Bella Pizza")])
def test_g1_a_customer_who_owns_a_shop_does_not_run_ours(site, page, founder, praise, owner, shop):
    body = f"<h1>{'Our team' if page == 'team' else 'Acme'}</h1>" + el("Ann Lee", founder) + el("Kim Fox", "Design") + f"<div><p>{praise}</p><h4>Bo Ray</h4><p>{owner}</p><p>{shop}</p></div>"
    assert rules(site, **{page: body}).name == "Ann Lee"


def test_g2_a_franchisee_does_not_run_the_chain():
    page = "<h1>About Acme Gym</h1>" + el("Ann Lee", "Founder") + "<h2>Our locations</h2>" + el("Bo Ray", "Owner", "Dallas") + el("Kim Fox", "Owner", "Austin") + el("Tim Roe", "Owner", "Houston")
    assert rules(about=page).name == "Ann Lee"


@pytest.mark.parametrize("site, page, founder, partner", [("acme.se", "om_oss", "Grundare", "Delägare"), ("acme.no", "om_oss", "Gründer", "Medeier"), ("acme.dk", "om_os", "Stifter", "Medejer"), ("acme.com", "team", "Founder", "Co-Owner"), ("acme.cz", "o_nas", "Zakladatel", "Spolumajitelka"),
                                                          ("acme.pl", "o_nas", "Założyciel", "Współwłaścicielka"), ("acme.de", "team", "Gründer", "Mitinhaberin")])
def test_g3_a_partner_beside_the_founder(site, page, founder, partner):
    assert rules(site, **{page: "<h1>Team</h1>" + el("Erik Lund", founder) + el("Karin Ek", partner) + el("Lars Holm", "Office")}).name == "Erik Lund"


@pytest.mark.parametrize("site, founder, junior", [("acme.de", "Firmengründer", "Juniorchef"), ("acme.de", "Gründer", "Betriebsleiter"), ("acme.com", "Founder", "General Manager"), ("acme.com.tr", "Kurucu", "Müdür")])
def test_g4_the_father_who_still_runs_it(site, founder, junior):
    page = "ekibimiz" if site.endswith("tr") else "team"
    assert rules(site, **{page: "<h1>Team</h1>" + el("Heinz Huber", founder) + el("Peter Huber", junior) + el("Maria Huber", "Büro")}).name == "Heinz Huber"


@pytest.mark.parametrize("founder, director", [("Maria Lopez", "Maria Webb"), ("Ann de Boer", "Tom de Vries"), ("Carmen de la Fuente", "Luis de la Torre")])
def test_g5_a_first_name_and_a_particle_are_no_surname(founder, director):
    assert rules(team="<h1>Our team</h1>" + el(founder, "Founder") + el(director, "Director") + el("Kim Fox", "Accounts")).name == founder


@pytest.mark.parametrize("law", [("Acme GmbH", "Umsetzung und Hosting", "Globex Media GmbH", "Geschäftsführer: Bo Ray"), ("Betreiber dieser Website: Globex Franchise GmbH", "Geschäftsführer: Bo Ray"), ("Acme GmbH", "Geschäftsführer: Heinz Lee")])
def test_g6_the_imprint_of_somebody_else_or_of_yesterday(law):
    team = "<h1>Team</h1>" + el("Ann Lee", "Geschäftsführerin") + el("Mia Wolf", "Büro")
    assert rules("acme.de", team=team, impressum="<h1>Impressum</h1>" + flat(*law)).name == "Ann Lee"


@pytest.mark.parametrize("site, page, body", [
    ("hotel-acme.de", "ueber_uns", "<h1>Hotel Acme</h1><p>★★★★</p><h2>Ihre Gastgeberin</h2>" + el("Ann Lee", "Inhaberin") + el("Bo Ray", "Küchenchef")), ("acme.com", "about", "<h1>Acme Hotel</h1><p>★★★★</p><p>Ann Lee</p><p>Owner</p><p>We look forward to your visit.</p>"),
    ("acme.com", "about", "<h1>About us</h1><h2>What clients say</h2><p>Tom Cole</p><p>★★★★★</p><p>Great job, quick and tidy work.</p><h2>Our team</h2>" + el("Ann Lee", "Owner") + el("Kim Fox", "Stylist")),
    ("acme.com", "team", "<h1>Our team</h1>" + el("Kim Fox", "Stylist", "★★★★★ 4.9") + el("Ann Lee", "Owner", "★★★★★ 5.0"))])
def test_g7_stars_of_a_hotel_and_of_a_stylist(site, page, body):
    assert rules(site, **{page: body}).name == "Ann Lee"


@pytest.mark.parametrize("site, opening, title", [("acme.com", "Your contacts", "Managing Director"), ("acme.de", "Wir sind für Sie da", "Inhaberin"), ("acme.fr", "Toute l'équipe", "Gérante")])
def test_g8_a_line_between_the_heading_and_the_first_name(site, opening, title):
    assert rules(site, team="<h1>Team</h1>" + flat(opening, "Ann Lee", title, "Kim Fox", "Accounts", "Bo Ray")).name == "Ann Lee"


@pytest.mark.parametrize("jobs", [("Managing Director<br>Tel. 01234 471101", "Accounts<br>Tel. 01234 471102", "Sales<br>Tel. 01234 471103"), ("Managing Director<br>Joiner", "Accounts", "Sales"), ("Owner", "Senior Stylist", "Front Desk")])
def test_g9_more_than_the_job_in_the_row_below_the_names(jobs):
    """Wrong in 0.1.0 as well; the changelog says that it is cured."""
    assert rules(team="<h1>Our team</h1>" + grid(("Ann Lee", "Kim Fox", "Bo Ray"), jobs)).name == "Ann Lee"


@pytest.mark.parametrize("jobs", [("Managing Director", "", "Sales"), ("", "Managing Director", "Sales")])
def test_g9_a_row_with_a_job_missing(jobs):
    """Nobody can tell whose job it is, and it is not that of the last one."""
    assert rules(team="<h1>Our team</h1>" + grid(("Ann Lee", "Kim Fox", "Bo Ray"), jobs)).name != "Bo Ray"


@pytest.mark.parametrize("title", ["Chairman of the Executive Board of Globex AG", "Chairman of the Management Board, Globex SE", "Chair of the Board of Management at Globex Bank"])
def test_g10_what_our_supervisory_board_does_elsewhere(title):
    board = "<h2>Supervisory Board</h2>" + el("Bo Ray", title) + el("Tim Roe", "Lawyer")
    assert rules(team="<h1>Management</h1>" + el("Ann Lee", "Managing Director") + el("Kim Fox", "Finance") + board).name == "Ann Lee"
    assert not rules(team=board)


@pytest.mark.parametrize("ours, title, school", [("Founder", "President", "Globex University"), ("Owner", "President", "Globex College"), ("Founder", "Director", "University of Globex"), ("Owner", "Principal", "Globex College")])
def test_g11_the_president_of_a_university_is_a_customer(ours, title, school):
    voice = el("Dana Cole", title, school)
    assert rules(about="<h1>About us</h1>" + el("Ann Lee", ours) + el("Kim Fox", "Accounts") + voice).name == "Ann Lee"
    assert not rules(about="<h1>About us</h1><p>We build software for lecture halls.</p>" + voice)


@pytest.mark.parametrize("title, house", [("Managing Partner", "Globex Capital"), ("CEO", "Globex Hotels Group"), ("President", "Globex Bank"), ("CEO", "Studio legale Globex")])
def test_g12_two_from_one_house(title, house):
    guests = el("Dana Cole", title, house) + el("Tim Roe", "Head of Events", house)
    found = rules(about="<h1>About us</h1>" + el("Ann Lee", "Founder") + el("Kim Fox", "Accounts") + guests)
    assert found.name == "Ann Lee" and "Dana Cole" not in [one.name for one in found.others]


@pytest.mark.parametrize("ours, council", [(("Karl Brandt", "Direktor"), "Förderverein"), (("Karl Brandt", "Inhaber"), "Betriebsrat"), (("Karl Brandt", "Rektor"), "Elternbeirat"), (("Karl Brandt", "Pfarrer"), "Kirchenvorstand")])
def test_g13_the_chair_of_the_parents_does_not_run_the_school(ours, council):
    found = rules("acme.de", team="<h1>Team</h1>" + el(*ours) + f"<h2>{council}</h2>" + el("Mia Wolf", "1. Vorsitzende") + el("Jonas Keller", "2. Vorsitzender"))
    assert found.name in ("Karl Brandt", "")


@pytest.mark.parametrize("house", ["Globex Capital Markets", "Globex Information Systems", "Globex Software Engineering"])
def test_g14_a_field_hides_no_company(house):
    assert rules(about="<h1>About us</h1>" + el("Ann Lee", "Owner") + el("Kim Fox", "Accounts") + el("Dana Cole", "CEO", house)).name == "Ann Lee"


NAMES = ["Karl Heinz Damm", "Hans Peter Ring", "José Luis Plaza", "Mary Ann Lane", "William A. Lane", "Yoon Ah Im", "Muhammad Zia ul Haq", "Jan van der Laan", "Piet van de Weg", "Dr. Peter Damm", "Dipl.-Ing. Thomas Hellweg", "Herr Karl Hof"]


@pytest.mark.parametrize("name", NAMES)
def test_g16_a_family_name_that_ends_like_a_street(name):
    found = rules("acme.de", impressum=f"<h1>Impressum</h1><p>Acme GmbH</p><p>Geschäftsführer: {name}</p><p>HRB 1234</p>")
    assert found.name == name.removeprefix("Dr. ").removeprefix("Dipl.-Ing. ").removeprefix("Herr ")


@pytest.mark.parametrize("site, page, line, job", [("acme.de", "impressum", "Geschäftsführer (einzelvertretungsberechtigt und von § 181 BGB befreit):", "Geschäftsführer"), ("acme.de", "impressum", "Inhaber und Ansprechpartner für alle Fragen zu dieser Website:", "Inhaber"),
                                                   ("acme.fr", "mentions_legales", "Gérant de la société et responsable du contenu de ce site :", "Gérant"), ("acme.it", "note_legali", "Titolare della ditta e responsabile dei contenuti del sito:", "Titolare"),
                                                   ("acme.es", "aviso_legal", "Administrador único de la sociedad y responsable de los contenidos:", "Administrador único"), ("acme.nl", "colofon", "Eigenaar en verantwoordelijk voor de inhoud van deze website:", "Eigenaar")])
def test_g17_a_line_that_ends_with_a_colon_is_no_sentence(site, page, line, job):
    found = rules(site, **{page: f"<h1>Info</h1><p>Acme</p><p>{line}</p><p>Ann Lee</p>"})
    assert (found.name, found.job) == ("Ann Lee", job)


@pytest.mark.parametrize("site, page, line", [("acme.com", "legal_notice", "The owner of the copyright in the photographs on this website is Tim Roe."), ("acme.fr", "mentions_legales", "Le propriétaire des photographies présentées sur ce site est Hugo Petit"),
                                              ("acme.es", "aviso_legal", "El propietario de las fotografías de esta web es Diego Vega"), ("acme.it", "note_legali", "Il proprietario delle fotografie pubblicate su questo sito è Paolo Conti")])
def test_g18_the_owner_of_the_photographs(site, page, line):
    assert not rules(site, **{page: f"<h1>Info</h1><p>Acme</p><p>{line}</p>"})


@pytest.mark.parametrize("title", ["Registered owner", "Legal owner", "Salon owner", "Property owner", "Farm owner", "Private owner", "Acme owner"])
def test_g19_the_owner_of_the_house(title):
    assert rules(imprint=f"<h1>Imprint</h1><p>Acme</p><p>{title}: Ann Lee</p><p>1 Sample Street</p>").name == "Ann Lee"


def test_g20_the_editor_in_chief_does_not_run_the_paper():
    editor, publisher = "<p>Directeur de la rédaction : Hugo Petit</p>", "<p>Directeur de la publication : Ann Lee</p>"
    assert rules("acme.fr", mentions_legales="<h1>Mentions légales</h1><p>Acme SAS</p>" + editor + publisher).name == "Ann Lee"
    assert not rules("acme.fr", mentions_legales="<h1>Mentions légales</h1><p>Acme SAS</p>" + editor)


@pytest.mark.parametrize("head", ["Dozenten", "Referenten"])
def test_g21_the_crew_of_a_music_school(head):
    assert rules("musikschule-acme.de", team=f"<h1>Team</h1><h2>{head}</h2>" + el("Karl Brandt", "Inhaber") + el("Mia Wolf", "Geige")).name == "Karl Brandt"


def test_g23_marla_is_a_name():
    assert rules(team="<h1>Team</h1>" + el("Jean Ann Marla", "Owner") + el("Kim Fox", "Accounts")).name == "Jean Ann Marla"


@pytest.mark.parametrize("page", ["<h2>" + "Globex people " * 100_000 + "</h2>" + "".join(f"<p>Ann Lee{letter}</p><p>Owner</p>" for letter in "abcdef"), "".join(f"<p>{'Owner of the ' * 300}{'abcdefghij'[at % 10]}{'abcdefghij'[at // 10 % 10]}{'abcd'[at // 100]}</p>" for at in range(400))])
def test_g24_no_page_costs_more_than_a_few_seconds(page):
    began = time.process_time()
    rules(team=page)
    assert time.process_time() - began < 25


def test_g25_our_own_name_below_our_people():
    page = "<h1>Our team</h1>" + el("Dana Cole", "CEO", "Acme Polska") + el("Ann Lee", "CEO", "Acme") + el("Bo Ray", "CFO", "Acme") + el("Tim Roe", "CEO", "Acme Iberia")
    assert rules(team=page).name == "Ann Lee"


def test_g26_a_card_is_no_table():
    assert rules("acme.de", team="<h1>Team</h1><div><p>Inhaberin</p><p>Physiotherapeutin</p><p>Heilpraktikerin</p><h3>Ann Lee</h3></div><div><p>Empfang</p><h3>Kim Fox</h3></div>").name == "Ann Lee"


def test_g22_a_co_owner_of_the_same_family():
    assert rules("acme.hu", rolunk="<h1>Rólunk</h1>" + el("Kovács Péter", "Alapító") + el("Kovács Anna", "Társtulajdonos") + el("Szabó Zsófia", "Iroda")).name == "Kovács Péter"


def test_g27_a_plural_in_es():
    assert rules("acme.es", sobre_nosotros="<h1>Sobre nosotros</h1>" + flat("Texto de Ana Ruiz", "Fundadores", "Marta Gil", "Pablo Soto")).name == "Marta Gil"


@pytest.mark.parametrize("line", [pytest.param("Member of the Globex Group", marks=pytest.mark.xfail(strict=True, reason="not cured: below our own chief the same line may be about us")), "Globex Bank, member of our advisory circle"])
def test_g15_a_member_of_another_group(line):
    assert rules(about="<h1>About us</h1>" + el("Ann Lee", "Owner") + el("Kim Fox", "Accounts") + el("Dana Cole", "CEO", line)).name == "Ann Lee"
