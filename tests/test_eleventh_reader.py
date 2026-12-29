"""What an eleventh reader found. Every person and company in here is invented. `open_`: found, and not cured by cures.diff (old faults, or a decision that is not mine)."""
import re

import pytest
from made_up import Website, cards, links

from whorunsit.find import whorunsit

open_ = pytest.mark.xfail(reason="found by the eleventh reader and not cured", strict=True)


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


def about(*said, **more):
    return rules(about="<h1>About Acme</h1><p>We make pumps for houses and gardens.</p>" + "".join(f"<p>{one}</p>" for one in said), **more)


def imprint(*lines, site="acme.de", page="impressum", **more):
    return rules(site, **{page: "<h1>Impressum</h1><p>Acme, Rosenweg 12, 45130 Essen</p>" + "".join(f"<p>{line}</p>" for line in lines)}, **more)


def crew(*people):
    return "<h1>Our team</h1>" + cards(*people, KIM)


KIM = ("Kim Fox", "Accounts")
OLD = ["In the first years our CEO, Ann Lee, packed every pump herself.", "It all began when our CEO, Ann Lee, could not find a decent pump.", "The idea came to our founder and CEO, Ann Lee, on a farm in Kent.", "Our CEO, Ann Lee, started Acme in her garage in 2012."]


# H1: her card says "Founder", the story calls her "our CEO", and somebody else runs it today.

@pytest.mark.parametrize("said", OLD)
def test_h1_story_and_crew_on_one_page(said):
    page = f"<h1>About us</h1><p>{said}</p><h2>Our team</h2>" + cards(("Ann Lee", "Founder"), ("Bo Ray", "Managing Director"), KIM)
    assert rules(about=page).name == "Bo Ray"


@pytest.mark.parametrize("said", OLD)
def test_h1_the_crew_on_the_front_page(said):
    assert about(said, front="<h1>Acme</h1><h2>Our team</h2>" + cards(("Ann Lee", "Founder"), ("Bo Ray", "Managing Director"), KIM)).name == "Bo Ray"


def test_h1_three_pages_as_most_have_them():
    team = "<h1>Our people</h1>" + "".join(f"<p>{name}, {job}</p>" for name, job in (("Peter Ray", "Founder"), ("Emma Ray", "Managing Director"), ("Tim Webb", "Head of Sales")))
    assert about("The idea came to our founder and CEO, Peter Ray, on a farm in Kent.", team=team, imprint="<h1>Imprint</h1><p>Acme</p><p>Represented by: Emma Ray</p>").name == "Emma Ray"


@pytest.mark.parametrize("job", ["Managing Director", "Director"])
def test_h1_the_founder_has_left_and_the_director_has_not(job):
    assert about("Our CEO, Ann Lee, opened the works.", "Ann Lee left the company in 2021.", team=crew(("Ann Lee", "Founder"), ("Bo Ray", job))).name == "Bo Ray"


@pytest.mark.parametrize("said, people, name", [
    ("Ann Lee is the CEO of Acme.", (("Ann Lee", "Founder"), ("Bo Ray", "Managing Director")), "Ann Lee"), ("Our CEO, Bo Ray, has built pumps all his life.", (("Ann Lee", "Co-Founder"), ("Bo Ray", "Co-Founder")), "Bo Ray"),
    ("Our founder and CEO, Ann Lee, opened the works.", (("Bo Ray", "Owner"), ("Ann Lee", "Founder")), "Ann Lee")])
def test_h1_what_has_to_stay(said, people, name):
    assert about(said, team=crew(*people)).name == name


# H4: names of three words in a German sentence. 0.1.1 had "sagt X, Gründer von Acme" right.

@pytest.mark.parametrize("name", ["Nguyen Van An", "Pham Minh Duc", "Tjark Ole Hansen", "Hinnerk Jan Petersen", "Friedjof Karl Hansen", "Sevda Aylin Yildiz"])
def test_h4_the_first_word_belongs_to_the_name_in_german_too(name):
    assert rules("acme.de", ueber_uns=f"<h1>Über uns</h1><p>„Wir bauen, was uns gefällt“, sagt {name}, Gründer von Acme.</p>").name == name


def test_h4_a_nobleman_makes_no_german_sentence():
    assert about("Pham Minh Duc, founder of Acme, learned to build pumps with Ludwig von Hagen in Vienna.").name == "Pham Minh Duc"


