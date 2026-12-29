"""What a ninth reader found without a key, most of it in the newest rules: sentences, schema.org and their own news. Every person and company in here is invented."""
import json
from datetime import date, timedelta

import pytest
from made_up import HOME, Says, Website, cards, links
from made_up import page as whole_page

from whorunsit import core
from whorunsit.find import whorunsit
from whorunsit.reading import Reading


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


def about(*said, **more):
    return rules(about="<h1>About Acme</h1><p>We make pumps for houses and gardens.</p>" + "".join(f"<p>{one}</p>" for one in said), **more)


def crew(*people):
    return "<h1>Our team</h1>" + cards(*people, ("Kim Fox", "Accounts"))


def machines(**says):
    return f"<script type='application/ld+json'>{json.dumps({'@context': 'https://schema.org', '@type': 'Organization', 'name': 'Acme', 'url': HOME} | says)}</script>"


# J14, J15: a founder out of a sentence, and whoever stands on a card.

@pytest.mark.parametrize("title", ["Executive Director", "Director", "Owner", "Principal", "General Manager"])
@pytest.mark.parametrize("said", ["Acme was founded in 2012 by Bo Ray.", "Our founder, Bo Ray, began with one pump."])
def test_j14_whoever_stands_on_the_team_page_comes_before_the_founder_of_a_sentence(said, title):
    """Every charity says in a sentence who founded it, and shows who runs it on a card. 0.1.1 had it right."""
    assert about(said, team=crew(("Ann Lee", title))).name == "Ann Lee"


@pytest.mark.parametrize("site, page, said, law, line, name", [
    ("acme.de", "ueber_uns", "Unser Gründer, Bo Ray, hat 2012 mit einer Pumpe begonnen.", "impressum", "Inhaberin: Ann Lee", "Ann Lee"), ("acme.de", "ueber_uns", "Acme wurde 2012 gegründet von Bo Ray.", "impressum", "Inhaberin: Ann Lee", "Ann Lee"),
    ("acme.it", "chi_siamo", "Fondata nel 2012 da Bo Ray, Acme fa pompe.", "note_legali", "Titolare: Anna Conti", "Anna Conti")])
def test_j14_the_owner_in_the_imprint_comes_before_the_founder_of_a_sentence(site, page, said, law, line, name):
    assert rules(site, **{page: f"<h1>Acme</h1><p>{said}</p>", law: f"<h1>Impressum</h1><p>Acme</p><p>{line}</p><p>Rosenweg 12</p>"}).name == name


def test_j14_the_founder_in_the_news_and_the_director_on_a_card():
    assert _news("“It works,” says Bo Ray, founder of Acme.", team=crew(("Ann Lee", "Director"))).name == "Ann Lee"


@pytest.mark.parametrize("said, title", [("Our president, Bo Ray, chairs the meetings of the members.", "Executive Director"), ("Our group CEO, Bo Ray, opened the works.", "Managing Director")])
def test_j15_our_president_in_a_sentence_and_her_card(said, title):
    assert about(said, team=crew(("Ann Lee", title))).name == "Ann Lee"


# J1: "founded by" is said of others as well.

@pytest.mark.parametrize("said", [
    "Before joining Acme she worked at a design studio founded by Bo Ray.", "Prior to Acme, Kim spent six years at Globex, a consultancy founded by Bo Ray.", "Acme is part of the Globex Group, founded by Bo Ray in 2011.", "In 2021 Acme was acquired by Globex, which was founded by Bo Ray in 2012.",
    "Acme is backed by Globex Ventures, a fund founded by Bo Ray.", "Every year we give one per cent of our sales to a charity founded by Bo Ray.", "Acme is a member of the Globex Network, founded by Bo Ray.", "Our parent company, founded by Bo Ray, has its seat in Leeds.", "Our sister company was founded by Bo Ray in 2015.",
    "Acme built the website for Globex, founded by Bo Ray.", "We teach a style of karate that was founded by Bo Ray.", "In 2023 Acme won the Globex Award, founded by Bo Ray.", "Acme led the seed round of Globex, a company founded by Bo Ray and Dana Cole.", "The museum next door was founded by Bo Ray.",
    "Founded in 2015 by Bo Ray, Globex makes shoes for children.", "Founded by Bo Ray in 2015, the Leeds pottery makes cups for us.", "Founded in 2015 by Bo Ray, it makes shoes for children."])
