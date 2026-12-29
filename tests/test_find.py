"""From what somebody types to an answer."""
import time

import pytest
from conftest import KEY
from made_up import HOME, Says, Website, cards, links

from whorunsit import Answer, find, registers, removed, web, whorunsit
from whorunsit.find import NotAWebsite
from whorunsit.model import Model
from whorunsit.registers import Officer
from whorunsit.web import Page

TEAM = cards(("Ann Lee", "Founder & CEO"), ("Bo Ray", "Head of Sales"))
ANN = ("Ann Lee", "Ann Lee", "Founder & CEO", "TOP")


@pytest.fixture(autouse=True)
def no_register(monkeypatch):
    monkeypatch.setattr(registers, "fetch", lambda address: None)


def test_an_answer():
    answer = whorunsit("acme.com", reader=Website(links("team"), team=TEAM), model=Says(ANN))
    assert (answer.website, answer.company, answer.name, answer.job, answer.level, answer.pages[0].url, answer.why) == ("acme.com", "Acme", "Ann Lee", "Founder & CEO", "sure", HOME + "team", "")
    assert answer and list(answer.as_dict()) == ["website", "company", "name", "job", "level", "but", "pages", "others", "why", "cents", "seconds", "profile"]


def test_nobody_says_why():
    answer = whorunsit("acme.com", reader=Website("<p>We sell bread.</p>"), model=None)
    assert not answer and (answer.level, answer.why) == ("nobody", "nobody was found on the pages that were read")


def test_a_website_that_cannot_be_read():
    answer = whorunsit("acme.com", reader=Website(at="https://other.com/"), model=None)
    assert answer.why.startswith("the website could not be read: ") and not answer


def test_when_the_model_does_not_answer_the_rules_do():
    answer = whorunsit("acme.com", reader=Website(links("team"), team=TEAM), model=Says(None))
    assert (answer.name, answer.level, answer.but) == ("Ann Lee", "likely", "found by rules alone")


def test_the_register_is_asked_only_where_the_website_leaves_a_doubt(monkeypatch):
    asked = []
    monkeypatch.setattr(registers, "officers", lambda *given, **more: asked.append(given) or [Officer("Eva Holm", "Daglig leder", True, "Register", "https://register.example/1", "Acme AS")])
    assert whorunsit("acme.com", reader=Website(links("team"), team=TEAM), model=Says(ANN)).name == "Ann Lee" and not asked
    silent = Website("<p>Bread.</p>", at="https://acme.no/")
    assert whorunsit("acme.no", "Acme AS", reader=silent, model=None).level == "sure"
    assert not whorunsit("acme.no", "Acme AS", reader=silent, model=None, register=False)


AGENCY = {"navn": "GLOBEX WEB AS"}, {"rollegrupper": [{"roller": [{"type": {"kode": "DAGL"}, "person": {"navn": {"fornavn": "Bo", "etternavn": "Ray"}}}]}]}


def test_the_number_of_whoever_made_the_website(monkeypatch):
    """The only number on the page is that of the web agency, and the register says so."""
    monkeypatch.setattr(registers, "fetch", lambda address: AGENCY[address.endswith("/roller")])
    site = Website("<h1>Acme</h1><p>Pumps and pipes</p><p>Website made by Globex Web AS, org.nr. 974 760 673</p>", at="https://acme.no/")
    answer = whorunsit("acme.no", reader=site, model=None)
    assert (answer.level, answer.but) == ("likely", "the register speaks of another company")
    assert whorunsit("globex.no", reader=Website("<h1>Globex</h1><p>Globex Web AS, org.nr. 974 760 673</p>", at="https://globex.no/", title="Globex"), model=None).level == "sure"


def bought(**pages):
    """acme.com was sold and leads to globex.com."""
    class Bought(Website):
        def get(self, url):
            return super().get("https://globex.com/" if "acme.com" in url else url)
    return Bought(links("team"), at="https://globex.com/", title="Globex", **pages)


@pytest.mark.parametrize("model, team, level, but", [
    (Says(("Ann Lee", "Ann Lee", "Founder & CEO", "TOP")), TEAM, "likely", "acme.com leads to globex.com"), (None, TEAM, "likely", "found by rules alone; acme.com leads to globex.com"),
    (Says(("Ann Lee", "Ann Lee", "Founder & CEO", "TOP")), TEAM + "<p>Acme is a brand of Globex.</p>", "sure", ""),
])
def test_an_address_that_leads_to_another_company(model, team, level, but):
    answer = whorunsit("acme.com", reader=bought(team=team), model=model, register=False)
    assert (answer.name, answer.level, answer.but) == ("Ann Lee", level, but)