@pytest.mark.parametrize("trade", ["Braumeister", "Architektin", "Fotografin", "Physiotherapeutin", "Landwirt", "Zahnärztin", "Goldschmiedin", "Kollegin"])
def test_h4_a_trade_is_still_none(trade):
    assert rules("acme.de", ueber_uns=f"<h1>Über uns</h1><p>„Wir bauen, was uns gefällt“, sagt {trade} Karl Brandt, Inhaber von Acme.</p>").name == "Karl Brandt"


# H5: "the company Globex" is not us.

@pytest.mark.parametrize("site, page, said", [("acme.com", "about", "Founded in 2015 by Bo Ray, the company Globex makes our pipes."), ("acme.de", "ueber_uns", "Gegründet 2015 von Karl Brandt, das Unternehmen Globex baut unsere Rohre.")])
def test_h5_the_company_with_another_name(site, page, said):
    assert not rules(site, **{page: f"<h1>Acme</h1><p>{said}</p>"})


@open_
@pytest.mark.parametrize("said", ["We work with Globex. Founded in 2015 by Bo Ray, the company makes pipes.", "Founded in 2015 by Bo Ray in York, the studio next door prints our labels."])
def test_h5_the_company_of_the_sentence_before(said):
    assert not about(said)


# H6: he founded it, and somebody else has it today.

@pytest.mark.parametrize("site, page, said", [
    ("acme.com", "about", "Founded in 2012 by Bo Ray, Acme is run by his daughter."), ("acme.com", "about", "Acme was founded in 2012 by Bo Ray and taken over by Globex in 2021."), ("acme.com", "about", "Acme was founded in 2012 by Bo Ray and merged with Globex in 2020."),
    ("acme.com", "about", "Acme was founded in 2012 by Bo Ray and is owned by the Globex Group."), ("acme.com", "about", "Acme was founded in 2012 by Bo Ray, and his daughter took over in 2020."),
    ("acme.fr", "a_propos", "Acme a été fondée en 2012 par Paul Blanc et reprise en 2021 par ses salariés."), ("acme.fr", "a_propos", "Fondée en 2012 par Paul Blanc, Acme est dirigée par sa fille."),
    ("acme.es", "quienes_somos", "Acme fue fundada en 2012 por Pablo Soto y está dirigida actualmente por su hija."), ("acme.es", "quienes_somos", "Fundada en 2012 por Pablo Soto, Acme forma parte del Grupo Globex."),
    ("acme.it", "chi_siamo", "Acme è stata fondata nel 2012 da Paolo Conti ed è guidata dalla figlia."), ("acme.it", "chi_siamo", "Fondata nel 2012 da Paolo Conti, Acme fa parte del Gruppo Globex."),
    ("acme.nl", "over_ons", "Acme werd in 2012 opgericht door Jan Bos en in 2021 overgedragen aan zijn dochter."), ("acme.nl", "over_ons", "Acme is in 2012 opgericht door Jan Bos en maakt deel uit van de Globex Groep.")])
def test_h6_the_same_sentence_says_who_has_it_now(site, page, said):
    assert not rules(site, **{page: f"<h1>Acme</h1><p>{said}</p>"})


@open_
@pytest.mark.parametrize("then", ["In 2021 the company was acquired by Globex.", "Today his daughter runs the business.", "Bo died in 2020, and we miss him every day."])
def test_h6_the_next_paragraph_says_it(then):
    assert not about("Acme was founded in 2012 by Bo Ray.", then)


# H8: whoever only keeps the website, by the words of the line itself or of his own card.

@pytest.mark.parametrize("line", ["Directeur de la publication : Paul Blanc, directeur de la communication", "Responsable de la publication : Paul Blanc, responsable marketing", "Directeur de la publication : Paul Blanc (directeur technique)"])
def test_h8_the_publisher_has_a_department(line):
    assert not imprint(line, site="acme.fr", page="mentions_legales")


def test_h8_the_same_in_english():
    assert not imprint("Responsible for the content of this website: Kim Ray, Marketing Manager", site="acme.com", page="imprint")


def test_h8_his_card_says_it():
    team = "<h1>Notre équipe</h1>" + cards(("Paul Blanc", "Responsable marketing"), ("Kim Fox", "Comptable"), ("Luc Girard", "Atelier"))
    assert not imprint("Directeur de la publication : Paul Blanc", site="acme.fr", page="mentions_legales", equipe=team)


@pytest.mark.parametrize("line, name", [("Directeur de la publication : Paul Blanc", "Paul Blanc"), ("Directrice de la publication : Julie Morel, Présidente", "Julie Morel"), ("Directrice de la publication : Julie Morel, directrice générale et directrice marketing", "Julie Morel"),
                                        ("Directeur de la publication : Jean Dupont, maire", "Jean Dupont")])