def test_j1_somebody_who_founded_another_house(said):
    assert not about(said)


@pytest.mark.parametrize("said", ["Our studio is in an old mill owned by Bo Ray.", "Our best known horse is a mare owned by Bo Ray.", "The trade mark is owned by Bo Ray."])
def test_j1_whoever_owns_a_mill_has_founded_nothing(said):
    assert not about(said)


@pytest.mark.parametrize("said", [
    "Acme Inc. was founded by Ann Lee in 2019.", "In 2019 our studio was founded by Ann Lee.", "The company was founded in 2019 by Ann Lee.", "Founded by Ann Lee in 2019, we build pumps.", "Founded in Leeds in 2019 by Ann Lee and Bo Ray, Acme builds pumps.",
    "Acme, founded by Ann Lee in 2019, builds pumps.", "Acme (AC) was founded in 2014 in East Sussex, UK by Ann Lee.", "Fondée en 2015 par Ann Lee, Acme construit des pompes.", "Acme fue fundada en 2015 por Ann Lee."])
def test_j1_our_own_founder_stays(said):
    found = about(said)
    assert found.name == "Ann Lee" and "a founder, which does not say who runs it now" in found.but


@pytest.mark.parametrize("said", [
    "Acme was founded by Bo Ray.", "Our founder, Bo Ray, was out there long before there were travel guides.", "Founded by Bo Ray, Acme builds pumps.", "The values established by our founder, Bo Ray: faith, integrity and teamwork.", "Acme was founded by Bo Ray and was sold in 2021.",
    "Acme was founded in 2005 by Bo Ray.", "The vision of our founders, Bo Ray and Karl Brandt, lives on.", "Bo Ray is the founder of Acme and now runs Globex.", "Acme customer and CEO Bo Ray spoke at the opening."])
def test_a_founder_without_the_year_may_be_dead_for_fifty_years(said):
    assert not about(said)


def test_a_sentence_speaks_only_where_no_card_does():
    assert about("Our CEO, Bo Ray, opened the works.", team=crew(("Ann Lee", "Managing Director"))).name == "Ann Lee"
    assert about("Our CEO, Bo Ray, opened the works in 2016.", team=crew(("Ann Lee", "Founder"))).name == "Ann Lee"
    assert about("Bo Ray is the managing director of Acme Canada and lives in Toronto.", team=crew(("Ann Lee", "Founder"))).name == "Ann Lee"
    assert about("Our CEO, Ann Lee, opened the works.", team=crew()).name == "Ann Lee"
    assert about("Our founder and CEO, Ann Lee, opened the works.", team=crew(("Bo Ray", "Owner"), ("Ann Lee", "Founder"))).name == "Ann Lee"             # a card shows her as well


def test_a_department_is_no_person():
    """A French website had "Directeur Pôle MOE" above a name: Moe is a first name."""
    assert rules("acme.fr", equipe="<h1>Notre équipe</h1><p>Le pôle travaux et le pôle études.</p>" + cards(("Directeur Pôle MOE", "Ann Lee"), ("Kim Fox", "Comptable"))).name != "Pôle MOE"


def test_j1_the_website_is_called_otherwise_than_its_address():
    page = "<h1>About us</h1><p>Founded by {} in 2019, {} ships pumps.</p>"
    assert rules("bh-logistics.com", front="<p>© 2026 Blue Harbour Ltd</p>", about=page.format("Ann Lee", "Blue Harbour")).name == "Ann Lee"
    assert not rules("bh-logistics.com", front="<p>© 2026 Blue Harbour Ltd</p>", about=page.format("Bo Ray", "Globex"))


# J2, J3: a founder who has been gone for long, or has sold it.

@pytest.mark.parametrize("said", [
    "Acme was founded by Karl Brandt more than 60 years ago.", "Founded by Karl Brandt over half a century ago, Acme makes pumps.", "Acme was founded by my grandfather Karl Brandt.", "Acme was founded in the 1960s by Karl Brandt.", "Acme was founded in the sixties by Karl Brandt.", "Acme was founded by Karl Brandt and is now in its third generation.",
    "We carry on the legacy of our founder, Karl Brandt.", "The vision of our founder Karl Brandt lives on in everything we do.", "Acme is named after our founder, Karl Brandt, who began as a smith."])
