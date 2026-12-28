"""A page that was built to hurt costs seconds and never minutes."""
import time

import pytest

from whorunsit import core, evidence, registers, web
from whorunsit.lines import Sheet, read
from whorunsit.reading import Reading
from whorunsit.web import Page


@pytest.mark.parametrize("piece", ["<div>", "<script>", "<a x=\"'>", "CEO ", "Ann ", "<p>Ann Lee</p><p>CEO</p>", "CEO: Ann, ", "- ", "| ", "Dr. ", "A.", "Ann-", "0 ", "(", "retired ", "<a href='/team/ann-lee'>Ann Lee</a>", "\"", "\\", "[", "1234 ", "@", "İ"])
def test_a_page_built_to_hurt(piece):
    began = time.process_time()
    for text in (piece * (300_000 // len(piece)), "<p>Ann Lee CEO</p>" * 20 + "<script>" + piece * (150_000 // len(piece)) + "</script>", "<script type='application/ld+json'>" + piece * (150_000 // len(piece))):
        reading = Reading(Page("https://acme.no/", 200, text), lambda url: Page(url, 404, "", "not found"))
        evidence.best(reading.found)
        reading.identity()
        core.from_rules("acme.no", "Acme AS", reading)
        registers.officers("acme.no", "Acme AS", reading.sheets, lambda address: None)
    assert time.process_time() - began < 12


@pytest.mark.parametrize("piece, most", [("<p>CEO</p>", 6), ("<ul><li>", 4), ("<p>Ann Lee is here.</p>", 6)])
def test_a_website_has_an_end(piece, most):
    """Twelve pages of three megabytes each: after eight million letters it is enough, and what was read is judged."""
    asked = []

    def get(url):
        asked.append(url)
        return Page(url, 200, f"<title>{url}</title>" + piece * (3_000_000 // len(piece)))
    links = "".join(f"<a href='/{name}'>{name}</a>" for name in ("team", "about", "contact", "impressum", "governance", "management", "about-us", "our-story", "leadership", "history"))
    Reading(Page("https://acme.com/", 200, links), get)
    assert 2 <= len(asked) <= most


def test_a_robots_file_of_empty_lines():
    """It is looked through for the address of the site map. Half a million empty lines held the whole program for an hour."""
    def get(url):
        return Page(url, 200, "User-agent: *\nAllow: /\n" + "\n" * 25_000) if url.endswith("robots.txt") else Page(url, 404, "", "not found")
    began = time.process_time()
    Reading(Page("https://acme.com/", 200, "<h1>Acme</h1>"), get)
    assert time.process_time() - began < 1


@pytest.mark.parametrize("robots", ["Sitemap: https://acme.com/map.xml", "User-agent: *\r\n\r\n \t sitemap:https://acme.com/map.xml\r\n", "\n\n\nSITEMAP:\thttps://acme.com/map.xml #x"])
def test_the_site_map_a_robots_file_names(robots):
    asked = []
    Reading(Page("https://acme.com/", 200, "<h1>Acme</h1>"), lambda url: asked.append(url) or (Page(url, 200, robots) if url.endswith("robots.txt") else Page(url, 404, "", "not found")))
    assert "https://acme.com/map.xml" in asked and "https://acme.com/sitemap.xml" not in asked


@pytest.mark.parametrize("ending, word", [("fr", "immatricul"), ("com", "krajsk"), ("com", "městsk")])
def test_a_page_of_one_word_and_the_registers(ending, word):
    """Lines of nothing but the beginning of a word that a register's number may stand behind: three megabytes took eight minutes in French."""
    sheet = Sheet(lines=[word * (1490 // len(word))] * (60 if ending == "fr" else 1500))
    began = time.process_time()
    assert registers.officers(f"acme.{ending}", "Acme", [("home", f"https://acme.{ending}/", sheet)], get=lambda address: None) == []
    assert time.process_time() - began < 1


@pytest.mark.parametrize("body, header", [(b"<" * 100 + b"charset=" + b" " * 3_900, ""), (b"<" * 2_000 + b"charset=" + b" " * 2_000, ""), (b"x", "text/html; charset=" + " " * 16_000 + ";")])
def test_letters_that_a_page_names_with_a_thousand_spaces(body, header):
    """The first four kilobytes of any page, or the header before it, were enough to hold the program for minutes."""
    began = time.process_time()
    assert web._text(body, header) == body.decode()
    assert time.process_time() - began < 1


@pytest.mark.parametrize("sign, seen", [("&#" + "1" * 5_000 + ";", "\ufffd"), ("&#" + "0" * 5_000 + "65;", "\ufffd"), ("&#x" + "f" * 5_000, "\ufffd"), ("&#0065;", "A"), ("&#228;&#xE4;", "ää"), ("&#1234567;", "\ufffd")])
def test_the_number_of_a_letter_that_nobody_can_read(sign, seen):
    """Python refuses to read a number of more than 4,300 digits, and the whole program ended there."""
    assert read(f"<p>Ann {sign}</p>").lines == [f"Ann {seen}"]
