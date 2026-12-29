"""What an eighth reader found without a key: the cures of the seventh took somebody away, or named somebody else. Every person and company in here is invented."""
import pytest
from made_up import Website, links

from whorunsit.find import whorunsit


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


def el(*lines, name="h3"):
    return f"<div><{name}>{lines[0]}</{name}>" + "".join(f"<p>{line}</p>" for line in lines[1:]) + "</div>"


def flat(*lines):
    return "".join(f"<p>{line}</p>" for line in lines)


def picture(name, job, text):
    return f"<div><img alt='{text}'><div><h3>{name}</h3><p>{job}</p></div></div>"


OURS = "<h1>About us</h1>" + el("Ann Lee", "Founder") + el("Kim Fox", "Accounts")


@pytest.mark.parametrize("words", ["<h3>Excellent service</h3><p>They did what they said, and on time.</p>", "<p>Great service!</p>", "<p>Top Arbeit!</p>", ""])
@pytest.mark.parametrize("title", ["CEO", "Owner"])
def test_h1_stars_with_a_short_word_or_a_title(words, title):
    voice = f"<div><p>★★★★★</p>{words}<p>Bo Ray</p><p>{title}</p></div>"
    assert rules(about=OURS + voice).name == "Ann Lee"
    assert not rules(about="<h1>About us</h1><p>We make good things.</p>" + voice)


@pytest.mark.parametrize("site, page, house, line, title", [("hotel-acme.de", "ueber_uns", "Hotel Acme", "Ihr familiär geführtes Haus direkt am See", "Inhaberin"), ("hotel-acme.it", "chi_siamo", "Hotel Acme", "Una casa di famiglia nel cuore della città", "Titolare"),
                                                            ("hotel-acme.fr", "a_propos", "Hôtel Acme", "Une maison de famille au bord de la mer", "Propriétaire"), ("hotel-acme.es", "sobre_nosotros", "Hotel Acme", "Un hotel familiar en el corazón del pueblo", "Propietaria")])
@pytest.mark.parametrize("stars", ["★★★★", "★★★★★"])
def test_h2_a_family_hotel_with_stars_and_a_line(site, page, house, line, title, stars):
    assert rules(site, **{page: f"<h1>{house}</h1>" + flat(stars, line, "Ann Lee", title)}).name == "Ann Lee"


@pytest.mark.parametrize("site, title, here, there", [("acme.de", "Geschäftsführender Gesellschafter", "Kanzlei München", "Kanzlei Köln"), ("acme.de", "Inhaber", "Praxis Nippes", "Praxis Mitte"), ("acme.com", "Owner", "Leeds Clinic", "York Clinic"),
                                                      ("acme.com", "CEO", "London Studio", "Paris Studio"), ("acme.de", "Geschäftsführer", "Agentur Berlin", "Agentur Hamburg")])
def test_h3_a_firm_with_two_offices(site, title, here, there):
    crew = el("Ann Lee", title, here) + el("Kim Fox", "Office", here) + el("Tim Roe", "Office", there) + el("Dana Cole", "Office", there) + el("Laura Berg", "Office", there)
    assert rules(site, team="<h1>Team</h1>" + crew).name == "Ann Lee"


@pytest.mark.parametrize("site, page, below", [("acme.com", "about", ("Owners", "Tel. 0201 47110", "info@acme.com")), ("acme.de", "kontakt", ("Geschäftsführung", "Tel. 0201 47110", "info@acme.de")), ("acme.fr", "a_propos", ("Gérants", "Tél. 01 23 45 67 89", "info@acme.fr")),
                                               ("acme.com", "about", ("Founders", "They began in a garage in 1990.", "Read more")), ("hotel-acme.de", "ueber_uns", ("Inhaber", "Wir sind gerne für Sie da.", "Tel. 0201 47110"))])
def test_h4_two_names_in_a_box_and_the_job_of_both_below(site, page, below):
    assert rules(site, **{page: f"<h1>About us</h1><div>{flat('Ann Lee', 'Bo Ray')}</div><div>{flat(*below)}</div>"}).name in ("Ann Lee", "Bo Ray")


