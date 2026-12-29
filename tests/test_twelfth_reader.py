"""What a twelfth reader found: where cures for a few real websites reached too far. Every person and company in here is invented. `open_`: found, and left as it is."""
import pytest
from made_up import Website, cards, links

from whorunsit.find import whorunsit

open_ = pytest.mark.xfail(reason="found by the twelfth reader and not cured", strict=True)


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


def crew(*people, head="Our team"):
    return f"<h1>{head}</h1>" + "".join(f"<div><h3>{who}</h3>" + "".join(f"<p>{line}</p>" for line in lines) + "</div>" for who, *lines in people)


def law(site, page, *lines):
    return rules(site, **{page: "<h1>Impressum</h1><p>Acme</p>" + "".join(f"<p>{line}</p>" for line in lines)})


KIM = ("Kim Fox", "Accounts")


# 1. Our own long name on her card makes her the chief of a daughter, and whoever stands beside her gets the answer.

@pytest.mark.parametrize("site, title, other", [
    ("acme.com", "Managing Director, Acme Pumps Ltd", "Director"), ("acme.com", "Chief Executive, Acme Pumps Ltd", "Founder"), ("acme.com", "Chief Executive Officer - Acme Pumps Limited", "Partner"),
    ("acme.de", "Geschäftsführerin Acme Pumpen GmbH", "Betriebsleiter"), ("acme.de", "Geschäftsführerin der Acme Pumpen GmbH", "Gründer"), ("acme.fr", "Gérante, Acme Travaux SARL", "Associé")])
def test_1_her_card_has_our_long_name(site, title, other):
    assert rules(site, team=crew(("Ann Lee", title), ("Bo Ray", other), KIM)).name == "Ann Lee"


@pytest.mark.parametrize("said", ["Ann Lee is the founder and managing director of Acme Pumps Ltd.", "“We build what we like,” says Ann Lee, CEO of Acme Pumps Ltd."])
def test_1_a_sentence_with_our_long_name(said):
    assert rules(about=f"<h1>About us</h1><p>{said}</p>").name == "Ann Lee"


# 2. Two labels in one line, and no sign between the name and the second one.

@pytest.mark.parametrize("site, page, line", [
    ("acme.de", "impressum", "Inhaber: Karl Brandt Tel.: 0201 47110 Fax: 0201 47111"), ("acme.de", "impressum", "Geschäftsführer: Karl Brandt Sitz: Essen"), ("acme.de", "impressum", "Geschäftsführer: Karl Brandt HRB: 1234"),
    ("acme.de", "impressum", "Geschäftsführer: Karl Brandt USt-IdNr.: DE123456789"), ("acme.fr", "mentions_legales", "Gérant : Karl Brandt Siret : 123 456 789 00012"), ("acme.com", "imprint", "Managing Director: Karl Brandt Registered Office: 12 Rose Street"),
    ("acme.it", "note_legali", "Titolare: Karl Brandt Partita IVA: 01234567890"), ("acme.es", "aviso_legal", "Titular: Karl Brandt NIF: 12345678Z"), ("acme.nl", "colofon", "Eigenaar: Karl Brandt Telefoon: 020 1234567")])
def test_2_the_next_label_is_no_part_of_his_name(site, page, line):
    found = law(site, page, line)
    assert not found or found.name == "Karl Brandt"


@pytest.mark.parametrize("site, page, line, name", [
    ("acme.de", "impressum", "Inhaber: Elektro Brandt, Ansprechpartner: Karl Brandt", "Karl Brandt"), ("acme.fr", "mentions_legales", "Gérant : Menuiserie Blanc, représentée par : Paul Blanc", "Paul Blanc"),
    ("acme.es", "aviso_legal", "Titular: Talleres Soto, Administrador: Pablo Soto", "Pablo Soto"), ("acme.it", "note_legali", "Titolare: Pizzeria Conti, Amministratore: Paolo Conti", "Paolo Conti"),
    ("acme.nl", "colofon", "Eigenaar: Bakkerij Bos, Directeur: Jan Bos", "Jan Bos")])
def test_2_the_firm_stands_before_the_person(site, page, line, name):
    assert law(site, page, line).name == name


# 3. The president runs the company, and a board stands further down.

def test_3_a_president_above_the_board():
    page = crew(("Ann Lee", "President"), ("Bo Ray", "Executive Director"), KIM, head="Leadership") + "<h2>Board of Directors</h2>" + cards(("Dana Cole", "Chair"), ("Tim Roe", "Member"))
    assert rules(leadership=page).name == "Ann Lee"


def test_3_a_board_with_a_president_and_two_executive_directors():
    assert rules("acme.co.jp", management=crew(("Kenji Sato", "President"), ("Hiroshi Tanaka", "Executive Director"), ("Yuki Mori", "Executive Director"), head="Board of Directors")).name == "Kenji Sato"


