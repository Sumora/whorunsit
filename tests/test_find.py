"""From what somebody types to an answer."""
import pytest
from conftest import KEY
from made_up import HOME, Says, Website, cards, links

from whorunsit import Answer, find, registers, removed, whorunsit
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
    assert answer and list(answer.as_dict()) == ["website", "company", "name", "job", "level", "but", "pages", "others", "why", "cents", "seconds"]


def test_nobody_says_why():
    answer = whorunsit("acme.com", reader=Website("<p>We sell bread.</p>"), model=None)
    assert not answer and (answer.level, answer.why) == ("nobody", "no page that we could read says who runs it")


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

@pytest.mark.parametrize("typed, host", [("acme.com", "acme.com"), (" WWW.Acme.com/en ", "www.acme.com"), ("http://acme.co.uk", "acme.co.uk"), ("bäcker.de", "xn--bcker-gra.de")])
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


def test_nothing_falls_out_of_an_empty_answer():
    assert Answer("acme.com").as_dict()["level"] == "nobody"


@pytest.mark.parametrize("line", ["212-555-0147", "(212) 555-0147", "91 98765 43210", "ann (at) acme.com", "ann at acme dot com", "born 3 May 1970"])
def test_no_contact_however_it_is_written(line):
    team = f"<div><p>Ann Lee</p><p>Founder & CEO</p><p>{line}</p></div>"
    words = whorunsit("acme.com", reader=Website(links("team"), team=team), model=Says(ANN)).pages[0].words
    assert words.startswith("Ann Lee | Founder & CEO") and not any(part in words for part in ("0147", "98765", "acme", "1970"))


def test_no_contact_in_the_job_either():
    team = "<div><p>Ann Lee</p><p>CEO, ann.lee@acme.com</p></div>"
    assert "@" not in whorunsit("acme.com", reader=Website(links("team"), team=team), model=Says(("Ann Lee", "Ann Lee", "CEO, ann.lee@acme.com", "TOP"))).job


@pytest.mark.parametrize("front, more", [("<meta http-equiv=refresh content='0; url=http://[x'>", {}), ("<base href='http://[x'>" + links("team"), {}),
                                         ("", {"robots.txt": "Sitemap: http://[x\n"}), ("", {"sitemap.xml": "<urlset><loc>http://[x/team</loc><loc>https://acme.com/our-team</loc></urlset>"})])
def test_an_address_that_is_none_costs_nothing_but_itself(front, more):
    website = Website(front)
    website.pages |= {HOME + name: text for name, text in more.items()}
    assert whorunsit("acme.com", reader=website, model=None).why
