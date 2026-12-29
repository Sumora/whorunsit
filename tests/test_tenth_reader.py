"""What a tenth reader found, most of it in the cures of the ninth. Every person and company in here is invented. `open_`: found, and left as it is."""
import json
from datetime import date, timedelta

import pytest
from made_up import HOME, Website, cards, links
from made_up import page as whole_page

from whorunsit.find import whorunsit

open_ = pytest.mark.xfail(reason="found by the tenth reader and not cured", strict=True)


def rules(site="acme.com", front="", **pages):
    return whorunsit(site, reader=Website(front + links(*(name.replace("_", "-") for name in pages)), at=f"https://{site}/", **pages), model=None, register=False)


def about(*said, **more):
    return rules(about="<h1>About Acme</h1><p>We make pumps for houses and gardens.</p>" + "".join(f"<p>{one}</p>" for one in said), **more)


def founder(name):
    return f"<script type='application/ld+json'>{json.dumps({'@context': 'https://schema.org', '@type': 'Organization', 'name': 'Acme', 'founder': {'@type': 'Person', 'name': name}})}</script>"


KIM = ("Kim Fox", "Accounts")


# K3: whoever stands in the imprint without a title is no founder.

@pytest.mark.parametrize("site, page, line, name", [
    ("acme.de", "impressum", "Vertreten durch: Karl Brandt", "Karl Brandt"), ("acme.de", "impressum", "Vertretungsberechtigt: Karl Brandt", "Karl Brandt"), ("acme.de", "impressum", "Verantwortlich: Karl Brandt", "Karl Brandt"), ("acme.fr", "mentions_legales", "Représentant légal : Pierre Morel", "Pierre Morel"),
    ("acme.it", "note_legali", "Legale rappresentante: Paolo Conti", "Paolo Conti"), ("acme.es", "aviso_legal", "Representante legal: Pablo Gil", "Pablo Gil"), ("acme.es", "aviso_legal", "Titular: Pablo Gil", "Pablo Gil"), ("acme.com", "imprint", "Represented by: Ann Lee", "Ann Lee"),
    ("acme.nl", "colofon", "Vertegenwoordigd door: Jan de Vries", "Jan de Vries")])
def test_k3_who_represents_the_company_comes_before_a_founder_in_schema_org(site, page, line, name):
    """all([]) is True, so "Vertreten durch", which holds no post, was "a founder and nothing else". 0.1.1 had it right."""
    assert rules(site, front=founder("Bo Ray"), **{page: f"<h1>Impressum</h1><p>Acme</p><p>{line}</p><p>Rosenweg 12</p>"}).name == name


def test_k3_both_who_represent_it_stay():
    found = rules("acme.de", front=founder("Bo Ray"), impressum="<h1>Impressum</h1><p>Acme GmbH</p><p>Vertreten durch: Karl Brandt, Bo Ray</p>")
    assert [found.name, *(one.name for one in found.others)] == ["Karl Brandt", "Bo Ray"]


# K4: she stands in a sentence on /about, and her card is on the front page.

@pytest.mark.parametrize("said, hers, his", [("Our founder and CEO, Ann Lee, has built pumps all her life.", "Founder & CEO", "Managing Director"), ("Our CEO, Ann Lee, has built pumps all her life.", "CEO", "Owner"), ("Acme was founded in 2014 by Ann Lee.", "Founder", "General Manager")])
def test_k4_a_card_on_the_front_page_is_a_card(said, hers, his):
    """The sentence was read first, so she counted as "only a sentence says so", and the other one was named. 0.1.1 had it right."""
    assert about(said, front="<h1>Acme</h1><h2>Our team</h2>" + cards(("Ann Lee", hers), ("Bo Ray", his), KIM)).name == "Ann Lee"


@pytest.mark.parametrize("site, hers, his", [("leepumps.com", ("Ann Lee", "CEO"), ("Bo Lee", "Director")), ("acme.com", ("Ann Lee", "CEO, Acme"), ("Bo Ray", "Managing Director, Acme"))])
def test_k4_without_a_heading(site, hers, his):
    assert rules(site, front="<h1>Pumps</h1>" + cards(hers, his), about="<h1>About us</h1><p>Our CEO, Ann Lee, has built pumps all her life.</p>").name == "Ann Lee"