def test_h8_a_publisher_who_may_run_it_stays(line, name):
    assert imprint(line, site="acme.fr", page="mentions_legales").name == name


# Not cured. H2, H3: a card or a legal line that says less hides the sentence that says it all.

@open_
@pytest.mark.parametrize("people", [(("Bo Ray", "Founder"),), (("Tim Roe", "Partner"), ("Dana Cole", "Partner"))])
def test_h2_the_website_says_who_the_ceo_is(people):
    assert about("Our CEO, Ann Lee, has led Acme since 2019.", team=crew(*people)).name == "Ann Lee"


@open_
@pytest.mark.parametrize("site, law, line, page, said, name", [("acme.fr", "mentions_legales", "Directeur de la publication : Paul Blanc", "a_propos", "Notre gérante, Julie Morel, fabrique des pompes depuis douze ans.", "Julie Morel"),
                                                               ("acme.de", "impressum", "Redaktionell verantwortlich: Tim Koch", "ueber_uns", "Unsere Geschäftsführerin Mia Wolf führt das Haus seit 2015.", "Mia Wolf")])
def test_h3_the_publisher_hides_the_chief(site, law, line, page, said, name):
    assert imprint(line, site=site, page=law, **{page: f"<h1>Acme</h1><p>{said}</p>"}).name == name


# H7

@open_
def test_h7_acme_co_is_no_daughter_of_acme():
    assert about("Ann Lee is the founder of Acme Co. and a member of the guild.").name == "Ann Lee"


# H9: the cure of River COX lets the department in again.

def test_h9_a_department_with_a_line_of_its_own():
    assert not rules("acme.fr", equipe="<h1>Notre équipe</h1><p>Le pôle travaux et le pôle études.</p>" + cards(("Pôle MOE", "Directeur"), ("Kim Fox", "Comptable")))


# H10: two labels in one line. 0.1.1 took who stands behind the last one. Nobody can tell in such a line where the first name ends: "Karl Brandt Tel: 0201".

@pytest.mark.parametrize("site, page, line, name", [("acme.de", "impressum", "Geschäftsführer: Karl Brandt – Prokurist: Tim Koch", "Karl Brandt"), ("acme.de", "impressum", "Geschäftsführer: Karl Brandt, Handelsregister: Essen HRB 1234", "Karl Brandt"),
                                                    ("acme.com", "imprint", "Managing Director: Ann Lee, Company Secretary: Tim Roe", "Ann Lee"), ("acme.fr", "mentions_legales", "Gérant : Paul Blanc, Photographies : Luc Girard", "Paul Blanc")])
def test_h10_the_name_behind_the_second_label(site, page, line, name):
    assert not imprint(line, site=site, page=page) and imprint(re.split(r",| –", line)[0], site=site, page=page).name == name


# H11: the practice manager, beside doctors who own the practice. In the public version too.

@open_
@pytest.mark.parametrize("title", ["Practice Owner", "Clinic Owner", "Practice Principal"])
def test_h11_the_owner_of_the_practice(title):
    assert rules(team="<h1>Meet the team</h1>" + cards(("Linda Frost", "Practice Manager"), ("Dr Helen Carr", title), ("Joe Lattimer", "Dental Nurse"))).name == "Helen Carr"


@open_
def test_h11_a_surgery_with_partners():
    team = "<h1>Our team</h1><h2>GP Partners</h2><h3>Dr Helen Carr</h3><p>GP Partner</p><h3>Dr Sunil Mehta</h3><p>GP Partner</p><h2>Management</h2><h3>Linda Frost</h3><p>Practice Manager</p>"
    found = rules(our_team=team)
    assert not found or found.name != "Linda Frost"


# H12: what stands in an imprint and is no person, or not ours. In the public version too.

@open_
@pytest.mark.parametrize("line", ["Zahnarztpraxis Dr. Karl Brandt", "Malerbetrieb Karl Brandt", "Elektro Karl Brandt", "Physiotherapie Karl Brandt"])
def test_h12_the_business_is_no_part_of_his_name(line):
    assert rules("acme.de", impressum=f"<h1>Impressum</h1><h2>Angaben gemäß § 5 DDG</h2><p>{line}<br>Rosenweg 12<br>45130 Essen</p>").name == "Karl Brandt"