@pytest.mark.parametrize("site, page, title, field", [("acme.de", "team", "Geschäftsführerin", "Strategie & Social Media"), ("acme.it", "chi_siamo", "Titolare", "Social Media Marketing"), ("acme.es", "equipo", "Directora general", "Social Media y Contenidos"), ("acme.se", "om_oss", "VD", "Social Media"),
                                                      ("acme.pl", "o_nas", "Właścicielka", "Social media"), ("acme.de", "team", "Geschäftsführer", "Software Engineering"), ("acme.com", "team", "Founder", "Software engineering and data"), ("acme.com", "team", "CEO", "Information Systems"),
                                                      ("acme.de", "team", "Geschäftsführerin", "Schwerpunkt Social Media")])
def test_h5_what_somebody_looks_after_is_no_company(site, page, title, field):
    assert rules(site, **{page: "<h1>Team</h1>" + el("Ann Lee", title, field) + el("Kim Fox", "Grafik")}).name == "Ann Lee"


def test_h5_the_managing_partner_of_a_law_firm():
    crew = [("Ann Lee", "Managing Partner", "Capital Markets"), ("Bo Ray", "Partner", "Tax"), ("Kim Fox", "Partner", "Real Estate"), ("Tim Roe", "Partner", "Litigation"), ("Dana Cole", "Partner", "Employment"), ("Laura Berg", "Partner", "Capital Markets")]
    assert rules(team="<h1>Our people</h1>" + "".join(el(*one) for one in crew)).name == "Ann Lee"


@pytest.mark.parametrize("title, school", [("President", "University of Michigan"), ("President", "University of Michigan, BBA"), ("President", "BBA, University of Michigan"), ("Director", "University of Leeds, Architecture"), ("Principal", "Boston College"), ("President", "Harvard Business School"),
                                           ("Executive Director", "University of Oregon"), ("President & CEO", "University of Oregon"), ("Owner / President", "University of Oregon"), ("Principal Dentist", "University of Leeds, BDS"), ("Principal Dentist", "BDS, University of Leeds"),
                                           ("Principal Dentist", "University of Leeds"), ("Clinical Director & Owner", "University of Bristol"), ("Direktor", "Universität Köln")])
def test_h6_where_our_own_president_studied(title, school):
    assert rules(team="<h1>Our team</h1>" + el("Ann Lee", title, school) + el("Kim Fox", "Accounts", "Boston College")).name == "Ann Lee"


@pytest.mark.parametrize("title, school", [("Principal Dentist", "University of Leeds"), ("Principal Dentist", "BDS, University of Leeds"), ("Clinical Director & Owner", "University of Bristol"), ("President & CEO", "University of Oregon"), ("President", "BBA, University of Michigan")])
def test_h6_also_where_nobody_else_has_one(title, school):
    assert rules(team="<h1>Our team</h1>" + el("Ann Lee", title, school) + el("Kim Fox", "Accounts")).name == "Ann Lee"


def test_h7_the_parents_who_run_their_kindergarten():
    page = "<h1>Team</h1><h2>Vorstand der Elterninitiative</h2>" + el("Mia Wolf", "1. Vorsitzende") + el("Jonas Keller", "2. Vorsitzender") + "<h2>Erzieher</h2>" + el("Lena Vogt", "Erzieherin")
    assert rules("kita-acme.de", team=page).name == "Mia Wolf"


@pytest.mark.parametrize("title", ["CEO, Xing", "CEO, Twitter", "CEO, LinkedIn", "Managing Director, Facebook", "President, Instagram", "CEO, X", "CEO, @globex", "CEO | @globexhq", "Managing Partner · @ventocapital", "CEO (@globex)"])
def test_h8_the_chief_of_a_network_does_not_run_ours(title):
    backers = "<h2>Over $30M raised</h2>" + el("Bo Ray", title) + el("Tim Roe", "Angel investor")
    found = rules(about=OURS + backers)
    assert found.name == "Ann Lee" and not found.others
    assert not rules(about="<h1>About us</h1><p>We make good things.</p>" + backers)


