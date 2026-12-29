"""What a fifth reader found without a key: the cures for the first ten minutes took somebody away, or named somebody else. Every person and company in here is invented."""
import pytest
from made_up import Website, cards, links

from whorunsit import proof
from whorunsit.find import whorunsit

STAFF = ("Bo Ray", "Sales Manager")


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


# The line beside a title.

HOUSES = ["Globex s.r.o.", "Globex a.s.", "Globex, a.s.", "Globex sp. z o.o.", "Globex s.r.l.", "Globex s.p.a.", "Globex b.v.", "Globex bv", "Globex oy", "Globex as", "Globex ab", "Globex gmbh", "globex GmbH", "Globex ltd", "Globex inc.", "Globex pty ltd", "Globex kft.",
          "Globex e.V.", "Globex eG", "Globex group", "globex group", "Globex software", "eGlobex Group", "iGlobex Ltd", "Bank am Bellevue", "Bank für Globex", "Stiftung zur Förderung", "Studio legale Globex", "Société générale", "Cabinet dentaire Globex", "The Globex Group",
          "Globex Power Group", "Bank of Globex", "Globex Hotel & Restaurant"]


@pytest.mark.parametrize("house", HOUSES)
def test_the_chief_of_a_customer_is_not_ours(house):
    """Below "Dana Cole", "CEO" stands her own company, however it is written."""
    ours, voice = cards(("Ann Lee", "Owner"), STAFF), cards(("Dana Cole", "CEO", house))
    found = rules(about="<h1>About us</h1>" + ours + voice)
    assert (found.name, found.job) == ("Ann Lee", "Owner") and "Dana Cole" not in [one.name for one in found.others]
    assert not rules(about="<h1>About us</h1><p>We build machines.</p>" + voice)


@pytest.mark.parametrize("life", ["Builds the software and the agent behind it", "Leads the company from Berlin", "Runs our studio and the shop", "Writes software.", "Leitet die Praxis seit 2010", "Leitet die Praxis", "Dirige la société depuis 2010", "Hat die Agentur 2010 gegründet",
                                  "A software engineer by training", "Worked at a bank before", "Joined the group in 2012", "Dirige el estudio desde 2010", "She built the hotel with her family", "Leder virksomheden og hotel Acme siden 2010"])
def test_a_line_about_her_is_no_company(life):
    found = rules(about=cards(("Ann Lee", "CEO", life), STAFF))
    assert (found.name, found.job) == ("Ann Lee", "CEO")


@pytest.mark.parametrize("house", ["Globex s.r.o.", "Globex Ltd", "Globex GmbH", "Globex Sp. z o.o.", "Globex Inc."])
def test_her_company_between_her_name_and_her_title(house):
    found = rules(about="<h1>About us</h1>" + cards(("Ann Lee", "Owner"), STAFF) + cards(("Dana Cole", house, "CEO")))
    assert found.name == "Ann Lee" and not found.others


VOICES = [("Dana Cole, CEO", "Globex Oy"), ("Kim Fox, CEO", "Globex Ltd"), ("Tim Roe, Managing Director", "Globex GmbH")]


def _voices(quoted=True):
    """What customers say, one after the other, without a heading that says so."""
    return "".join(f"<p>{'It works as promised, and we would do it again.' if quoted else ''}</p><p>{who}</p><p>{house}</p>" for who, house in VOICES)


@pytest.mark.parametrize("page", ["", "about", "team"])
def test_customers_who_speak_are_no_rivals_of_our_chief(page):
    """On a front page, or among our own: "Dana Cole, CEO", and in the next line "Globex Oy"."""
    ours = "<h1>Management</h1>" + cards(("Ann Lee", "CEO"), STAFF)
    found = rules(front="" if page else _voices(), team=ours + (_voices() if page == "team" else ""), about="<p>We build machines.</p>" + (_voices() if page == "about" else ""))
    assert (found.name, found.but) == ("Ann Lee", "found by rules alone") and not found.others
    assert not rules(front=_voices()) and not rules(about=_voices())


def test_our_own_name_in_law_is_no_other_company():
    """np.no belongs to Nordic Pumps AS, and only the small print says so."""
    small_print = "<p>© 2026 Nordic Pumps AS. All rights reserved.</p>"
    for card in (("Ann Lee", "Nordic Pumps AS", "CEO"), ("Ann Lee", "CEO", "Nordic Pumps AS"), ("Ann Lee, CEO", "Nordic Pumps AS")):
        assert rules("np.no", about=cards(card, STAFF) + small_print).name == "Ann Lee"