def test_j2_the_founder_of_long_ago_without_a_year(said):
    """Every family firm in the third generation has such a sentence."""
    assert not about(said)


@pytest.mark.parametrize("site, page, said", [("acme.de", "ueber_uns", "Gegründet von Karl Brandt, wird Acme heute in dritter Generation geführt."), ("acme.es", "sobre_nosotros", "Fundada por Pablo Gil, la empresa está hoy en manos de la tercera generación."),
                                              ("acme.it", "chi_siamo", "Fondata da Paolo Conti, l'azienda è oggi guidata dalla terza generazione."), ("acme.fr", "a_propos", "Fondée par Pierre Morel, la maison est aujourd'hui dirigée par la troisième génération.")])
def test_j2_the_third_generation_in_four_languages(site, page, said):
    assert not rules(site, **{page: f"<h1>Acme</h1><p>{said}</p>"})


@pytest.mark.parametrize("said", ["Acme was founded by Bo Ray. In 2020 Ann Lee took over the business.", "Acme was founded by Bo Ray. Since 2020 it has been owned by Ann Lee.", "Acme was founded by Karl Brandt, and today his daughter Mia runs it.", "Acme was founded by Bo Ray and has been in new hands since 2021.",
                                  "Our founder Bo Ray is now chairman of the board and has handed the daily business to a team of three."])
def test_j3_the_same_paragraph_says_who_has_it_now(said):
    assert about(said).name not in ("Bo Ray", "Karl Brandt")


@pytest.mark.parametrize("said", ["Acme was founded in 2012 by Ann Lee, who could not find a good pump for her daughter.", "Acme was founded in 2012 by Ann Lee to replace legacy systems with new ones.", "Acme was founded in 2012 by Ann Lee, who bakes by the recipes of her grandmother.",
                                  "Acme was founded in 2012 by Ann Lee and Bo Ray and is still run by the two of them.", "Acme was founded in 2012 by Ann Lee, inspired by her daughter."])
def test_j3_words_of_a_family_that_say_nothing(said):
    assert about(said).name == "Ann Lee"


# J5, J6, J12: schema.org.

@pytest.mark.parametrize("title", ["Co-Founder & CEO", "Founder and Managing Director"])
def test_j5_one_founder_in_schema_org_and_the_other_one_runs_it(title):
    """The field of the plugins has room for one name. 0.1.1 had it right."""
    found = rules(front=machines(founder={"@type": "Person", "name": "Bo Ray"}), about="<h1>About us</h1>" + cards(("Ann Lee", title), ("Kim Fox", "Accounts")))
    assert found.name == "Ann Lee"


def test_j6_the_dead_founder_and_another_house_in_schema_org():
    founder = {"@type": "Person", "name": "Karl Brandt"}
    assert not rules(front="<p>A family firm in the third generation.</p>" + machines(founder=founder))
    assert not rules("nova.com", front=machines(name="Novartis Foods", url="", founder=founder)) and rules("nova.com", front=machines(name="Nova Foods", url="", founder=founder)).name == "Karl Brandt"


def test_j12_a_list_without_an_end_in_schema_org():
    """19 lists of founders took 80 seconds, and 0.6 in 0.1.1."""
    import time
    front = "".join(machines(founder=[{"@type": "Person", "name": f"Ann Lee{'abcdefghij'[at // 100]}{'abcdefghij'[at // 10 % 10]}{'abcdefghij'[at % 10]}{'abcdefghijklmnopqrst'[script]}", "jobTitle": "CEO"} for at in range(200)]) for script in range(19))
    began = time.process_time()
    rules(front=front)
    assert time.process_time() - began < 10


# J7, J17, J20: their own news.

def _news(said, day=60, head="Acme opens a second works in York", meta="", front="", **pages):
    path = "acme-opens-a-second-works-in-york"
    meta = meta or f"<meta property='article:published_time' content='{(date.today() - timedelta(days=day)).isoformat()}T08:00:00Z'>"
    site = Website(front + links("news", *pages), news=f"<h1>News</h1><a href='/news/{path}'>{head}</a>", **pages)
    site.pages[f"{HOME}news/{path}"] = whole_page(f"<h1>{head}</h1><p>{said}</p>", head=meta)
    return whorunsit("acme.com", reader=site, model=None, register=False)