# 4. A principal who owns the firm, or heads the school.

@pytest.mark.parametrize("others", [("Associate", "Associate"), ("Senior Associate", "Associate"), ("Teaching Associate", "Learning Associate"), ("Sales Associate", "Sales Associate")])
def test_4_a_principal_with_associates(others):
    assert rules(people=crew(("Ann Lee", "Principal"), ("Bo Ray", others[0]), ("Tim Roe", others[1]), KIM, head="People")).name == "Ann Lee"


@pytest.mark.parametrize("line", ["Become a Partner", "Community Partner", "Partner"])
def test_4_a_line_of_the_menu(line):
    assert rules(front=f"<h1>Acme Academy</h1><p>{line}</p>", staff=f"<h1>Our staff</h1><p>{line}</p>" + cards(("Ann Lee", "Principal"), ("Bo Ray", "Vice Principal"), KIM)).name == "Ann Lee"


# 5. The title goes on in the next line, with our own name.

@pytest.mark.parametrize("site, page, title, below", [("acme.com", "team", "Founder &amp; CEO of", "Acme"), ("acme.com", "about", "Owner of", "Acme"), ("acme.de", "ueber_uns", "Geschäftsführerin der", "Acme GmbH"), ("acme.fr", "a_propos", "Fondatrice et gérante de", "Acme"),
                                                      ("acme.es", "equipo", "Directora General de", "Acme"), ("acme.nl", "over_ons", "Eigenaar van", "Acme")])
def test_5_our_name_in_the_next_line(site, page, title, below):
    assert rules(site, **{page: f"<h1>About me</h1><div><h3>Ann Lee</h3><p>{title}<br>{below}</p></div>"}).name == "Ann Lee"


# 6. Our own crew under "industry experts".

@pytest.mark.parametrize("head", ["Our industry experts", "Meet the industry experts", "Industry experts", "Led by industry experts"])
def test_6_our_own_experts(head):
    assert rules(about=f"<h1>About Acme</h1><h2>{head}</h2>" + cards(("Ann Lee", "Founder & CEO"), ("Kim Fox", "Consultant"))).name == "Ann Lee"


# 7. The job, a long text, the name.

LONG = "We began in a garage with one pump and no idea of how many people would want one, and today we build them for half the country and still answer every letter."


@pytest.mark.parametrize("page", [
    "".join(f"<div><p>{job}</p><p>{LONG}</p><h3>{name}</h3></div>" for job, name in (("Owner", "Ann Lee"), ("Accounts", "Kim Fox"), ("Workshop", "Tim Roe"))), f"<h2>Managing Director</h2><p>{LONG}</p><h3>Ann Lee</h3>",
    f"<p>Owner</p><p>{LONG}</p><h3>Ann Lee</h3><p>Phone 0113 496 0000</p>", "<div><p>President &amp; CEO</p><p>Vice Chair of the Board</p><p>Ann Lee</p></div><div><p>Chief Financial Officer</p><p>Kim Fox</p></div>"])
def test_7_her_name_stands_below(page):
    assert rules(about="<h1>About us</h1>" + page).name == "Ann Lee"


# 8. A heading that begins like that of the host.

@pytest.mark.parametrize("site, head, line, name", [
    ("webdesign-brandt.de", "Webdesign Brandt", "Inhaber: Karl Brandt", "Karl Brandt"), ("acme.de", "Hosting &amp; Webdesign Acme GmbH", "Geschäftsführer: Karl Brandt", "Karl Brandt"), ("acme.fr", "Conception et édition du site", "Gérant : Paul Blanc", "Paul Blanc"),
    ("acme.com", "Credit Union Acme", "Chief Executive: Ann Lee", "Ann Lee"), ("acme.fr", "Hébergement", "Directeur de la publication : Paul Blanc", "Paul Blanc")])
def test_8_no_heading_of_the_host(site, head, line, name):
    assert rules(site, **{{"de": "impressum", "fr": "mentions_legales", "com": "imprint"}[site.rpartition(".")[2]]: f"<h1>Impressum</h1><h2>{head}</h2><p>Rosenweg 12, 45130 Essen</p><p>{line}</p>"}).name == name


# 9. The next words may say who has it now. (before/ had more of these, 0.1.1 none.) Whoever cannot tell "part of a trade union" from "part of Globex" names nobody.