# A label, or a name that nobody knows.

NAMES = ["Guoqing Zhang", "Xiaoping Wu", "Jianming Li", "Weiping Chen", "Hansueli Näf", "Walo Näf", "Siren Berg", "Torbjørg Staff", "Oddbjørn Valde", "Ngozichukwu Senior", "Ermenegilda Stampa", "Gernolf Mensen", "Kadra Warsame", "Nip Waikeung", "Waikeung Nip", "Hansueli Direktion"]


@pytest.mark.parametrize("name", NAMES)
def test_a_rare_name_that_is_also_a_word(name):
    """The website writes "staff", "senior" and "direction" in its own text, and nobody's first name."""
    text = "<p>Our staff and our senior management, the direction and the press office; stampa, valde, mensen, kadra.</p>"
    assert rules(team="<h1>Our Team</h1>" + cards((name, "Managing Director"), STAFF, ("Dana Cole", "Office")) + text).name == name
    law = f"<h1>Impressum</h1><p>Acme GmbH</p><p>Musterstraße 1, 12345 Musterstadt</p><p>Geschäftsführer: {name}</p><p>HRB 1234</p>"
    assert rules("acme.de", impressum=law + text).name == name


@pytest.mark.parametrize("label, text", [("Improving Lives", "We are improving lives since 1990."), ("Zarząd Przedsiębiorstwa", "Historia przedsiębiorstwa i jego pracowników."), ("Управителен Съвет", "Решения на управителния съвет за годината."),
                                         ("Lenkijos Filialo", "Lenkijos filialo darbuotojai."), ("Shaping Futures", "People who are shaping futures."), ("Dining Rooms", "We have two dining rooms."), ("Traktorenwerk Acme GesmbH", ""), ("Numéro de SIRET", "Le numéro de la rue")])
def test_words_that_the_website_writes_small_are_no_name(label, text):
    found = rules(team="<h1>Team</h1>" + cards((label, "Managing Director"), STAFF, ("Dana Cole", "Office")) + f"<p>{text}</p>")
    assert found.name != label and label not in [one.name for one in found.others]


@pytest.mark.parametrize("line", ["Numéro de TVA : FR 12 345", "Kapitał Zakładowy: 50 000 zł", "Código Postal: 28001", "Tribunale Competente: Milano"])
def test_a_word_with_a_colon_behind_it_is_a_label(line):
    page = f"<p>Propriétaire :</p><p>{line}</p><p>1 rue de la Gare</p>"
    assert not rules("acme.fr", mentions_legales=page)


# Whoever sits on the board.

BOARDS = ["Board of Directors", "Our Board", "Conseil d'administration", "Styrelsen", "Styret", "Bestyrelse", "Board Members", "The Board", "Aufsichtsrat"]


@pytest.mark.parametrize("head", BOARDS)
@pytest.mark.parametrize("daughters", ["Subsidiaries", "Our companies", "Tochtergesellschaften", "Globex Polska Sp. z o.o.", "Filiales", "Dotterbolag"])
def test_the_owner_on_the_board_and_the_chief_of_a_daughter(head, daughters):
    team = f"<h2>{head}</h2>" + cards(("Ann Lee", "Chairman and CEO"), ("Bo Lee", "Secretary")) + f"<h2>{daughters}</h2>" + cards(("Kim Fox", "CEO"), ("Tim Roe", "Accountant"))
    found = rules(team=team)
    assert found.name == "Ann Lee" and not found.others


def test_the_chief_of_a_daughter_is_not_ours():
    assert not rules(team="<h2>Subsidiaries</h2>" + cards(("Kim Fox", "CEO"), ("Tim Roe", "Accountant")))
    assert rules(team="<h2>Management</h2>" + cards(("Ann Lee", "Owner"), STAFF) + "<h2>Globex Polska Sp. z o.o.</h2>" + cards(("Kim Fox", "CEO"), ("Tim Roe", "Accountant"))).name == "Ann Lee"