@open_
def test_h12_the_mayor_does_not_run_the_school():
    lines = "Das Gymnasium am Stadtwald ist eine öffentliche Schule. Vertreten durch den Schulleiter Martin Feldkamp.", "Schulträger: Stadt Neuhausen, vertreten durch Oberbürgermeister Jens Kaltenbach"
    assert "Kaltenbach" not in imprint(*lines, site="gymnasium-am-stadtwald.de").name


@open_
def test_h12_a_cooperative_is_no_person():
    found = rules("acme.es", equipo_directivo="<h1>Equipo directivo</h1>" + cards(("Mercedes Lozano", "Directora"), ("Rosa Montalbán", "Secretaria")), aviso_legal="<h1>Aviso legal</h1><p>Titular: Sociedad Cooperativa de Enseñanza San Isidro, CIF F45001234</p>")
    assert found.name == "Mercedes Lozano"


# What her random websites showed afterwards.

@pytest.mark.parametrize("site, page, law, said, line, name", [
    ("acme.com", "about", "imprint", "“We build what we like,” says Sarah Young, CEO of Acme.", "Responsible for the content of this website: Simon Young", "Sarah Young"),
    ("acme.fr", "a_propos", "mentions_legales", "Chloé Rousseau, présidente d'Acme, vit à Lyon.", "Directrice de la publication : Camille Rousseau", "Chloé Rousseau")])
def test_two_of_one_family_with_one_initial(site, page, law, said, line, name):
    """Sarah's title went to Simon."""
    assert rules(site, **{page: f"<h1>Acme</h1><p>{said}</p>", law: f"<h1>Imprint</h1><p>Acme</p><p>{line}</p>"}).name == name


def test_father_and_son_on_one_page():
    found = rules(team="<h1>Our team</h1>" + cards(("Karl Brandt", "Founder"), ("Klaus Brandt", "Managing Director"), ("Kim Fox", "Accounts")))
    assert found.name == "Klaus Brandt" and [one.name for one in found.others] == ["Karl Brandt"]


def test_a_founder_of_an_old_house_who_has_a_job_there():
    found = rules("acme.es", front="<p>Empresa familiar desde 1965</p><h2>Nuestro equipo</h2>" + cards(("Pablo Gil", "Gerente"), ("Marta Soto", "Contable")), quienes_somos="<h1>Quiénes somos</h1><p>Pablo Gil, fundador de Acme, vive en Madrid.</p>")
    assert (found.name, found.job) == ("Pablo Gil", "Gerente")


def test_a_title_that_goes_on_in_the_next_line():
    """A winery in the sixth test: "Director of", and below it "Winemaking"."""
    page = "".join(f"<div><h3>{name}</h3><p>{job}</p><p>{rest}</p></div>" for name, job, rest in (("Bo Ray", "Director of", "Winemaking"), ("Kim Fox", "VP of", "Development"), ("Tim Roe", "Cellar", "")))
    assert not rules(team="<h1>Our team</h1>" + page)


# What was wrong on the 670 real websites of the sixth test, told with invented people.

def test_the_sample_crew_of_a_website_kit():
    kit = "<h1>About us</h1><p>Write one or two paragraphs describing your product or services. To be successful your content needs to be useful to your readers.</p><p>Start with the customer – find out what they want and give it to them.</p>"
    crew_ = "<p>Bo Ray, CEO</p><p>Founder and chief visionary, Bo is the driving force behind the company.</p>"
    assert not rules(about=kit + crew_) and rules(about="<h1>About us</h1>" + crew_).name == "Bo Ray"
    latin = "<p>Eu non diam phasellus vestibulum lorem. Excepteur sint occaecat cupidatat non proident, suntin culpa qui officia deserunt mollit anim.</p>"
    assert not rules(about="<h1>About us</h1>" + 3 * f"<h3>Support</h3>{latin}" + "<p>Bo Ray CEO</p>")


def test_what_he_says_about_his_work_ends_his_card():
    """"Tarik" and "Beltran" stood in two lines, so nobody knew them for a name, and the next one got the job."""
    life = "To see to it that our customers sleep well I lead our team, and I have done so for the last eleven years, first in a small office and now in this one."
    page = f"<h1>Quiénes somos</h1><div><h3>Qwx</h3><p>Zrt</p><p>Gerente</p><p>{life}</p><h3>Lina Gil</h3><p>Líder de cartera</p><p>{life}</p></div>"
    assert not rules("acme.es", quienes_somos=page)


def test_the_title_of_a_deputy_stands_between():
    page = "<h1>Zarząd</h1><div><p>Prezes Zarządu</p><p>dr n. hum. Xqa Zwr – Vtr</p><p>Wiceprezes Zarządu</p><p>mgr Renata Nowak</p></div>"
    assert not rules("acme.pl", zarzad=page)


