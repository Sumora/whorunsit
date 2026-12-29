"""What a stranger tries in the first ten minutes, without a key: the maker's own website, and the largest companies. Every person and company in here is invented."""
import pytest
from made_up import Website, cards, links

from whorunsit import cli
from whorunsit.core import Proof
from whorunsit.find import Answer, whorunsit

STAFF = ("Bo Ray", "Co-Founder and COO", "Answers the mail.")


def rules(front="", **pages):
    return whorunsit("acme.com", reader=Website(front + links(*pages), **pages), model=None, register=False)


@pytest.mark.parametrize("life", ["Builds the software and the agent behind it.", "Founded the company in 2010.", "Leads the company from Berlin.", "Runs the studio and the shop.", "Writes software.", "She built the hotel with her family.", "A software engineer by training.",
                                  "Worked at a bank before.", "Ann joined the group in 2012.", "Has a PhD from the University of Oslo."])
def test_a_line_about_her_is_no_other_company(life):
    """A word such as "software" or "bank" below the title is not yet "Globex Power Group"."""
    found = rules(about=cards(("Ann Lee", "Co-Founder and CEO", life), STAFF))
    assert (found.name, found.job) == ("Ann Lee", "Co-Founder and CEO")


@pytest.mark.parametrize("house", ["Globex Power Group", "Bank of Globex", "Globex Ltd", "Foundation of Globex"])
def test_the_name_of_another_company_is_one(house):
    assert rules(about=cards(("Ann Lee", "CEO", house), STAFF)).name != "Ann Lee"


@pytest.mark.parametrize("head", ["Board of Directors", "Our Board", "Aufsichtsrat", "Conseil d'administration"])
def test_a_president_on_the_board_is_that_of_another_company(head):
    team = "<h2>Executives</h2>" + cards(("Ann Lee", "CEO"), ("Bo Ray", "CFO")) + f"<h2>{head}</h2>" + cards(("Dana Cole", "President and CEO"), ("Kim Fox", "Co-Founder"))
    found = rules(team=team)
    assert (found.name, found.but) == ("Ann Lee", "found by rules alone") and not found.others


def test_a_word_of_the_law_is_no_title(capsys):
    cli._show(Answer("acme.com", name="Ann Lee", job="Represented by", level="likely", but="found by rules alone", pages=(Proof("https://acme.com/imprint", "Represented by: Ann Lee"),)), None)
    cli._show(Answer("acme.com", name="Ann Lee", job="CEO", level="sure", pages=(Proof("https://acme.com/team", "Ann Lee | CEO"),)), None)
    said = capsys.readouterr().out.splitlines()
    assert said[0] == 'Ann Lee ("Represented by")' and "Ann Lee, CEO" in said


@pytest.mark.parametrize("label", ["Numéro de TVA", "Numéro de SIRET", "Partita Iva", "Kapitał Zakładowy", "Zarząd Przedsiębiorstwa", "Управителен Съвет", "Improving Lives", "Lenkijos Filialo"])
def test_a_label_of_a_legal_page_is_nobody(label):
    page = f"<p>Propriétaire : HOTEL ACME</p><p>1 rue de la Gare</p><p>{label} : FR 12</p>"
    assert whorunsit("acme.fr", reader=Website(links("mentions-legales"), at="https://acme.fr/", mentions_legales=page), model=None, register=False).name != label
    assert rules(team=cards((label, "Managing Director"), ("Bo Ray", "Sales"), ("Dana Cole", "Office")) + f"<p>And here: {label.lower()}.</p>").name != label


@pytest.mark.parametrize("name", ["Santtu Koskinen", "Peyman Balali", "Norihiko Tsukinowa", "Daumantas Gutauskas"])
def test_a_first_name_that_is_on_no_list(name):
    """People like these exist, and they are found all the same."""
    assert rules(team=cards((name, "Managing Director"), ("Bo Ray", "Sales"), ("Dana Cole", "Office"))).name == name


def test_a_founder_in_the_menu_of_a_legal_page():
    page = "<ul><li>A journey through our history</li><li>Company founder Robert Lee</li><li>Videos</li></ul><p>Acme GmbH</p>"
    assert not whorunsit("acme.de", reader=Website(links("legal-notice"), at="https://acme.de/", legal_notice=page), model=None, register=False)
    said = whorunsit("acme.fr", reader=Website(links("mentions-legales"), at="https://acme.fr/", mentions_legales="<p>Fondateur : Ann Lee</p>"), model=None, register=False)
    assert said.name == "Ann Lee"


@pytest.mark.parametrize("name", ["Ann Lee¹", "Ann Lee*", "Ann Lee²³"])
def test_a_footnote_is_no_part_of_a_name(name):
    assert rules(team=cards((name, "Managing Director"), ("Bo Ray", "Sales"), ("Dana Cole", "Office"))).name == "Ann Lee"