@pytest.mark.parametrize("more", ["", "<meta property='article:published_time' content='2015-03-01T08:00:00Z'>", "<script type='application/ld+json'>{\"@type\": \"NewsArticle\", \"datePublished\": \"2015-03-01\"}</script>"])
def test_j20_an_old_piece_of_news_that_was_changed_lately(more):
    """A website that has moved has changed all its old news on that day."""
    changed = f"<meta property='article:modified_time' content='{(date.today() - timedelta(days=30)).isoformat()}T08:00:00Z'>"
    assert not _news("“York is close to our hearts,” said Bo Ray, CEO of Acme.", meta=changed + more)
    assert _news("“York is close to our hearts,” said Ann Lee, CEO of Acme.").name == "Ann Lee"


@pytest.mark.parametrize("daughter", ["Acme Energy", "Acme Foods", "Acme Ventures", "Acme Foundation", "Acme Leeds"])
def test_j17_the_chief_of_a_daughter_in_the_news(daughter):
    assert not _news(f"“York is close to our hearts,” said Bo Ray, CEO of {daughter}.")
    assert _news(f"“York is close to our hearts,” said Bo Ray, CEO of {daughter}.", front=f"<p>© 2026 {daughter} Ltd</p>").name == "Bo Ray"


def test_j7_a_new_pump_is_no_new_chief():
    assert _news("“York is close to our hearts,” said Ann Lee, CEO of Acme.</p><p>“With the new pump we save weeks,” says Dana Cole, CEO of Globex.</p><p>Tim Roe is the new managing director for York.").name == "Ann Lee"


@pytest.mark.parametrize("said", ["Ann Lee has been appointed CEO of Acme. She follows Bo Ray, who has led the company since 2015.", "Acme today named Ann Lee as chief executive. She takes the place of Bo Ray."])
def test_j7_an_older_piece_quotes_the_chief_before(said):
    pieces = {"acme-appoints-ann-lee-as-its-new-chief-executive": (40, "Acme appoints Ann Lee as its new chief executive", said), "acme-opens-a-second-works-in-york": (300, "Acme opens a second works in York", "“York is close to our hearts,” said Bo Ray, CEO of Acme.")}
    site = Website(links("news"), news="<h1>News</h1>" + "".join(f"<a href='/news/{path}'>{head}</a>" for path, (_, head, _) in pieces.items()))
    for path, (day, head, text) in pieces.items():
        site.pages[f"{HOME}news/{path}"] = whole_page(f"<h1>{head}</h1><p>{text}</p>", head=f"<meta property='article:published_time' content='{(date.today() - timedelta(days=day)).isoformat()}T08:00:00Z'>")
    assert "only their news says so" in whorunsit("acme.com", reader=site, model=None, register=False).but


# J8: what makes a house old.

def test_j8_a_grandmother_does_not_make_the_house_old():
    assert rules(about="<h1>About us</h1>" + cards(("Ann Lee", "Founder"), ("Kim Fox", "Accounts")) + "<p>We cook by the recipes of our grandmother.</p>").name == "Ann Lee"


@pytest.mark.parametrize("line", ["Ann has designed gardens since 1998, and she opened Acme in 2012 with a van and a spade.", "A photographer since 1996, Ann set up Acme in 2014.", "We look after Globex, a brewery founded in 1893, and many more.", "Our workshop is in the old mill, which was started in 1887.",
                                  "Member of the Guild of Master Craftsmen, established 1979."])
def test_j8_a_year_of_somebody_elses_does_not_make_the_house_old(line):
    """The founder stands on a card. 0.1.1 had her."""
    page = "<h1>About us</h1>" + cards(("Ann Lee", "Founder"), ("Kim Fox", "Accounts"))
    assert rules(about=page + f"<p>{line}</p>").name == "Ann Lee" and not rules(about=page + "<p>Family owned since 1965</p>")


# J9, J18, J19: sentences.

@pytest.mark.parametrize("said", ["2015: Our CEO, Bo Ray, buys the first machine. 2019: Ann Lee becomes CEO.", "Until 2019 our CEO, Bo Ray, ran the works himself."])
def test_j9_our_chief_of_back_then(said):
    assert not about(said) and about("Since 2015 our CEO, Ann Lee, has built pumps.").name == "Ann Lee"


@pytest.mark.parametrize("said", ["Bo Ray is the CEO of Acme's parent company, Globex.", "Bo Ray is the owner of Acme's building.", "Bo Ray is the president of the Acme alumni association.", "Bo Ray is the president of the Acme running club."])
def test_j18_what_stands_behind_our_name(said):
    """It was cut off: "Bo Ray, CEO of Acme"."""
    assert not about(said)