def test_k4_the_publisher_does_not_push_the_chief_aside():
    page = "<h1>Acme</h1><h2>Notre équipe</h2>" + cards(("Julie Morel", "PDG"), ("Kim Fox", "Comptable"))
    assert rules("acme.fr", front=page, a_propos="<h1>À propos</h1><p>Julie Morel est la PDG d'Acme.</p>", mentions_legales="<h1>Mentions légales</h1><p>Acme SAS</p><p>Directeur de la publication : Paul Blanc</p>").name == "Julie Morel"


def test_k4_her_card_says_more_than_the_sentence():
    """And a year on it, "sinds 1999", made the house old: nobody."""
    front = "<h1>Acme</h1><h2>Directie</h2>" + cards(("Anna de Vries", "Directeur", "Leidt het hotel sinds 1999"), ("Kim Fox", "Verkoop"))
    found = rules("acme.nl", front=front, over_ons="<h1>Acme</h1><p>Acme is in 2014 opgericht door Anna de Vries.</p>")
    assert (found.name, found.job, found.but) == ("Anna de Vries", "Directeur", "found by rules alone")


def test_k4_the_better_title_of_a_sentence_stays():
    found = about("Our CEO, Ann Lee, has built pumps all her life.", team="<h1>Our team</h1>" + cards(("Ann Lee", "Founder"), KIM))
    assert (found.name, found.job) == ("Ann Lee", "CEO")


# K1: names of three words.

@pytest.mark.parametrize("name", ["Nguyen Van An", "Park Min Jun", "Wang Li Na", "Choi Ji Woo", "Phạm Minh Đức", "Lim Mei Ling", "Goh Mary Ann", "Singh Raj Patel", "Kingsley Thomas Webb", "J. Robert Webb"])
def test_k1_the_first_word_belongs_to_the_name(name):
    """It was made for "Braumeister Karl Brandt", and it cut the family name off. 0.1.1 had the first one right."""
    assert about(f"“We build what we like,” says {name}, founder of Acme.").name == name
    assert about(f"Our CEO, {name}, opened the works.").name == name


def test_k1_the_second_one_of_two():
    found = about("Acme was founded in 2019 by Ann Lee and Nguyen Van An.")
    assert [found.name, *(one.name for one in found.others)] == ["Ann Lee", "Nguyen Van An"]


@pytest.mark.parametrize("said", ["Goldschmiedin Mia Wolf ist die Inhaberin von Acme und arbeitet seit zwölf Jahren jeden Tag in ihrer Werkstatt in der Stadt.", "„Wir arbeiten gern“, sagt Goldschmiedin Mia Wolf, Inhaberin von Acme."])
def test_k1_a_trade_in_a_german_sentence_is_still_none(said):
    assert rules("acme.de", ueber_uns=f"<h1>Über uns</h1><p>{said}</p>").name == "Mia Wolf"


# K2: a short line with a year is not always about the house.

@pytest.mark.parametrize("line", ["Photographer since 1996", "In the trade since 1989", "Member of the Guild of Craftsmen since 1987", "Living in Leeds since 1999", "Serving Leeds since 1998", "Yogalehrerin seit 1997", "Photographe depuis 1995", "Seit 1997 arbeite ich als Fotografin.", "Since 1998 Ann has designed gardens"])
def test_k2_since_when_she_has_her_trade(line):
    """The founder stands on a card on /about. 0.1.1 had her."""
    page = "<h1>About us</h1>" + cards(("Ann Lee", "Founder"), KIM)
    assert rules(about=page + f"<p>{line}</p>").name == "Ann Lee"
    assert not any(rules(about=page + f"<p>{old}</p>") for old in ("Since 1987", "Est. 1978", "Family owned since 1965", "Quality since 1931"))


@pytest.mark.parametrize("title", ["Founder & Lead Designer", "Founder / Head of Design"])
def test_k2_whoever_has_a_second_post_is_there_today(title):
    assert rules(front="<p>Est. 1987</p>", about="<h1>About us</h1>" + cards(("Ann Lee", title), KIM)).name == "Ann Lee"