@pytest.mark.parametrize("site, page, said, name", [
    ("acme.com", "about", "Founded in 2012 by Paul Blanc, Acme makes left-handed scissors.", "Paul Blanc"), ("acme.com", "about", "Founded in 2012 by Paul Blanc, the company Acme builds pumps for gardens.", "Paul Blanc"),
    ("acme.fr", "a_propos", "Fondée en 2012 par Paul Blanc, Acme fait partie des leaders du marché de la pompe.", ""), ("acme.it", "chi_siamo", "Fondata nel 2012 da Paul Blanc, Acme fa parte di Confindustria.", ""),
    ("acme.es", "quienes_somos", "Acme fue fundada en 2012 por Paul Blanc y actualmente cuenta con doce empleados.", ""), ("acme.nl", "over_ons", "Acme werd in 2012 opgericht door Paul Blanc en maakt deel uit van een netwerk van vakmensen.", "")])
def test_9_nobody_has_taken_over(site, page, said, name):
    assert rules(site, **{page: f"<h1>Acme</h1><p>{said}</p>"}).name == name


# 10. Trades that the list of endings does not know. (before/ had these right.)

@pytest.mark.parametrize("trade", ["Gastronom", "Hebamme", "Chirurgin", "Visionär", "Kapitän", "Diplom-Ökonom", "Barista"])
def test_10_a_trade_is_no_first_name(trade):
    assert rules("acme.de", ueber_uns=f"<h1>Über uns</h1><p>„Wir bauen, was uns gefällt“, sagt {trade} Karl Brandt, Inhaber von Acme.</p>").name == "Karl Brandt"


# 11. The chair of a Czech cooperative, an association and an a.s. with one board.

@pytest.mark.parametrize("chair, member", [("Předseda družstva", "Člen představenstva"), ("Předseda správní rady", "Člen správní rady"), ("Předseda výboru", "Člen výboru")])
def test_11_a_chair_of_another_board(chair, member):
    from whorunsit import core
    from whorunsit.registers import Officer
    board = [Officer(name, job, False, "ARES", "https://ares.gov.cz/x", "Acme a.s.") for name, job in (("Petr Malý", chair), ("Josef Dvořák", member))]
    assert [one.name for one in core.with_register([], board, "Acme a.s.")] == ["Petr Malý"]


# 12. A middle initial. 0.1.1 and before/ named nobody, now/ says "Ann B".

@pytest.mark.parametrize("site, page, said, name", [("acme.com", "about", "Acme was founded in 2012 by Ann B. Lee.", "Ann B. Lee"), ("acme.nl", "over_ons", "Acme werd in 2012 opgericht door Jan P. Bos.", "Jan P. Bos")])
def test_12_a_middle_initial_ends_no_sentence(site, page, said, name):
    found = rules(site, **{page: f"<h1>Acme</h1><p>{said}</p>"})
    assert not found or found.name == name


# Found and not cured.

@open_
def test_open_the_crowd_of_chief_executives_is_still_named():
    """CHANGELOG: "Four chief executives on one page are guests". Only under a heading the word list knows: `proof.settle` takes them from `seen`, which the rule does not touch."""
    five = cards(("Bo Ray", "CEO"), ("Tim Roe", "Chief Executive Officer"), ("Dana Cole", "CEO & Co-Founder"), ("Max Cole", "CEO"), ("Kim Fox", "CEO"))
    assert not rules(about="<h1>About the summit</h1><h2>On stage</h2>" + five)


@open_
def test_open_our_ceo_of_today_has_founder_on_her_card():
    found = rules(about="<h1>About</h1><p>Our CEO, Ann Lee, leads a crew of twelve.</p>", team=crew(("Ann Lee", "Founder"), ("Bo Ray", "Managing Director"), KIM))
    assert found.name == "Ann Lee"


@pytest.mark.parametrize("site, page, line", [("acme.de", "team", "Geschäftsführer – Tjark Harmsen"), ("acme.fr", "equipe", "Gérant – Tugdual Kerleo")])
def test_a_dash_before_a_name_on_no_list(site, page, line):
    assert rules(site, **{page: f"<h1>Team</h1><p>{line}</p><p>Office – Kim Fox</p>"}).name == line.partition(" – ")[2]


@pytest.mark.parametrize("people", [
    (("Ann", "Founder & CEO"), ("Bo Ray", "Designer"), ("Tim Roe", "Developer")), (("Bo Ray", "Designer"), ("Tim Roe", "Developer"), ("Ann", "Founder & CEO"))])
def test_a_first_name_alone_keeps_her_title(people):
    """The hardest reader of the documents: Bo Ray became "Founder & CEO", though his own card says Designer."""
    assert not rules(team="<h1>Our team</h1>" + "".join(f"<p>{name}</p><p>{job}</p>" for name, job in people))
    assert not rules(team="<h1>Our team</h1>" + cards(*people))
    assert rules(team="<h1>Our team</h1>" + "".join(f"<p>{name}</p><p>{job}</p>" for name, job in (("Ann Lee", "Founder & CEO"), *people[1:]))).name == "Ann Lee"