def test_an_address_that_leads_to_the_same_company():
    class Moved(Website):
        def get(self, url):
            return super().get(url.replace("acme.de", "acme.com"))
    assert whorunsit("acme.de", reader=Moved(links("team"), team=TEAM), model=Says(ANN), register=False).level == "sure"


def test_the_model_of_the_environment_and_its_limit(monkeypatch, wire):
    monkeypatch.setenv("GEMINI_API_KEY", KEY)
    answer = whorunsit("acme.com", reader=Website(links("team"), team=TEAM), max_cents=0)
    assert answer.name == "Ann Lee" and answer.cents == 0 and not wire.asked
    monkeypatch.setenv("WHORUNSIT_MODEL", "nobody/knows")
    with pytest.raises(ValueError):
        whorunsit("acme.com", reader=Website())


def test_a_real_question_goes_to_the_model_and_its_price_into_the_answer(wire):
    said = lambda text: {"status": "completed", "steps": [{"type": "model_output", "content": [{"type": "text", "text": text}]}], "usage": {"total_input_tokens": 1000, "total_output_tokens": 100}}
    wire.says(said("1;Ann Lee;Founder & CEO;TOP"))
    wire.says(said("YES;THIS;TOP;YES;NO;95"))
    wire.says(said("NOTHING; Ann Lee | Founder & CEO"))
    answer = whorunsit("acme.com", reader=Website(links("team"), team=TEAM), model=Model("gemini/gemini-3.5-flash-lite", KEY))
    assert (answer.level, answer.cents) == ("sure", 0.165) and KEY not in repr(answer)


# People who asked not to be named.

def test_whoever_asked_out_is_not_named(monkeypatch):
    monkeypatch.setattr(removed, "_fingerprints", lambda: {removed.fingerprint("Ann Lee", "acme.com")})
    answer = whorunsit("acme.com", reader=Website(links("team"), team=TEAM), model=Says(ANN))
    assert not answer and "Ann" not in str(answer)
    bo = whorunsit("acme.com", reader=Website(links("team"), team=cards(("Ann Lee", "Chair"), ("Bo Ray", "CEO"))), model=Says(("Bo Ray", "Bo Ray", "CEO", "TOP")))
    assert bo.name == "Bo Ray" and "Ann" not in str(bo)


def test_no_mail_address_and_no_telephone_number_in_the_proof():
    team = "<div><p>Ann Lee</p><p>Founder & CEO</p><p>ann.lee@acme.com</p><p>+47 22 33 44 55</p></div>"
    words = whorunsit("acme.com", reader=Website(links("team"), team=team), model=Says(ANN)).pages[0].words
    assert "Ann Lee | Founder & CEO" in words and "@" not in words and "22" not in words


# What is typed.

@pytest.mark.parametrize("typed, host", [("acme.com", "acme.com"), (" WWW.Acme.com/en ", "www.acme.com"), ("http://acme.co.uk", "acme.co.uk"), ("bäcker.de", "xn--bcker-gra.de"),
                                         ("acme.com\u200b", "acme.com"), ("\ufeffacme.com", "acme.com"), ("ac\u00adme.com\u200d", "acme.com"), ("\u200eacme.com\u200c", "acme.com"),
                                         ("\u0646\u0627\u0645\u0647\u200c\u0627\u06cc.com", "xn--mgba3gch31f060k.com")])
def test_a_website(typed, host):
    assert find._start(typed).host == host


@pytest.mark.parametrize("typed", ["", "ann lee", "ann@acme.com", "localhost", "127.0.0.1", "http://[::1]/", "linkedin.com/in/ann-lee", "https://www.facebook.com/acme", "ftp://acme.com"])
def test_no_website(typed):
    with pytest.raises(NotAWebsite) as no:
        whorunsit(typed, reader=Website(), model=None)
    assert "acme.com" in str(no.value) and "ann" not in str(no.value).lower()


def test_with_www_without_it_and_without_https():
    site = Website()
    site.pages = {"http://www.acme.com/": Page("http://www.acme.com/", 200, "<p>Hello</p>")}
    tried = []
    site.get = lambda url: tried.append(url) or site.pages.get(url, Page(url, 0, "", "cannot connect"))
    assert find.Site(find._start("acme.com"), site).front.text
    assert tried == ["https://acme.com/", "https://www.acme.com/", "http://acme.com/", "http://www.acme.com/"]