# K5: pages in a second language.

def _in_two_languages(pages):
    site = Website("".join(f"<a href='{path}'>{path.rpartition('/')[2]}</a>" for path in pages), at="https://acme.de/")
    site.pages |= {f"https://acme.de{path}": whole_page(body) for path, body in pages.items()}
    return whorunsit("acme.de", reader=site, model=None, register=False)


@pytest.mark.parametrize("there", ["/de/impressum", "/de/about", "/de/team"])
def test_k5_more_than_one_page_in_the_second_language(there):
    """Of all copies only the one with the shortest address was read, though four of the twelve pages were left. 0.1.1 had it right."""
    first = {f"/en/{name}": f"<h1>{name}</h1><p>Please see the German version.</p><p>{name} {at}</p>" for at, name in enumerate(("team", "about", "contact", "impressum"))}
    second = {f"/de/{name}": f"<h1>{name}</h1><p>Rosenweg 12, Musterstadt</p><p>{name}</p>" for name in ("team", "about", "contact", "impressum")}
    assert _in_two_languages({**first, **second, there: "<h1>Acme</h1><p>Acme GmbH</p><p>Geschäftsführer: Karl Brandt</p>"}).name == "Karl Brandt"


# K12: the chief of a daughter in a sentence.

@pytest.mark.parametrize("said", ["Bo Ray is the president of Acme Canada and lives in Toronto.", "Bo Ray is the managing director of Acme Foods and lives in York."])
def test_k12_the_chief_of_a_daughter_in_a_sentence(said):
    """"Canada" was cut off, and he stood in front of our founder. 0.1.1 had her."""
    assert not about(said) and about(said, team="<h1>Our team</h1>" + cards(("Ann Lee", "Founder"), KIM)).name == "Ann Lee"


@pytest.mark.parametrize("life", ["Kim is the managing director of Acme UK and lives in York.", "Kim is the CEO of Acme North America.", "She is the managing director of Acme Poland."])
def test_k12_the_chief_of_a_daughter_in_a_life_below_a_name(life):
    more = " She studied in York, lives in Leeds with two dogs, and has worked for many houses in the north of England; on weekends she plays the trumpet in the brass band of her village."
    team = f"<h1>Our team</h1><div><h3>Ann Lee</h3><p>Founder</p><p>Ann grew up in Leeds.{more}</p></div><div><h3>Kim Fox</h3><p>Accounts</p><p>{life}{more}</p></div>"
    assert rules(team=team).name == "Ann Lee"


# K16: the publisher of a French website.

@pytest.mark.parametrize("site, page, law, line, hers, his", [
    ("acme.fr", "a_propos", "mentions_legales", "Directrice de la publication : Julie Morel", "Fondatrice", "Directeur"), ("acme.de", "ueber_uns", "impressum", "Verantwortlich für den Inhalt: Julie Morel", "Gründerin", "Direktor")])
def test_k16_the_founder_who_publishes_the_website(site, page, law, line, hers, his):
    """She was known as the publisher, who counts last, and her own card was passed over."""
    crew = cards(("Julie Morel", hers), ("Paul Blanc", his), ("Kim Fox", "IT"))
    assert rules(site, **{page: f"<h1>Acme</h1><h2>Notre équipe</h2>{crew}", law: f"<h1>Mentions légales</h1><p>Acme</p><p>{line}</p>"}).name == "Julie Morel"


# K18: a founder in schema.org who is the company.

def test_k18_the_company_is_not_its_own_founder():
    """0.1.1 had her."""
    assert not rules(front=founder("Acme Pumps"))
    assert rules(front=founder("Acme Pumps"), about="<h1>About us</h1>" + cards(("Ann Lee", "Founder"), KIM)).name == "Ann Lee"
    assert rules(front=founder("Guoqing Acmeson")).name == "Guoqing Acmeson"