@pytest.mark.parametrize("site, page, title", [("acme.com", "team", "Principal Consultant"), ("acme.com", "team", "Principal Photographer"), ("acme.com", "team", "Principal Instructor"), ("acme.es", "equipo", "Arquitecto principal")])
def test_h9_the_principal_who_has_the_firm(site, page, title):
    assert rules(site, **{page: "<h1>Team</h1>" + el("Ann Lee", title) + el("Kim Fox", "Office")}).name == "Ann Lee"


@pytest.mark.parametrize("title", ["Chairman of the Executive Board, Strategy, Human Resources", "Chairman of the Board of Management, responsible for Strategy and Communications", "Chair of the Management Board | Sales and Marketing"])
def test_h10_what_the_chair_of_the_board_looks_after(title):
    assert rules(management="<h1>Executive Board</h1>" + el("Ann Lee", title) + el("Kim Fox", "Member of the Executive Board, Finance")).name == "Ann Lee"


@pytest.mark.parametrize("what", ["die Datenverarbeitung", "das Impressum", "die Angaben", "die Veröffentlichung", "den Verein", "den Blog", "den Shop", "das Unternehmen", "die Domain acme.de", "dieses Projekt", "den Sportverein", "die Druckerei Acme"])
def test_h11_who_answers_for_more_than_a_part(what):
    assert rules("acme.de", impressum=f"<h1>Impressum</h1><p>Acme</p><p>Verantwortlich für {what}: Ann Lee</p>").name == "Ann Lee"


@pytest.mark.parametrize("line", ["Verantwortlich für Anzeigen: Bo Ray, anzeigen@acme-online.de", "Verantwortlich für Anzeigen (Print und Online): Bo Ray"])
def test_h11_a_part_with_the_word_online_behind_it(line):
    """Wrong in 0.1.0 and 0.1.1 as well."""
    assert not rules("acme.de", impressum=f"<h1>Impressum</h1><p>Acme Verlag GmbH</p><p>{line}</p>")


@pytest.mark.parametrize("site, page, line, name", [("albrecht-acme.de", "impressum", "Geschäftsführer der Albrecht GmbH ist Herr Karl Albrecht.", "Karl Albrecht"), ("wright-acme.com", "legal_notice", "The owner of Wright &amp; Sons Ltd is Ann Wright.", "Ann Wright"),
                                                    ("acme.nl", "colofon", "Eigenaar van Acme Utrecht B.V. is Jan de Vries.", "Jan de Vries"), ("acme.de", "impressum", "Geschäftsführer der Acme Bildungswerk GmbH ist Karl Brandt.", "Karl Brandt"),
                                                    ("acme.fr", "mentions_legales", "Le gérant de la société Acme Droit SARL est Pierre Morel.", "Pierre Morel"), ("acme.es", "aviso_legal", "La administradora única de Acme Derecho S.L. es Marta Gil.", "Marta Gil")])
def test_h12_a_name_that_holds_the_word_for_a_right_or_a_picture(site, page, line, name):
    assert rules(site, **{page: f"<h1>Info</h1><p>Acme</p><p>{line}</p>"}).name == name


@pytest.mark.parametrize("site, page, line", [("acme.it", "note_legali", "Titolare della ditta e responsabile dei contenuti del sito"), ("acme.pt", "informacao_legal", "Gerente e responsável pelos conteúdos do site"), ("acme.fr", "mentions_legales", "Gérant et responsable de la rédaction de son site"),
                                              ("acme.com", "imprint", "Owner and person responsible for the content on this website")])
def test_h13_a_line_with_and_is_no_sentence(site, page, line):
    assert rules(site, **{page: f"<h1>Info</h1><p>Acme</p><p>{line}</p><p>Ann Lee</p>"}).name == "Ann Lee"


@pytest.mark.parametrize("thing", ["Policy", "Document", "Intellectual property", "Rights", "Logo", "Design", "Page", "Beneficial"])
def test_h14_who_owns_a_document(thing):
    assert not rules(legal_notice=f"<h1>Legal notice</h1><p>Acme Ltd</p><p>{thing} owner: Bo Ray</p>")