def test_the_chair_of_the_board_in_the_register():
    from whorunsit import core
    from whorunsit.registers import Officer
    board = [Officer(name, job, False, "ARES", "https://ares.gov.cz/x", "Acme a.s.") for name, job in (("Josef Dvořák", "Člen představenstva"), ("Jan Novák", "Místopředseda představenstva"), ("Petr Malý", "Předseda představenstva"))]
    assert [one.name for one in core.with_register([], board, "Acme a.s.")] == ["Petr Malý"]
    assert not core.with_register([], board[:2], "Acme a.s.") and [one.name for one in core.with_register([], board[:1], "Acme a.s.")] == ["Josef Dvořák"]


def test_the_president_of_the_board_and_the_executive_director():
    page = "<h1>Our people</h1><div><p>Ann Lee</p><p>Executive Director</p></div><h2>Board of Directors</h2><h3>PRESIDENT</h3><p>Dana Cole</p><h3>TREASURER</h3><p>Kim Fox</p>"
    assert rules(team=page).name == "Ann Lee"


def test_four_chief_executives_are_guests():
    page = "<h1>Acme</h1><h2>Industry Leaders</h2>" + cards(("Ann Lee", "CEO"), ("Bo Ray", "Chief Executive Officer"), ("Dana Cole", "CEO & Co-Founder"), ("Tim Roe", "CEO"), ("Kim Fox", "Event Manager"))
    assert not rules(front=page)


def test_who_stands_for_the_house_where_the_website_is_kept():
    law = "<h1>Mentions légales</h1><h2>Éditeur</h2><p>Acme SAS</p>{}<h2>Hébergeur :</h2><p>Globex SNC</p><p>Représentée par Paul Blanc, en qualité de dirigeant</p>"
    assert not rules("acme.fr", mentions_legales=law.format("")) and rules("acme.fr", mentions_legales=law.format("<p>Représentée par Julie Morel, en qualité de dirigeante</p>")).name == "Julie Morel"


@pytest.mark.parametrize("site, page, people, name", [
    ("acme.nl", "over_ons", (("Anna Smit", "Directievoorzitter"), ("Jan Bakker", "Directeur"), ("Kim Vos", "Projectleider")), "Anna Smit"),
    ("acme.com", "team", (("Peter Roe", "Board Member"), ("Founder and CEO – Globex Biologics", "Board Member – Acme"), ("Ann Lee", "CEO")), "Ann Lee")])
def test_a_title_and_a_company_we_did_not_know(site, page, people, name):
    assert rules(site, **{page: "<h1>Team</h1>" + cards(*people)}).name == name


LONG = "We began in a garage with one pump and no idea of how many people would want one, and today we build them for half the country and still answer every letter."


@pytest.mark.parametrize("page, name", [
    (f"<h2>Our founders</h2><p>{LONG}</p><p>Ann Lee</p><p>Bo Ray</p>", "Ann Lee"), (f"<h2>Geschäftsführung</h2><p>{LONG}</p><p>Mia Wolf</p><p>Karl Brandt</p>", "Mia Wolf"),
    (f"<div><h3>Ann Lee</h3><p>CEO</p><p>{LONG}</p></div><div><h3>Bo Ray</h3><p>Sales Manager</p><p>{LONG}</p></div>", "Ann Lee"),
    (f"<div><p>CEO</p><h3>Ann Lee</h3><p>{LONG}</p></div><div><p>Sales Manager</p><h3>Bo Ray</h3><p>{LONG}</p></div>", "Ann Lee")])
def test_a_long_text_between_that_changes_nothing(page, name):
    assert rules(team="<h1>About Acme</h1>" + page).name == name


def test_a_short_name_at_the_end_of_a_sentence():
    """"Lee. We" was taken for somebody else."""
    assert rules(about="<h1>About us</h1><p>Acme was founded in 2019 by Ann Lee. We build pumps.</p>").name == "Ann Lee"


def test_whoever_owns_a_task_beside_two_chiefs():
    page = "<h1>Support</h1><h2>Roadmap</h2><p>Faster answers</p><p>Owner: Tim Roe</p>"
    found = rules(about="<h1>About us</h1>" + cards(("Ann Lee", "Co-CEO, Co-founder"), ("Bo Ray", "Co-CEO, Co-founder"), ("Kim Fox", "Accounts")), our_team=page)
    assert found.name == "Ann Lee" and [one.name for one in found.others] == ["Bo Ray"]