@pytest.mark.parametrize("first", [0, 1])
def test_a_chief_who_stands_on_the_board_and_in_the_management(first):
    """The board comes first on the page, and beside our chief sits that of another company."""
    board = [("Dana Cole", "President and CEO"), ("Ann Lee", "CEO")]
    team = "<h2>Board of Directors</h2>" + cards(*(board[first:] + board[:first]), ("Kim Fox", "Chair")) + "<h2>Management Team</h2>" + cards(("Ann Lee", "CEO"), ("Bo Ray", "CFO"))
    found = rules(team=team)
    assert (found.name, found.but) == ("Ann Lee", "found by rules alone") and not found.others


def test_the_founder_on_the_board_and_the_chief_in_the_office():
    team = "<h2>Board of Directors</h2>" + cards(("Ann Lee", "Founder and Chairman"), ("Bo Lee", "Secretary")) + "<h2>Office</h2>" + cards(("Kim Fox", "CEO"), ("Tim Roe", "Accountant"))
    assert rules(team=team).name == "Kim Fox"


# A legal page.

@pytest.mark.parametrize("line", ["Ann Lee (Chairman and CEO), Bo Ray, Kim Fox", "Ann Lee, LL.M. (CEO)", "Ann Lee – Managing Director of Acme", "Dr. Ann Lee, in her capacity as Managing Director", "Ann Lee, Managing Director"])
def test_a_line_of_a_legal_page_that_begins_with_her_name(line):
    found = rules("acme.de", impressum=f"<h1>Impressum</h1><p>Acme GmbH</p><p>Executive Board</p><p>{line}</p><p>Bo Cole, Authorised Officer</p>")
    assert found.name == "Ann Lee" and not {"Bo Ray", "Kim Fox", "Bo Cole"} & {one.name for one in found.others}


@pytest.mark.parametrize("line", ["Dana Cole, the founder of For Starters, on what small business owners need", "Our guest Dana Cole, who writes about hotel owners", "Dana Cole Bakery, a shop of two owners"])
def test_a_sentence_that_begins_with_a_name(line):
    assert not rules("acme.de", impressum=f"<h1>Imprint</h1><p>A magazine about shops</p><p>{line}</p>")


def test_two_jobs_with_their_names_behind_them():
    found = rules("acme.de", impressum="<h1>Impressum</h1><p>Acme GmbH</p><p>Geschäftsführerin Ann Lee, Prokurist Bo Ray</p>")
    assert found.name == "Ann Lee" and "Bo Ray" not in [one.name for one in found.others]


def test_a_company_name_in_a_heading_below_the_card_of_somebody_else():
    """On some pages the company is the last line of a card, and set like a heading."""
    team = "".join(f"<h4>{name}</h4><p>{job}</p><h3>{house}</h3>" for name, job, house in (("Bo Ray", "Director", "Globex Transport Ltd"), ("Kim Fox", "Director", "Initech Ltd"), ("Ann Lee", "Chief Executive Officer", "Acme")))
    assert rules(team="<h1>The team</h1>" + team).name == "Ann Lee"


def test_the_job_behind_one_name_is_not_that_of_the_next():
    page = "<h1>Impressum</h1><p>Acme GmbH</p><p>Vertreten durch:</p><p>Ann Lee, Geschäftsführerin</p><p>Bo Ray, Prokurist</p>"
    found = rules("acme.de", impressum=page)
    assert found.name == "Ann Lee" and "Bo Ray" not in [one.name for one in found.others]


# What a sweep over thousands of invented pages found.

@pytest.mark.parametrize("name", ["Maria Sá", "Andrea Sas", "Kevin Sia", "João de Sá"])
def test_a_surname_that_looks_like_a_legal_form(name):
    assert rules(team="<h1>Team</h1>" + cards((name, "CEO"), STAFF)).name == name
    assert rules("acme.pt", aviso_legal=f"<p>Acme Lda</p><p>Representante legal: {name}</p>").name == name


@pytest.mark.parametrize("head", ["Rada Nadzorcza", "Raad van Commissarissen", "Conseil d'Administration", "Consejo de Administración"])
def test_the_name_of_a_board_is_nobody(head):
    team = "<h2>Management</h2>" + cards(("Ann Lee", "CEO"), STAFF) + f"<h2>{head}</h2>" + cards(("Dana Cole", "CEO"), ("Kim Fox", "CEO"), ("Tim Roe", "Accountant"))
    found = rules(team=team)
    assert (found.name, found.but) == ("Ann Lee", "found by rules alone") and not found.others
    assert head not in [one.name for one in (found, *found.others)]


