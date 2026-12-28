"""Which pages of a website are opened, and in which order."""
import time

import pytest
from made_up import HOME, links

from whorunsit import pages
from whorunsit.lines import read


def tour(html, at=HOME, most=20):
    way, found = pages.Tour(at, read(html)), []
    while len(found) < most and (one := way.next()):
        found.append((one[0], one[1].removeprefix(at)))
    return found


def test_the_most_telling_pages_come_first():
    assert [kind for kind, _ in tour(links("contact", "about", "team", "impressum", "products", "blog", "jobs"))][:4] == ["team", "law", "about", "contact"]


def test_no_page_twice():
    found = tour("<a href='/team'>x</a><a href='/team/'>x</a><a href='https://www.acme.com/team?x=1#top'>x</a>")
    assert [address for kind, address in found if kind == "team"] == ["team"]


@pytest.mark.parametrize("html, kind", [
    ("<a href='/p/7'>Unser Team</a>", "team"), ("<a href='/x.html'>Quiénes somos</a>", "about"), ("<a href='/o-nas/'>x</a>", "about"), ("<a href='/uk-leadership-team'></a>", "team"), ("<a href='/x'>Impresszum</a>", "law"),
    ("<a href='/%D0%B7%D0%B0-%D0%BD%D0%B0%D1%81'>x</a>", "about"), ("<a href='/x'>会社概要</a>", "about"), ("<a href='/x'>Kapcsolat</a>", "contact"), ("<a href='/?page_id=12'>Our team</a>", "team"),
])
def test_a_page_is_known_by_its_address_or_by_the_words_of_the_link(html, kind):
    assert [one for one, address in tour(html) if address.startswith(("p/7", "x", "o-nas", "uk-", "%D0", "?page_id"))] == [kind]


@pytest.mark.parametrize("html", [
    "<a href='https://globex.com/team'>Team</a>", "<a href='/team-building'>Team building</a>", "<a href='/careers/team'>Team</a>", "<a href='/team.pdf'>Team</a>", "<a href='http://['>Team</a>",
    "<a href='mailto:team@acme.com'>Team</a>", "<a href='/a/b/c/d/e/f/g/team'>Team</a>", "<a>Team</a>", "<a href='/shop/team'>Team</a>",
])
def test_what_is_no_page_about_its_people(html):
    assert tour(html) == tour("")                      # only the guesses that every website gets


def test_guesses_only_where_the_links_show_no_such_page():
    assert ("team", "team") in tour("<p>Loading ...</p>") and ("law", "impressum") in tour("", "https://acme.de/")
    assert ("team", "team") not in tour(links("about-us"))


def test_a_site_map_shows_more():
    way = pages.Tour(HOME, read(links("about")))
    maps = way.take_map("<sitemapindex><loc>https://acme.com/post-sitemap.xml</loc><loc>https://acme.com/page-sitemap.xml</loc><loc>https://globex.com/page.xml</loc></sitemapindex>")
    assert maps == [HOME + "page-sitemap.xml", HOME + "post-sitemap.xml"]
    way.take_map("<urlset><url><loc>\n  <![CDATA[ https://acme.com/company/management-board ]]></loc></url></urlset>")
    assert HOME + "company/management-board" in [way.next()[1] for _ in range(2)]


@pytest.mark.parametrize("piece", [" ", "\n", "<loc> ", "<loc><![CDATA[ "])
def test_a_site_map_of_spaces(piece):
    """The time grew with the square of the spaces: two megabytes of them, two kilobytes when packed, would have taken sixteen hours."""
    way, began = pages.Tour(HOME, read("")), time.process_time()
    assert way.take_map("<loc>" + piece * (30_000 // len(piece)) + "<") == []
    assert time.process_time() - began < 1


def test_a_page_that_was_not_read_after_all_is_offered_again():
    way = pages.Tour(HOME, read(links("team")))
    one = way.next()
    way.back(one)
    assert way.next() == one


@pytest.mark.parametrize("text, is_one", [("<h1>Making sure you're not a bot!</h1>", True), ("<title>Just a moment...</title>", True), ("Verify you are human", True), ("<p>Our team</p>", False), ("Just a moment..." + " " * 70_000, False)])
def test_a_page_that_asks_whether_we_are_a_machine(text, is_one):
    assert pages.asks_for_a_human(text) is is_one