@pytest.mark.parametrize("line, name", [("Inhaber: Karl Heinz Damm Rosenweg 12, 12345 Musterstadt", "Karl Heinz Damm"), ("Owner: Mary Ann Lane 12 Sample Road", "Mary Ann Lane"), ("Eigenaar: Jan van der Laan 31 30 1234567", "Jan van der Laan"), ("Eigenaar: Sanne Mulder Rozenstraat 12hs", "Sanne Mulder")])
def test_h15_a_family_name_and_a_street(line, name):
    assert rules("acme.nl", colofon=f"<h1>Colofon</h1><p>Acme</p><p>{line}</p>").name == name


@pytest.mark.parametrize("small_print", ["<p>© 2024 Company Name: Acme Ltd</p>" * 2, "<p>+90 555 555 1234</p><p>WhatsApp: +90 555 555 1234</p>"])
def test_h16_a_page_that_only_looks_like_a_template(small_print):
    assert rules(team="<h1>Our team</h1>" + el("Ann Lee", "Owner") + el("Kim Fox", "Accounts") + small_print).name == "Ann Lee"


def test_h17_the_managing_director_of_the_web_agency():
    law = "<h1>Legal notice</h1><p>Website by Globex Ltd</p><p>Managing Director: Bo Ray</p>"
    assert rules("acme.co.uk", team="<h1>Our team</h1>" + el("Ann Lee", "Managing Director") + el("Kim Fox", "Accounts"), legal_notice=law).name == "Ann Lee"


@pytest.mark.parametrize("site, page, title, where", [("acme.com", "team", "CEO", "at the launch party"), ("acme.com", "about", "Owner", "at the counter"), ("acme.com", "about", "Founder", "at work"), ("acme.de", "team", "Geschäftsführer", "bei der Arbeit"),
                                                      ("acme.de", "ueber_uns", "Inhaberin", "bei der Beratung einer Kundin"), ("acme.fr", "equipe", "Gérant", "chez un client à Lille"), ("acme.it", "chi_siamo", "Titolare", "presso il laboratorio di Bologna"),
                                                      ("acme.se", "om_oss", "VD", "hos en kund i Lund"), ("acme.nl", "over_ons", "Eigenaar", "bij de nieuwe machine")])
def test_h18_the_text_of_a_picture_says_where_it_was_taken(site, page, title, where):
    assert rules(site, **{page: "<h1>Team</h1>" + picture("Ann Lee", title, f"Ann Lee, {title} {where}") + picture("Kim Fox", "Office", "Kim Fox")}).name == "Ann Lee"


@pytest.mark.parametrize("site, title, at, house", [("bh-logistics.com", "CEO", "at", "Blue Harbour"), ("bh-technik.de", "Geschäftsführer", "bei", "Brandt &amp; Huber")])
def test_h18_our_own_name_is_not_the_address(site, title, at, house):
    crew = (("Ann Lee", title), ("Kim Fox", "Office"), ("Bo Ray", "Sales"))
    assert rules(site, team="<h1>Team</h1>" + "".join(picture(name, job, f"{name}, {job} {at} {house}") for name, job in crew)).name == "Ann Lee"


@pytest.mark.parametrize("line", ["Für die Geschäftsführung", "Für die Geschäftsleitung"])
def test_h19_a_welcome_that_is_signed(line):
    assert rules("acme.de", ueber_uns=f"<h1>Über uns</h1><p>Wir freuen uns auf Sie.</p><p>{line}</p><p>Karl Brandt</p>").name == "Karl Brandt"


@pytest.mark.parametrize("name, title", [("Til Damm", "Inhaber"), ("Dona Webb", "Owner"), ("Victoria Principal", "Owner"), ("Pham Van For", "Director")])
def test_h20_a_name_that_we_do_not_know_gives_her_job_to_nobody_else(name, title):
    """Wrong in 0.1.0 and 0.1.1 as well."""
    assert rules(team="<h1>Our team</h1>" + el(name, title) + el("Kim Fox", "Accounts")).name in (name, "")