def test_the_heading_of_the_next_part_is_no_line_of_her_card():
    flat = "<h2>Il nostro team</h2><p>Bo Ray, Contabilità</p><p>Ann Lee, Amministratore delegato</p><h2>Globex Ltd</h2><p>Dana Cole, Direttore generale</p><p>Kim Fox, Contabilità</p>"
    assert rules("acme.it", team=flat).name == "Ann Lee"
    named = "<h2>Our team</h2><h3>Ann Lee</h3><p>CEO</p><h3>Bo Ray</h3><p>Sales Manager</p><h3>Kim Fox</h3><p>Accountant</p><h2>Globex Oy</h2><h3>Dana Cole</h3><p>CEO</p><h3>Tim Roe</h3><p>Sales Manager</p>"
    found = rules(team=named)
    assert found.name == "Ann Lee" and not found.others


def test_her_company_below_her_name_and_the_job_above_it():
    assert rules(team="<h1>Team</h1>" + cards(("Owner", "Ann Lee"), ("Sales Manager", "Bo Ray"), ("CEO", "Dana Cole", "Globex Bank"))).name == "Ann Lee"


def test_a_former_chief_in_the_last_line_moves_nobody():
    for last in ("Former CEO Kim Fox", "Ehemaliger Geschäftsführer Kim Fox"):
        flat = "<p>Ann Lee</p><p>Owner</p><p>Bo Ray</p><p>Keeper of the keys</p><p>Tim Roe</p><p>Accountant</p>" + f"<p>{last}</p>"
        assert rules(team="<h1>Team</h1>" + flat).name == "Ann Lee"


def test_a_legal_page_ends_where_customers_speak():
    page = "<h1>Imprint</h1><p>Acme Ltd</p><p>Managing Director: Ann Lee</p>"
    for more in ("<h2>Testimonials</h2><p>Dana Cole, CEO</p><p>Globex AG</p>", "<p>“They did what they said, and on time.”</p><p>Dana Cole, CEO</p><p>Globex AG</p>", "<p>Dana Cole, CEO</p><p>Globex AG</p>"):
        found = rules("acme.de", impressum=page + more)
        assert found.name == "Ann Lee" and not found.others


def test_a_department_is_no_list_of_its_heads():
    team = "<h1>Geschäftsführung</h1><p>Ann Lee, Geschäftsführerin</p><p>Bo Ray, Einkauf</p><p>Dana Cole, Lager</p>"
    found = rules("acme.de", team=team)
    assert found.name == "Ann Lee" and not found.others
    assert rules("acme.de", team="<h1>Geschäftsführung</h1><p>Ann Lee</p><p>Bo Ray</p>").name == "Ann Lee"
    assert rules("acme.de", team="<h1>Geschäftsführung</h1>" + cards(("Bo Ray", "Einkauf"), ("Ann Lee", "Geschäftsführerin"), ("Dana Cole", "Lager"))).name == "Ann Lee"


def test_what_the_next_one_does_is_no_company():
    assert rules(team="<h1>Team</h1>" + cards(("Managing Director", "Ann Lee"), ("Software Engineer", "Bo Ray"), ("Head of Sales", "Kim Fox"), box="p")).name == "Ann Lee"
    assert rules(team="<h1>Team</h1><p>Managing Director</p><p>Ann Lee</p><p>Software Engineer</p><p>Bo Ray</p><p>Head of Sales</p><p>Kim Fox</p>").name == "Ann Lee"
    assert rules(team="<h1>Team</h1>" + cards(("Ann Lee", "CEO", "Software Engineer"), STAFF)).name == "Ann Lee"


def test_a_customer_with_her_company_in_one_line_is_somebody():
    team = "<h1>Leadership</h1><h3>Ann Lee</h3><p>Co-Founder & CEO</p><h3>Bo Ray</h3><p>Software Engineer</p><h2>Testimonials</h2><p>Dana Cole, CEO, Globex SAS</p><p>Kim Fox, Owner, Globex AB</p>"
    found = rules(team=team)
    assert found.name == "Ann Lee" and not found.others