def test_her_card_says_more_than_the_sentence():
    page = "<p>Ann Lee, founder of Acme, lives in Leeds with two dogs.</p>" + cards(("Ann Lee", "Chief Executive"), ("Bo Ray", "General Manager"), ("Kim Fox", "Accounts"))
    found = rules(front=founder("Bo Ray"), about="<h1>About us</h1>" + page)
    assert (found.name, found.job) == ("Ann Lee", "Chief Executive")


# What a sentence and the news say.

@pytest.mark.parametrize("name", ["River COX", "Wisdom UDO"])
def test_k6_a_family_name_of_three_capitals(name):
    assert rules(about=f"<p>We love {name.split()[0].lower()} days.</p>", team="<h1>Our team</h1>" + cards((name, "CEO"), ("Kim FOX", "Accounts"))).name


@pytest.mark.parametrize("said", ["Founded in 2012 by Karl Brandt, Acme is now run by his daughter.", "Acme was founded in 2012 by Karl Brandt and sold to Globex in 2020.", "Acme was founded in 2012 by Karl Brandt, whose son runs it today."])
def test_k7_the_same_sentence_says_who_has_it_now(said):
    assert not about(said)


@pytest.mark.parametrize("said", ["Founded in 2015 by Bo Ray, our partner Globex makes pipes.", "Founded in 2015 by Bo Ray, our sister company makes pipes.", "Founded in 2015 by Bo Ray, the museum shows our first pump."])
def test_k8_our_partner_is_not_us(said):
    assert not about(said)


@open_
def test_k9_the_agency_of_the_sentence_before():
    assert not about("Globex is our partner in York. The agency was founded in 2015 by Bo Ray.")


@open_
@pytest.mark.parametrize("said", ["When our CEO, Bo Ray, left in May, we were sad.", "Our next CEO, Bo Ray, starts in May.", "The founders of Acme, Bo Ray and Karl Brandt, are buried in Leeds."])
def test_k10_our_chief_on_his_way_out(said):
    assert not about(said)


def _news(*pieces, front="", **pages):
    site = Website(front + links("news", *pages), news="<h1>News</h1>" + "".join(f"<a href='/news/acme-tells-of-the-day-number-{day}'>{head}</a>" for day, head, _ in pieces), **pages)
    for day, head, said in pieces:
        site.pages[f"{HOME}news/acme-tells-of-the-day-number-{day}"] = whole_page(f"<h1>{head}</h1><p>{said}</p>", head=f"<meta property='article:published_time' content='{(date.today() - timedelta(days=day)).isoformat()}T08:00:00Z'>")
    return whorunsit("acme.com", reader=site, model=None, register=False)


@pytest.mark.parametrize("said", ["Ann Lee takes the helm at Acme on Monday.", "Ann Lee will lead Acme from Monday on.", "Ann Lee is the new boss of Acme."])
def test_k11_a_new_chief_in_other_words(said):
    """No list of words finds every way to say it, so the answer says where the name comes from."""
    found = _news((40, "A new face at the top", said), (300, "Acme opens a second works in York", "“York is close to our hearts,” said Bo Ray, CEO of Acme."))
    assert "only their news says so" in found.but


@pytest.mark.parametrize("form", ["Inc.", "Ltd.", "GmbH", "LLC"])
def test_k14_the_legal_form_is_no_daughter(form):
    assert _news((60, "Acme opens a second works in York", f"“York is close to our hearts,” said Ann Lee, CEO of Acme {form}"), front="<p>© 2026 Acme</p>").name == "Ann Lee"


@pytest.mark.parametrize("more", ["Acme welcomes Dana Cole, CEO of Globex, as a customer.", "Follow our CEO on the new channel of Acme.", "Acme was named best employer by the CEO club of Leeds."])
def test_k15_nothing_has_changed(more):
    assert _news((60, "Acme opens a second works in York", f"“York is close to our hearts,” said Ann Lee, CEO of Acme.</p><p>{more}")).name == "Ann Lee"


@open_
def test_k17_the_chief_of_another_house_in_the_same_sentence():
    """0.1.1 had it right."""
    assert about("Ann Lee, founder of Acme, and Bo Ray, CEO of Globex, have signed a contract for ten years.").name == "Ann Lee"