def test_a_broken_certificate_and_a_page_without_one():
    """Nobody is safer when we do not read the page that everybody can read. It is read once more with www first: a certificate may be for that name only."""
    tried = []
    for good, order in (("http://acme.com/", ["https://acme.com/", "https://www.acme.com/", "http://acme.com/"]), ("https://www.acme.com/", ["https://acme.com/", "https://www.acme.com/"])):
        site = Website()
        site.get = lambda url, good=good: tried.append(url) or (Page(url, 200, "<p>Hello</p>") if url == good else Page(url, 0, "", "cannot connect", "its certificate is not valid: expired"))
        assert find.Site(find._start("acme.com"), site).front.url == good and tried == order
        tried.clear()


def test_a_website_that_says_no_is_not_asked_through_another_door():
    tried = []
    site = Website()
    site.get = lambda url: tried.append(url) or Page(url, 403, "", "refused", "the site answers with 403")
    assert not find.Site(find._start("acme.com"), site).front.text and tried == ["https://acme.com/"]


def test_a_website_has_a_minute_and_what_was_read_is_judged(monkeypatch):
    """Eleven pages that arrive drop by drop: each has its own limit, and all together took four and a half minutes."""
    ends = []

    class Reader(Website):
        def get(self, url):
            ends.append(web._CLOCK.ends - time.monotonic())
            return super().get(url)
    assert whorunsit("acme.com", reader=Reader(links("team"), team=TEAM), model=None).name == "Ann Lee"
    assert len(ends) == 2 and all(55 < left <= 60 for left in ends) and web._CLOCK.ends > 1e300


def test_nothing_falls_out_of_an_empty_answer():
    assert Answer("acme.com").as_dict()["level"] == "nobody"


@pytest.mark.parametrize("line", ["212-555-0147", "(212) 555-0147", "91 98765 43210", "ann (at) acme.com", "ann at acme dot com", "born 3 May 1970",
                                  "ann.lee＠acme.com", "ann.lee AT acme.com", "ann AT acme.co.uk", "+47‑21‑29‑87‑65", "+1·212·555·0147", "+47·98765"])
def test_no_contact_however_it_is_written(line):
    team = f"<div><p>Ann Lee</p><p>Founder & CEO</p><p>{line}</p></div>"
    words = whorunsit("acme.com", reader=Website(links("team"), team=team), model=Says(ANN)).pages[0].words
    assert words.startswith("Ann Lee | Founder & CEO") and not any(part in words for part in ("0147", "98765", "acme", "1970"))


@pytest.mark.parametrize("line", ["2012‑2019", "Head of Sales AT Acme", "CEO at Acme.com", "Co‑founder · CEO", "10 · 20 · 30"])
def test_what_only_looks_like_a_contact_stays(line):
    assert find._plain(f"Ann Lee | {line}") == f"Ann Lee | {line}"


@pytest.mark.parametrize("title, called", [("Acme ann.lee@example.com", "Acme"), ("Acme Pumps +47 22 33 44 55", "Acme Pumps"), ("Acme 24/7", "Acme 24/7"), ("Acme " + "a@" * 500_000, "Acme")])
def test_no_contact_in_the_name_of_the_company_either(title, called):
    """Small firms do put their telephone into the title of their website."""
    began = time.process_time()
    assert whorunsit("acme.com", reader=Website(links("team"), team=TEAM, title=title), model=None).company == called
    assert time.process_time() - began < 10


def test_no_contact_in_the_job_either():
    team = "<div><p>Ann Lee</p><p>CEO, ann.lee@acme.com</p></div>"
    assert "@" not in whorunsit("acme.com", reader=Website(links("team"), team=team), model=Says(("Ann Lee", "Ann Lee", "CEO, ann.lee@acme.com", "TOP"))).job


@pytest.mark.parametrize("front, more", [("<meta http-equiv=refresh content='0; url=http://[x'>", {}), ("<base href='http://[x'>" + links("team"), {}),
                                         ("", {"robots.txt": "Sitemap: http://[x\n"}), ("", {"sitemap.xml": "<urlset><loc>http://[x/team</loc><loc>https://acme.com/our-team</loc></urlset>"})])
def test_an_address_that_is_none_costs_nothing_but_itself(front, more):
    website = Website(front)
    website.pages |= {HOME + name: text for name, text in more.items()}
    assert whorunsit("acme.com", reader=website, model=None).why