def test_two_chiefs_and_the_legal_page_names_one():
    board = "<h2>Our Board</h2>" + cards(("Dana Cole", "President and CEO"), ("Ann Lee", "CEO"))
    found = rules(about="<p>Our story</p>" + board, imprint="<h1>Imprint</h1><p>Acme Ltd</p><p>Represented by: Ann Lee</p>")
    assert (found.name, found.but) == ("Ann Lee", "found by rules alone")


def test_a_chief_who_stands_only_on_the_board_is_ours():
    """Large companies show their chief executive there and nowhere else."""
    team = "<h2>Leadership</h2>" + cards(("Bo Ray", "President, Supply Chain"), ("Kim Fox", "Managing Director Asia")) + "<h2>Board of Directors</h2>" + cards(("Ann Lee", "Chief Executive Officer"), ("Tim Roe", "Non-Executive Director"))
    assert rules(team=team).name == "Ann Lee"


BIO = "<p>She has worked in this trade for twenty years and likes the sea.</p>"


@pytest.mark.parametrize("name, job", [("h2", "h3"), ("h3", "h3"), ("h2", "p"), ("h3", "h2")])
@pytest.mark.parametrize("bio", [BIO, ""])
@pytest.mark.parametrize("first", [0, 1, 2])
def test_names_and_jobs_set_as_headings_without_boxes(name, job, bio, first):
    """As page builders leave them. Until now the title of the first one went to the second."""
    crew = [("Ann Lee", "CEO"), ("Bo Ray", "CFO"), ("Kim Fox", "Head of Sales")]
    found = rules(team="<h1>Team</h1>" + "".join(f"<{name}>{who}</{name}><{job}>{what}</{job}>{bio}" for who, what in crew[first:] + crew[:first]))
    assert (found.name, found.job) == ("Ann Lee", "CEO") and not found.others


@pytest.mark.parametrize("order", [("Geschäftsführung", "Einkauf", "Lager"), ("Einkauf", "Geschäftsführung", "Lager"), ("Einkauf", "Lager", "Geschäftsführung")])
def test_departments_as_headings_and_names_below(order):
    people = {"Geschäftsführung": "Ann Lee", "Einkauf": "Bo Ray", "Lager": "Kim Fox"}
    found = rules("acme.de", team="<h1>Team</h1>" + "".join(f"<h3>{what}</h3><p>{people[what]}</p>" for what in order))
    assert found.name == "Ann Lee" and not found.others


@pytest.mark.parametrize("body", ["<h3>Vorsitzende der Geschäftsleitung</h3><p>Ann Lee, BSc MSc</p><p>ann.lee@acme.com</p><h3>Einkauf</h3><p>Bo Ray</p>", "<h3>Ann Lee - Founder and MD</h3><p>Xero Specialist</p><h3>Office Manager</h3>",
                                  "<h2>Meet the founders</h2><p>Dr. Ann Lee</p><p>Dentist in London</p><p>Dr. Bo Ray</p><p>Dentist in Leeds</p>", "<h2>Founders</h2><p>Acme is led by its two founders.</p><h3>Bo Ray – Co-founder</h3><p>LinkedIn</p><h3>Ann Lee – Co-founder and Managing Director</h3>"])
def test_headings_that_are_the_title_of_somebody(body):
    assert rules(team="<h1>Team</h1>" + body).name == "Ann Lee"


def test_a_company_with_a_comma_before_its_legal_form():
    for house in ("Thompson Lee, Inc.", "Globex, a.s."):
        flat = f"<p>Dana Cole</p><p>Chief Executive Officer</p><p>{house}</p><p>Bo Ray</p><p>Partner</p><p>Globex & Cole, LLP</p><p>Ann Lee</p><p>Chief Executive Officer</p>"
        found = rules(team="<h1>Leadership</h1>" + flat)
        assert (found.name, found.but) == ("Ann Lee", "found by rules alone")


def test_a_founder_who_is_the_chief_is_the_chief():
    """"Co-Founder & CEO" is one, and "Co-CEO" is one of two."""
    assert proof.is_the_chief("Co-Founder & CEO") and proof.is_the_chief("Co-Founder and Chief Executive Officer") and not proof.is_the_chief("Co-CEO") and not proof.is_the_chief("Co CEO")
    team = "<h2>Management</h2>" + cards(("Ann Lee", "Co-Founder & CEO"), STAFF) + "<h2>Board of Directors</h2>" + cards(("Dana Cole", "President and CEO"), ("Kim Fox", "Co-Founder"))
    found = rules(team=team)
    assert (found.name, found.but) == ("Ann Lee", "found by rules alone") and not found.others