@pytest.mark.parametrize("last", ["Highly recommended!", "Thank you!"])
@pytest.mark.parametrize("shop", ["Bella Pizza", ""])
def test_h22_a_praise_whose_last_line_is_short(last, shop):
    voice = f"<div><p>They took over our books and we have never looked back since.</p><p>{last}</p><h4>Bo Ray</h4><p>Owner</p>{f'<p>{shop}</p>' if shop else ''}</div>"
    assert rules(team="<h1>Our team</h1>" + el("Ann Lee", "Founder") + el("Kim Fox", "Design") + voice).name == "Ann Lee"


@pytest.mark.parametrize("site, page, head, founder, owner, towns", [("acme.com", "team", "Meet the team", "Founder", "Owner", ("Dallas", "Austin", "Houston")), ("acme.nl", "team", "Ons team", "Oprichter", "Eigenaar", ("Utrecht", "Zwolle", "Breda"))])
def test_h23_franchisees_among_the_crew(site, page, head, founder, owner, towns):
    crew = "".join(el(name, owner, town) for name, town in zip(("Bo Ray", "Kim Fox", "Tim Roe"), towns))
    assert rules(site, **{page: f"<h1>{head}</h1>" + el("Ann Lee", founder) + crew}).name == "Ann Lee"


@pytest.mark.parametrize("site, page, founder, owner, about_him, about_her", [
    ("acme.de", "team", "Firmengründer", "Inhaberin", "Hat den Betrieb 1970 aufgebaut und ist heute gerne zu Besuch.", "Führt den Betrieb seit 2010 mit viel Freude."), ("acme.com", "team", "Founder", "Owner", "He opened the shop in his garage and still drops by on Fridays.", "She took over in 2015 and has run it ever since."),
    ("acme.fr", "equipe", "Fondateur", "Propriétaire", "Il a ouvert la maison en 1985 et passe encore nous voir.", "Elle a repris la maison il y a dix ans.")])
def test_h24_a_sentence_about_the_founder_is_no_praise_of_the_owner(site, page, founder, owner, about_him, about_her):
    assert rules(site, **{page: "<h1>Team</h1>" + el("Heinz Huber", founder, about_him) + el("Sabine Vogt", owner, about_her) + el("Kim Fox", "Office")}).name == "Sabine Vogt"


@pytest.mark.parametrize("site, page, his, founder, hers, owner", [("acme.cz", "o_nas", "Jan Novák", "Zakladatel", "Petra Nováková", "Majitelka"), ("acme.pl", "o_nas", "Jan Kowalski", "Założyciel", "Anna Kowalska", "Właścicielka"), ("acme.sk", "o_nas", "Ján Horváth", "Zakladateľ", "Eva Horváthová", "Majiteľka"),
                                                                   ("acme.lt", "apie_mus", "Jonas Kazlauskas", "Įkūrėjas", "Rasa Kazlauskienė", "Savininkė")])
def test_h25_father_and_daughter_with_two_endings(site, page, his, founder, hers, owner):
    assert rules(site, **{page: "<h1>Info</h1>" + el(his, founder) + el(hers, owner) + el("Josef Malý", "Obchod")}).name == hers


def test_h26_the_wife_of_the_founder():
    assert rules("acme.de", team="<h1>Team</h1>" + el("Heinz Huber", "Gründer") + el("Maria Huber", "Seniorchefin") + el("Jonas Keller", "Werkstatt")).name == "Heinz Huber"


IMPRINT = "<h1>Impressum</h1><p>Acme GmbH</p><p>Musterstraße 1, 12345 Musterstadt</p><p>Geschäftsführer: Bo Ray</p>"


@pytest.mark.parametrize("team", ["<h1>Team</h1>" + el("Ann Lee", "Geschäftsführerin Acme Service GmbH") + el("Mia Wolf", "Büro"), "<h1>Team</h1><h2>Acme Service GmbH</h2>" + el("Ann Lee", "Geschäftsführerin") + "<h2>Acme Holding GmbH</h2>" + el("Mia Wolf", "Büro")])
def test_h27_the_chief_of_a_sister_company(team):
    assert rules("acme.de", team=team, impressum=IMPRINT).name == "Bo Ray"


