"""What a hundred strangers saw without a key on 130 websites that they know: the wrong names, the odd ones behind an "or", and the chiefs who stood plainly on a page that was read.
One test for each general cause; every one of them fails on the state of 28 December 2026, 23:37. Every person and company in here is invented."""
import json

import pytest
from made_up import HOME, Website, cards, links
from made_up import page as whole_page

from whorunsit import lines, registers, titles
from whorunsit.find import whorunsit
from whorunsit.web import Page


def rules(site="acme.com", front="", title="Acme", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", title=title, **pages), model=None, register=False)


def team(*people):
    return rules(team="<h1>Our team</h1>" + cards(("Kim Fox", "Accounts"), *people, ("Tim Roe", "Support")))


def names(answer):
    return [answer.name, *(one.name for one in answer.others)]


# Missed: what the website says for machines.

def machines(**says):
    return f"<script type='application/ld+json'>{json.dumps({'@context': 'https://schema.org', '@type': 'Organization', 'name': 'Acme', 'url': HOME} | says)}</script>"


@pytest.mark.parametrize("says, name, job", [
    ({"founder": {"@type": "Person", "name": "Ann Lee"}}, "Ann Lee", "Founder"), ({"founders": [{"@type": "Person", "name": "Ann Lee", "jobTitle": "CEO"}, {"@type": "Person", "name": "Bo Ray", "jobTitle": "CTO"}]}, "Ann Lee", "CEO"),
    ({"founder": {"@type": "Person", "name": "Bo Ray"}, "employee": [{"@type": "Person", "name": "Kim Fox", "jobTitle": "Designer"}, {"@type": "Person", "name": "Ann Lee", "jobTitle": "Founder & CEO"}]}, "Ann Lee", "Founder & CEO")])
def test_the_founders_and_the_crew_in_schema_org(says, name, job):
    """The model gets these lines, the rules never did. One website of ten that people of this trade know has them."""
    found = rules(front="<h1>Acme</h1><p>We make pumps.</p>" + machines(**says))
    assert (found.name, found.job) == (name, job)


def test_somebody_elses_founder_in_schema_org():
    other = json.dumps({"@type": "Review", "author": {"@type": "Person", "name": "Bo Ray", "jobTitle": "CEO"}, "itemReviewed": {"@type": "Organization", "name": "Globex", "founder": {"@type": "Person", "name": "Dana Cole"}}})
    assert not rules(front=f"<h1>Acme</h1><script type='application/ld+json'>{other}</script>")
    assert rules(front="<h1>Acme</h1>" + machines(founder={"@type": "Person", "name": "Bo Ray"}), team="<h1>Our team</h1>" + cards(("Ann Lee", "CEO"), ("Kim Fox", "Accounts"))).others == ()


# Missed: sentences that cannot be misread.

@pytest.mark.parametrize("said, name", [
    ("Listen to our CEO, Ann Lee, talk about the perils of growing fast.", "Ann Lee"), ("Selected interviews with our founder and CEO, Ann Lee:", "Ann Lee"), ("Ann Lee is the founder and CEO of Acme. She worked at a bank before.", "Ann Lee"),
    ("Acme CEO Ann Lee shares how the open source community has worked with the parliament.", "Ann Lee"), ("Founded by Ann Lee in 2019, Acme builds pumps for the whole world.", "Ann Lee"),
    ("Acme was founded as a one-woman firm in 2019 by Ann Lee, a maker and inventor.", "Ann Lee"), ("The founders of Acme, from left to right: Ann Lee, Bo Ray, and Dana Cole.", "Ann Lee"), ("Our founders Ann Lee and Bo Ray, pictured with a dog.", "Ann Lee")])
def test_a_sentence_that_cannot_be_misread(said, name):
    assert rules(about=f"<h1>About Acme</h1><p>We make pumps.</p><p>{said}</p>").name == name


@pytest.mark.parametrize("said, job", [
    ("Ann is the founder of Pump Home, and one of the co-founders of Acme. She sees pumps as the key to the open and private home that everyone deserves, and has built them since 2013.", "co-founder"),
    ("Ann has a history of talks that change how the pump trade thinks of itself, and has had a hand in each of its big ideas of the last ten years. She’s the founder, CEO, and chair of Acme.", "CEO")])
def test_her_name_as_a_heading_and_then_only_she(said, job):
    page = f"<h1>About Acme</h1><h2>Meet the Acme team</h2><div><h3>Ann Lee</h3><p>{said}</p></div><div><h3>Kim Fox</h3><p>Kim is a software engineer, best known for his work on libraries for old pumps, and began at Acme by writing the core of our program anew.</p></div>"
    found = rules(about=page)
    assert found.name == "Ann Lee" and job.lower() in found.job.lower()


@pytest.mark.parametrize("said", ["Our customer Globex was founded by Bo Ray in 2019 and buys our pumps.", "Globex, founded in 2019 by Bo Ray, is one of our customers.", "Our CEO is always there for you. Bo Ray from Globex said so.", "Acme was founded in 1974 by Bo Ray.",
                                  "Speechwriter for our CEO, and a friend of Bo Ray.", "“Acme has saved our CEO Bo Ray a week of work.”"])
def test_a_sentence_about_somebody_else(said):
    assert not rules(about=f"<h1>About Acme</h1><p>We make pumps.</p><p>{said}</p>")


def test_the_founders_of_long_ago_on_the_page_of_the_past():
    assert not rules(history="<h1>Our history</h1><h2>2007</h2><p>Our founders Bo Ray and Tim Roe decide that they are fed up with dull pumps, so they build their own.</p>")


# Missed: cards.

@pytest.mark.parametrize("title", ["CEO of Acme. Builds the pumps and studies the market that pays for them.", "Founder & CEO. Builds the pumps, and Kim Fox counts what they bring."])
def test_a_sentence_behind_the_title_on_the_same_line(title):
    assert team(("Ann Lee", title)).name == "Ann Lee"


@pytest.mark.parametrize("title", ["Owner. Globex Foods.", "Head of Sales. Loves the sea and the pumps that move it."])
def test_a_company_behind_the_title_on_the_same_line(title):
    assert not team(("Bo Ray", title))


def test_one_paragraph_for_each_of_the_crew():
    page = "<h1>About</h1><h2>Meet our staff!</h2><p>Ann Lee, Founder, President (she/her) What she does: runs the place. Where she lives: Leeds. What she likes when she is not working: cooking, walks, and orchids, of which she has far too many.</p>" \
           "<p>Kim Fox, Accounts (he/him) What he does: counts. Where he lives: York. What he likes when he is not working: running, reading, and watching people in quiet coffee shops on a Sunday morning.</p>"
    assert rules(about=page).name == "Ann Lee"


@pytest.mark.parametrize("card", [("Ann Lee", "Founder & CEO, Acme"), ("Ann Lee", "Founder & CEO, Acme.com")])
def test_our_own_chief_on_a_panel(card):
    """A heading for people of others, but his title names this very company."""
    page = "<h1>Founders panel</h1><h2>The panel</h2>" + cards(card, ("Bo Ray", "CEO, Globex"), ("Dana Cole", "Founder & CEO, Redfield"))
    found = rules(team=page)
    assert found.name == "Ann Lee" and not found.others


def test_the_chief_of_a_group_in_a_list_on_its_statement():
    """"Name: title" is the card of a person. The legal lines of three lands above it are not hers."""
    page = ("<h1>Modern slavery statement</h1><p>in Australia by Acme Pty Ltd</p><p>in the United Kingdom by Acme Limited</p><p>in the United States by Acme Inc</p><p>in Canada by Acme Products Inc</p><h2>Governance</h2>"
            "<div><p>Kim Fox: Chief Operating Officer</p><p>Ann Lee: Chief Executive Officer, Co-Founder</p><p>Tim Roe: Chief Financial Officer</p></div>")
    assert rules(modern_slavery_statement=page).name == "Ann Lee"


# Missed: their own news.

def news(day):
    head = f"<meta property='article:published_time' content='{day}T08:00:00Z'>" if day else ""
    said = "<h1>Acme launches a pump for the cloud</h1><p>LEEDS. Acme has launched a pump. “Most pumps run in one house,” said Ann Lee, founder and CEO at Acme. “Ours run everywhere,” said Bo Ray, CEO of Globex.</p>"
    return Page("https://acme.com/news/acme-launches-a-pump-for-the-cloud", 200, whole_page(said, head=head))


@pytest.mark.parametrize("day, name", [("2026-10-10", "Ann Lee"), ("", ""), ("2019-10-10", "")])
def test_their_own_press_release(day, name, monkeypatch):
    """It was read, and the rules never looked at it. Without a day it may be ten years old."""
    from datetime import date, timedelta
    day = (date.today() - timedelta(days=60)).isoformat() if day == "2026-10-10" else day
    website = Website(links("news"), news="<h1>News</h1><a href='/news/acme-launches-a-pump-for-the-cloud'>Acme launches a pump for the cloud</a>")
    website.pages["https://acme.com/news/acme-launches-a-pump-for-the-cloud"] = news(day)
    assert whorunsit("acme.com", reader=website, model=None, register=False).name == name


# Missed: legal words.

def test_the_legal_part_of_another_page():
    page = "<h1>About Acme</h1><p>We write about pumps.</p><h2>Impressum (in German)</h2><p>Acme Media AG</p><p>Musterstadt HRB 4711</p><p>Vorstand und verantwortlich für die Inhalte dieser Seiten: Ann Lee</p>"
    assert rules(about=page).name == "Ann Lee"


@pytest.mark.parametrize("label", ["Responsible according to § 18 MStV:", "Responsible for content:", "Person responsible:"])
def test_a_german_imprint_in_english(label):
    assert rules("acme.de", imprint=f"<h1>Imprint</h1><p>{label}</p><p>Ann Lee</p><p>Rosenweg 12</p>").name == "Ann Lee"


@pytest.mark.parametrize("line", ["123 456 782 RCS Nantes", "123 456 782 R.C.S. de Nantes", "RCS Nantes 123 456 782"])
def test_the_number_in_front_of_the_word_as_on_every_french_extract(line):
    sheets = [("law", "https://acme.fr/mentions-legales", lines.read(f"<p>Acme Pompes SAS</p><p>{line}</p>"))]
    asked = []
    registers.officers("acme.fr", "", sheets, get=lambda address: asked.append(address))
    assert any("123456782" in address for address in asked)


# Wrong or odd behind an "or".

def test_the_managers_of_the_house_that_keeps_the_website(monkeypatch):
    """A French website has to name its host, with its number. Beside the chief of Acme stood three managers of the host."""
    answer = {"results": [{"siren": "123456782", "etat_administratif": "A", "statut_diffusion": "O", "opposition_diffusion_commerciale": False, "nature_juridique": "5499", "nom_raison_sociale": "GLOBEX HEBERGEMENT",
                           "dirigeants": [{"type_dirigeant": "personne physique", "prenoms": "Bo", "nom": "Ray", "qualite": "Gérant"}]}]}
    monkeypatch.setattr(registers, "fetch", lambda address: answer)
    page = "<h1>Mentions légales</h1><p>Directeur de la publication : Ann Lee</p><p>Hébergement : Globex, SARL, 12 rue des Pompes, 75008 Paris, SIRET : 123 456 782 00011</p>"
    found = whorunsit("acme.com", reader=Website(links("mentions-legales"), mentions_legales=page), model=None)
    assert names(found) == ["Ann Lee"]


@pytest.mark.parametrize("above, job", [("Visit Newsroom", "Our Founders"), ("Pump Library", "Owners")])
def test_a_button_above_a_heading_for_many(above, job):
    """"Visit Newsroom, Our Founder": the words of a button with the shape of a name, and a title that stands over many."""
    customers = "<h2>What our customers say</h2>" + cards(("Tim Roe", "Co-founder, Globex"), ("Dana Cole", "CEO, Redfield"), ("Kim Fox", "Founder, Clear Lane"))
    page = f"<h1>About</h1><div><p>Our history in detail</p><p>{above}</p></div><h2>{job}</h2>" + cards(("CEO & Co-Founder", "Ann Lee"), ("CTO & Co-Founder", "Bo Ray"))
    assert names(rules(about=page + customers)) == ["Ann Lee", "Bo Ray"]


def test_two_links_at_the_foot_of_the_page():
    """"Beta Program, Partner": the last link of one part of the menu and the heading of the next."""
    foot = "".join(f"<p>{words}</p>" for words in ("<a href='/drivers'>Driver Search</a>", "<a href='/services'>Developer Services</a>", "<a href='/beta'>Beta Program</a>", "<a href='/security'>Security</a>", "Partners", "Back", "Partners", "<a href='/portal'>Partner Portal</a>"))
    page = "<h1>Leadership</h1>" + cards(("Ann Lee", "CEO"), ("Kim Fox", "Accounts"), ("Tim Roe", "Support")) + f"<div>{foot}</div>"
    assert names(rules(leadership=page)) == ["Ann Lee"]


def test_the_owner_of_a_task_in_a_picture_of_the_product():
    """"Overview" is a link to the product, not to the company; there stood a made-up incident with its made-up owner."""
    product = "<h1>Acme platform</h1>" + "".join(f"<div><p>Server outage {at}</p><p>In progress</p><div><p>Owner</p><p>{who}</p></div><p>Participants</p></div>" for at, who in enumerate(("Bo Ray", "Dana Cole")))
    front = "<a href='/platform'>Overview</a><a href='/leadership'>Leadership</a>"
    website = Website(front, platform=product, leadership="<h1>Leadership</h1>" + cards(("Ann Lee", "CEO"), ("Kim Fox", "Accounts")))
    assert names(whorunsit("acme.com", reader=website, model=None, register=False)) == ["Ann Lee"]


def test_nobody_stands_behind_himself():
    found = rules(about="<h1>Our leadership</h1>" + cards(("Ann Lee", "CEO & Owner")) + "<h2>Acme Poland</h2>" + cards(("Dana Cole", "CEO")), imprint="<h1>Imprint</h1><p>Acme GmbH</p><p>Managing Directors: Ann Lee, Bo Ray</p>")
    assert names(found) == ["Ann Lee", "Bo Ray"]


@pytest.mark.parametrize("title, shown", [("Founder & Partner Emeritus", "Founder & Partner Emeritus"), ("#CoFounder", "CoFounder"), ("CEO (Interim)", "CEO (Interim)")])
def test_no_letter_and_no_word_of_a_title_gets_lost(title, shown):
    assert team(("Ann Lee", title)).job == shown


def test_the_plural_of_other_languages():
    assert rules(equipo="<h1>Equipo</h1><h2>Fundadores</h2><p>Ann Lee</p><p>Bo Ray</p>").job == "Fundador"


def test_both_endings_of_a_german_title():
    assert rules("acme.de", impressum="<h1>Impressum</h1><p>Acme GmbH</p><p>Geschäftsführer:in: Ann Lee, Bo Ray</p>").job == "Geschäftsführer:in"


def test_two_directors_with_a_dot_between_them():
    assert names(rules("acme.de", impressum="<h1>Impressum</h1><p>Acme GmbH</p><h3>Geschäftsführung</h3><p>Ann Lee · Bo Ray</p>")) == ["Ann Lee", "Bo Ray"]


# Wrong.

def test_a_customer_with_a_label_below_his_praise():
    def praise(said, *card):
        return f"<div><p>{said}</p>" + "".join(f"<p>{line}</p>" for line in card) + "<p>Testimonial</p></div>"

    page = "<h1>About Acme</h1><p>We build pumps.</p>" + praise("We found Acme to be the perfect partner for our pumps.", "Bo Ray, CEO & Co-founder", "Traingent") + praise("We loved working with them, and so did our crew.", "Dana Cole, Owner", "Clear Lane")
    assert not rules(about=page) and rules(about=page + "<h2>Our team</h2>" + cards(("Ann Lee", "Founder"), ("Kim Fox", "Accounts"))).name == "Ann Lee"


def test_a_post_that_ended_in_this_year():
    """An old blog post calls him the founder and lead developer, and the page of the team says when he left."""
    assert titles.passed("project leader from 2015 to january 2026") and not titles.passed("project leader from 2015 to 2099")
    found = rules(team="<h1>The Acme team</h1><h2>Board of directors</h2><p>Bo Ray, Acme's founder, and project leader from 2015 to January 2026.</p>", history="<h1>History</h1><p>That was fun with any other tool!</p><p>—Bo Ray, Acme founder and lead developer, blog post</p>")
    assert not found


def test_the_same_paragraph_names_the_new_chief():
    page = "<h1>About Acme</h1><p>Bo Ray, founder of Acme, has taken a new and strategic post as Chief Vision Officer of the group. Here at Acme, Ann Lee, who has been with us for more than eighteen years, has taken over as the new CEO.</p>"
    assert rules(about=page).name != "Bo Ray"


def test_the_chief_among_the_founders():
    """"Founders", her name, and below it what she is today."""
    page = "<h1>Our team</h1><h2>Founders</h2><p>Bo Ray</p><p>Bo Ray is the CTO and co-founder of Acme and has been with it since the first day, for which he left a post at a university that he had liked a lot, as he says himself, and still teaches there.</p>" \
           "<p>Ann Lee</p><p>Ann Lee is the CEO and co-founder of Acme and has been with it since the first day, for which she left a post at a bank that she had not liked at all, as she says herself, and never went back there.</p>"
    found = rules(team=page)
    assert found.name == "Ann Lee" and "CEO" in found.job


def test_by_law_behind_an_or(capsys):
    from whorunsit import cli
    cli._show(rules("acme.de", imprint="<h1>Imprint</h1><p>Acme GmbH</p><p>Represented by: Ann Lee and Bo Ray</p>"), None)
    assert 'or Bo Ray ("Represented by")' in capsys.readouterr().out


def test_a_founder_is_not_said_to_run_it():
    """With a model the answer says so, without one it did not: "Tim B., Co-Founder" for a company that everybody knows under another chief."""
    assert "a founder" in rules(about="<h1>Our story</h1>" + cards(("Ann Lee", "Founder"), ("Kim Fox", "Accounts"))).but
    assert "a founder" not in team(("Ann Lee", "Founder & CEO")).but


# What is read, and what is quoted.

def test_the_page_that_was_read_first_is_quoted():
    page = "<h1>{}</h1>" + cards(("Ann Lee", "President and CEO"), ("Kim Fox", "Accounts"))
    website = Website("<a href='/company/leadership'>Leadership</a><a href='/es/company/leadership'>Liderazgo</a>")
    website.pages["https://acme.com/company/leadership"] = whole_page("<p>Cookies</p><p>Menu</p>" + page.format("Leadership"))
    website.pages["https://acme.com/es/company/leadership"] = whole_page(page.format("Liderazgo").replace("President and CEO", "presidenta y CEO"))
    found = whorunsit("acme.com", reader=website, model=None, register=False)
    assert found.job == "President and CEO" and "https://acme.com/es/company/leadership" not in website.asked


def test_a_handbook_and_a_tariff_are_no_crew():
    """"Acme for Teams", and "Teams" in the handbook: a dozen pages were spent on them, and /company was never read."""
    front = "".join(f"<a href='{address}'>{words}</a>" for address, words in [("/teams", "Teams"), *((f"/docs/admin/{at}/teams", "Teams") for at in range(12)), ("https://docs.acme.com/teams", "Teams"), ("/company", "Company")])
    website = Website(front, teams="<h1>Acme for teams</h1><p>Ten seats</p>", company="<h1>Company</h1>" + cards(("Ann Lee", "CEO"), ("Kim Fox", "Accounts")))
    assert whorunsit("acme.com", reader=website, model=None, register=False).name == "Ann Lee" and not any("/docs/" in one or "docs." in one for one in website.asked)


def test_a_customer_does_not_end_the_reading():
    """Two pages were read of a website, because "Product Owners" in the praise of a customer was a word for a chief."""
    people = "<h1>Management</h1>" + cards(("Ann Lee", "CEO"), ("Kim Fox", "Accounts"))
    website = Website(links("company"), company="<h1>Company</h1><p>“To speak with their Product Owners made all the difference for us,” says Tim Roe.</p>")
    website.pages["https://acme.com/robots.txt"] = Page("https://acme.com/robots.txt", 200, "Sitemap: https://acme.com/sitemap.xml")
    website.pages["https://acme.com/sitemap.xml"] = Page("https://acme.com/sitemap.xml", 200, "<urlset><url><loc>https://acme.com/management</loc></url></urlset>")
    website.pages["https://acme.com/management"] = whole_page(people)
    assert whorunsit("acme.com", reader=website, model=None, register=False).name == "Ann Lee"