def test_the_former_chief_in_the_next_line_is_somebody_else():
    assert rules(team="<h1>Team</h1><p>Sales Manager</p><p>Bo Ray</p><p>CEO</p><p>Ann Lee</p><p>Former CEO Kim Fox</p>").name == "Ann Lee"


@pytest.mark.parametrize("line", ["Daglig leder: Guoqing Zhang", "Owner: Guoqing Zhang"])
def test_a_job_with_a_colon_and_a_rare_name(line):
    assert rules(about=f"<h1>About us</h1><p>We began in 1990.</p><p>{line}</p>").name == "Guoqing Zhang"


def test_a_customer_of_a_legal_page_with_two_titles():
    page = "<h1>Imprint</h1><p>Acme Ltd</p><p>Represented by: Ann Lee</p><p>info@acme.com</p><p>Dana Cole, Owner and Managing Director</p><p>Globex b.v.</p>"
    found = rules("acme.de", impressum=page)
    assert found.name == "Ann Lee" and not found.others


def test_her_company_is_a_group():
    for house in ("Globex Foods Group", "Initech Pumps group"):
        found = rules(team="<h2>Management</h2>" + cards(("Ann Lee", "Managing Director"), STAFF) + "<h2>Board of Directors</h2>" + cards(("Ann Lee", "Managing Director"), ("Dana Cole", "President and CEO", house)))
        assert found.name == "Ann Lee" and not found.others


@pytest.mark.parametrize("chair", ["Tim Roe", "Tim Lee-Roe"])
def test_a_person_is_no_heading_for_the_next_one(chair):
    """"Tim" is a team in Croatian. The board stands under its own heading, and not under the first of its members."""
    team = cards(("Ann Lee", "CEO"), STAFF) + "<h2>Board of Directors</h2>" + "".join(f"<div><h3>{name}</h3><p>{job}</p></div>" for name, job in ((chair, "Executive Chair"), ("Dana Cole", "President and CEO"), ("Ann Lee", "CEO"), ("Kim Fox", "Co-Founder")))
    found = rules(team=team)
    assert (found.name, found.but) == ("Ann Lee", "found by rules alone") and not {"Dana Cole", "Kim Fox"} & {one.name for one in found.others}


def test_a_title_in_two_lines_on_the_board():
    team = cards(("Ann Lee", "CEO"), STAFF) + "<h2>Board of Directors</h2>" + cards(("Tim Roe", "Former CEO and", "Executive Chairman"), ("Dana Cole", "President and CEO"), ("Ann Lee", "CEO"))
    found = rules(team=team)
    assert (found.name, found.but) == ("Ann Lee", "found by rules alone") and not found.others


@pytest.mark.parametrize("head", ["Zarząd P.O.H. Acme Bud", "Management Bud & Lee", "Direction Marie Acme"])
def test_a_heading_with_a_word_that_is_also_a_first_name(head):
    """Bud is a first name, and in Poland half of every builder's name."""
    assert rules(front=f"<h2>Address</h2><p>Musterstraße 1</p><h2>{head}</h2><p>Ann Lee – CEO</p><p>Bo Ray – Sales Manager</p>").name == "Ann Lee"


def test_a_menu_is_no_team():
    menu = "<ul><li><a href='/club'>Club</a></li><li><a href='/visit'>Visiting Jersey</a></li><li><a href='/partners'>Partners</a></li><li><a href='/management'>Management</a></li><li><a href='/rules'>Safeguarding</a></li></ul>"
    crew = cards(("Bo Ray", "Goalkeeper"), ("Tim Roe", "Defender"), ("Kim Fox", "Striker"))
    assert not rules(team=menu + "<h1>Squad</h1>" + crew)
    assert rules(team=menu + "<h1>Squad</h1>" + crew + cards(("Ann Lee", "Owner"))).name == "Ann Lee"
    assert rules(team="<h1>Team</h1>" + cards(("Ann Lee", "<a href='/ann'>CEO</a>"), STAFF)).name == "Ann Lee"           # a title may be a link as well