@pytest.mark.parametrize("voice", ["<div><p>Schnell, sauber und freundlich gearbeitet.</p><h4>Karl Brandt</h4><p>Geschäftsführer</p><p>Brandt Bau</p></div>", "<h4>Unsere Partner</h4>" + el("Karl Brandt", "Geschäftsführer", "Brandt Bau", name="h5")])
def test_h28_a_customer_below_the_crew_and_our_chief_in_the_imprint(voice):
    assert rules("acme.de", team="<h1>Unser Team</h1>" + el("Mia Wolf", "Büro") + el("Jonas Keller", "Werkstatt") + voice, impressum=IMPRINT).name == "Bo Ray"


@pytest.mark.parametrize("site, page, lines", [("acme.de", "team", ("Frau für alles", "Mia Wolf", "Geschäftsführer", "Karl Brandt", "Werkstatt", "Jonas Keller")), ("acme.com", "team", ("Front of house", "Kim Fox", "Owner", "Karl Brandt", "Kitchen", "Bo Ray", "Contact")),
                                               ("acme.fr", "equipe", ("Accueil de la clientèle", "Hugo Petit", "Gérant", "Karl Brandt", "Atelier", "Lucas Roy", "Contact"))])
def test_h29_a_job_with_a_small_word_is_no_opening(site, page, lines):
    assert rules(site, **{page: "<h1>Team</h1>" + flat(*lines)}).name == "Karl Brandt"


def test_h30_a_place_with_a_year():
    assert rules("acme.de", team="<h1>Team</h1>" + el("Karl Brandt", "Inhaber", "Praxis Köln, seit 2001") + el("Mia Wolf", "Physiotherapeutin", "Praxis Bonn, seit 2012")).name == "Karl Brandt"


@pytest.mark.parametrize("site, page, line", [("acme.com", "legal_notice", "Owner of the photographs: Tim Roe"), ("acme.es", "aviso_legal", "Titular de las fotografías: Diego Vega")])
def test_h31_the_owner_of_the_photographs_with_a_colon(site, page, line):
    """Wrong in 0.1.0 and 0.1.1 as well."""
    assert not rules(site, **{page: f"<h1>Info</h1><p>Acme</p><p>{line}</p>"})


@pytest.mark.parametrize("site, page, guests", [("acme.fr", "a_propos", (("Hugo Petit", "Gérant", "Cabinet d'architectes Globex"), ("Lucas Roy", "Associé", "Cabinet d'architectes Globex"))), ("acme.com", "about", (("Dana Cole", "CEO", "Centre of Hope"), ("Tim Roe", "Events", "Centre of Hope")))])
def test_h32_two_customers_from_one_place(site, page, guests):
    founder = "Fondateur" if site.endswith("fr") else "Founder"
    assert rules(site, **{page: "<h1>Info</h1>" + el("Ann Lee", founder) + el("Kim Fox", "Design") + "".join(el(*one) for one in guests)}).name == "Ann Lee"


# Not cured.

def _not_cured(reason, *values):
    return pytest.param(*values, marks=pytest.mark.xfail(strict=True, reason=f"not cured: {reason}"))


@pytest.mark.parametrize("page, want", [
    _not_cured("the words of praise stand below the name", "<h1>Our team</h1>" + el("Ann Lee", "Founder") + el("Kim Fox", "Design") + el("Bo Ray", "Owner", "They changed the way we work, and always on time.", name="h4"), "Ann Lee"),
    _not_cured("the stars stand below the title", "<h1>About us</h1><p>We make good things.</p>" + el("Bo Ray", "CEO", "★★★★★", "They did what they said, and on time.", name="p"), ""),
    _not_cured("behind a bar it may be a link", OURS + "<h2>Over $30M raised</h2>" + el("Bo Ray", "President | Instagram"), "Ann Lee"),
    _not_cured("everybody is called so there", "<h1>Our team</h1>" + el("Nguyen Van An", "Founder") + el("Nguyen Thi Lan", "Director") + el("Tran Minh", "Sales"), "Nguyen Van An"),
    _not_cured("in a large house it is a grade", "<h1>Our team</h1>" + el("Ann Lee", "Principal Engineer") + el("Kim Fox", "Accounts"), "Ann Lee")])
def test_not_cured(page, want):
    assert rules(**{"team" if "Our team" in page else "about": page}).name == want