@pytest.mark.parametrize("said", ["Ann Lee is the president of Acme and lives in Leeds.", "Ann Lee is the founder and CEO of Acme based in Leeds.", "Ann Lee is the founder of Acme, a maker of pumps."])
def test_j18_nothing_stands_behind_our_name(said):
    assert about(said).name == "Ann Lee"


@pytest.mark.parametrize("said, name", [("Bo is one of the founders of Globex, and has been with Acme since 2019.", ""), ("Bo is the CEO of Acme's parent company, and sits on our board.", ""), ("Bo is one of the founders of Acme, and its CEO.", "Bo Ray")])
def test_j18_a_life_below_a_name(said, name):
    more = " He lives in York with his family, and likes to walk with his dogs on the moors in the rain when it is not too wet, and to read old books about pumps."
    page = f"<h1>Our team</h1><h3>Bo Ray</h3><p>{said}{more}</p><h3>Kim Fox</h3><p>Kim looks after the customers.{more}</p>"
    assert rules(team=page).name == name


@pytest.mark.parametrize("said, name, job", [("Unser Inhaber und Braumeister Karl Brandt braut das Bier.", "Karl Brandt", "Inhaber"), ("Unser Inhaber Bäckermeister Karl Brandt hilft Ihnen.", "Karl Brandt", "Inhaber Bäckermeister"), ("Our CEO Ann Lee's pump is the best.", "Ann Lee", "CEO")])
def test_j19_a_trade_is_no_part_of_a_name(said, name, job):
    found = rules("acme.de", ueber_uns=f"<h1>Über uns</h1><p>{said}</p>")
    assert (found.name, found.job) == (name, job)


# J10, J11: which pages are read.

@pytest.mark.parametrize("first, second", [("/en/impressum", "/de/impressum"), ("/us/impressum", "/de/impressum")])
def test_j10_the_second_language_is_read_when_the_first_one_names_nobody(first, second):
    site = Website(f"<a href='{first}'>Imprint</a><a href='{second}'>Impressum</a>", at="https://acme.de/")
    site.pages |= {f"https://acme.de{first}": whole_page("<h1>Imprint</h1><p>Please see the German version.</p>"), f"https://acme.de{second}": whole_page("<h1>Impressum</h1><p>Acme GmbH</p><p>Geschäftsführer: Karl Brandt</p>")}
    assert whorunsit("acme.de", reader=site, model=None, register=False).name == "Karl Brandt"


@pytest.mark.parametrize("address", ["https://shop.acme.com/pages/about-us", "https://store.acme.com/our-team", "https://app.acme.com/team"])
def test_j11_a_shop_is_no_handbook(address):
    site = Website(f"<a href='{address}'>About us</a>")
    site.pages[address] = whole_page(crew(("Ann Lee", "CEO")))
    assert whorunsit("acme.com", reader=site, model=None, register=False).name == "Ann Lee"


# J13: with a model.

@pytest.mark.parametrize("title", ["Founder & CEO, @alee", "Founder & CEO – @annlee", "Founder & CEO @annleeofficial"])
def test_j13_her_own_sign_is_no_company(title):
    """0.1.1 was sure of her, and asked one question less."""
    model = Says(("Ann Lee", "Ann Lee", "Founder & CEO", "TOP"))
    site = Website(links("team"), team=crew(("Ann Lee", title))).site()
    found = core.from_site("acme.com", "Acme", Reading(site.front, site.get), model)
    assert [(one.name, one.level) for one in found] == [("Ann Lee", "sure")]


# J21: a crash, and in 0.1.0 and 0.1.1 as well.

def test_j21_a_letter_that_is_signed_at_its_foot():
    lines = ("Managing Director", "Ann Lee joined Acme in 2012 as an apprentice", "Looks after the works in Leeds and the shop in York", "Likes long walks, old maps and her two small dogs", "Plays the trumpet in the brass band of the village", "Reads a book a week and lends it to the whole crew",
             "Drinks her tea black and her coffee with oat milk", "Ask her about the first pump that we ever have built", "Ann Lee")
    assert rules(team="<h1>Our team</h1>" + cards(lines, ("Kim Fox", "Accounts"))).name == "Ann Lee"