def test_partners_whose_cards_are_headings():
    team = "<h1>Ons team</h1>" + "".join(f"<h3>{name}, partner</h3><p>Telefoon 020 471100</p>" for name in ("Lodewijk Lee", "Ann Ray"))
    assert rules("acme.nl", team=team).name in ("Lodewijk Lee", "Ann Ray")


@pytest.mark.parametrize("contact", ["+46 240-88 262 ann.lee@poles.se", "ann@globex.ag", "www.globex-group.com", "globex.bank", "Tel. 0201 471100 AG"])
def test_a_line_with_an_address_is_no_company(contact):
    assert rules("acme.se", contact=f"<h2>Direct contact</h2><p>Group CEO</p><p>Ann Lee</p><p>{contact}</p><p>IT</p><p>Tomas Berg</p>").name == "Ann Lee"


def test_a_label_that_begins_with_a_first_name():
    """In a Turkish imprint "Adına İmtiyaz Sahibi" is whoever holds the licence, and Adina is a first name."""
    page = "<h1>Acme Dergisi</h1><p>Adına İmtiyaz Sahibi ve Sorumlu Yazı İşleri Müdürü</p><p>Ann Lee</p>"
    found = rules("acme.com.tr", kunye=page)
    assert "Adına İmtiyaz" not in [one.name for one in (found, *found.others)]
    assert "Bo Ray" not in [one.name for one in rules("acme.de", impressum="<h1>Impressum</h1><p>Acme GmbH</p><p>Ann Lee CEO, Bo Ray CFO</p>").others]


def test_a_long_menu_with_a_title_in_it():
    """From websites that nobody had seen before: "Special Initiatives" ran an institute, "Quick Links" was a founder, and "XI Consejo" a president."""
    crew = cards(("Dr Ann Lee", "Director"), ("Bo Ray", "Editor"), ("Kim Fox", "Fellow"))
    for menu in (["Study Center", "Center for Development", "Special Initiatives", "About", "The Institute", "CEO & Director’s Message", "Locations"], ["Misión", "Calendario", "Estatuto", "XI CONSEJO", "Presidente", "Secretario", "Tesorero"]):
        found = rules(team="<ul>" + "".join(f"<li><a href='/{at}'>{one}</a></li>" for at, one in enumerate(menu)) + "</ul><h1>People</h1>" + crew)
        assert found.name == "Ann Lee" and not found.others


def test_a_crew_that_stands_as_links_is_no_menu():
    crew = "".join(f"<p><a href='/{name[:3]}'>{name}</a></p><p><a href='/{name[:3]}'>{job}</a></p>" for name, job in (("Ann Lee", "CEO & Co-Founder"), ("Bo Ray", "Head of Sales"), ("Kim Fox", "CFO"), ("Tim Roe", "Engineer")))
    assert rules(team="<h1>Team</h1>" + crew).name == "Ann Lee"


def test_the_crew_begins_where_the_menu_ends():
    menu = "".join(f"<a href='/{one}'>{one}</a><br>" for one in ("Aktuelles", "Über uns", "Flusskrebse", "Kontakt", "English"))
    phone = "<p>Telefon +43 7242 211592</p><p>office@acme.at</p>"
    crew = "".join(f"<p><a href='#{name[:3]}'>{name}</a></p>{f'<p>{job}</p>' if job else ''}{phone}" for name, job in (("Ann Lee", "Geschäftsführerin"), ("Bo Ray", ""), ("Kim Fox", ""), ("Tim Roe", "")))
    for between in ("<h1>Über uns</h1><h2>Team</h2>", "<p>Über uns</p>", ""):
        found = rules("acme.at", ueber_uns=menu + between + crew)
        assert found.name == "Ann Lee" and not found.others


def test_titles_and_numbers_that_are_links_are_no_menu():
    """In Lithuania the names stood bare, and the title, the number and the address below each of them were links."""
    crew = "".join(f"<p>{name}</p><p><a href='tel:+37069'>{job}</a></p><p><a href='tel:+37069'>Tel. +370 699 27 212</a></p><p><a href='mailto:x'>office@acme.lt</a></p>" for name, job in (("Daumantas Lee", "Direktorius"), ("Edgaras Ray", "Vairuotojas"), ("Renata Fox", "Administratorė")))
    assert rules("acme.lt", kontaktai="<h1>Kontaktai</h1><p>Administracija</p>" + crew).name == "Daumantas Lee"
