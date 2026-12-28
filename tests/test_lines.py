"""A page the way somebody sees it."""
import time

import pytest

from whorunsit import lines as lines_module
from whorunsit.lines import QUOTE, read


def lines(html):
    return read(html).lines


@pytest.mark.parametrize("html, seen", [
    ("<div><h3>Ann Lee</h3><p>Founder &amp; CEO</p></div>", ["Ann Lee", "Founder & CEO"]), ("Ann <b>Lee</b>, <i>CEO</i>", ["Ann Lee , CEO"]), ("Ann Lee<br>CEO<br/>Acme", ["Ann Lee", "CEO", "Acme"]), ("<td>Ann Lee<td>CEO", ["Ann Lee", "CEO"]),
    ("<!-- <p>Dana Cole</p><p>CEO</p> --><p>Ann Lee</p>", ["Ann Lee"]), ("<!doctype html><?xml version='1'?><p>Ann</p>", ["Ann"]), ("<!--><p>Ann</p>", ["Ann"]), ("<p>Ann</p><!-- never closed <p>Bo</p>", ["Ann"]),
    ("<script>var a = '<p>Dana Cole</p>';</script><style>p{}</style><noscript>Dana</noscript><template><p>Dana</p></template><p>Ann</p>", ["Ann"]), ("<SCRIPT>x</Script ><p>Ann</p>", ["Ann"]), ("<svg/><p>Ann</p><svg></svg>", ["Ann"]),
    ("<script>never closed <p>Ann</p>", ["never closed", "Ann"]), ("<p title='a > b'>Ann</p>", ["Ann"]), ("""<p data-card='<b class="x">Bo Ray</b>'>Ann</p>""", ["Ann"]), ('<p title="never closed>Ann</p>', ["Ann"]), ("5 < 6 and <p>7 > 6</p>", ["5 < 6 and", "7 > 6"]),
    ("Geschäfts­führer​", ["Geschäftsführer"]), ("<p>  Ann \n\t Lee </p><p> </p>", ["Ann Lee"]), ("", []), ("<", ["<"]), ("<p", []), ("Ann", ["Ann"]),
    ("<img alt='Photo of Ann Lee'><p>CEO</p>", ["Ann Lee", "CEO"]), ("<img alt='A red door'><img alt='ann-lee-2.jpg'><p>CEO</p>", ["CEO"]), ("<blockquote>Acme saved us weeks</blockquote>", [f"{QUOTE}Acme saved us weeks"]),
])
def test_what_is_text_and_where_a_line_ends(html, seen):
    assert lines(html) == seen


def test_which_lines_stand_in_one_box():
    sheet = read("<section><div><p>Ann Lee</p><p>CEO</p></div><div><p>Bo Ray</p><p>Head of Sales</p></div></section>")
    assert sheet.boxes == {(0, 2), (2, 4), (0, 4)}
    assert read("<div>" + "<p>x</p>" * 40 + "</div>").boxes == set()          # no card is so long


def test_headings_links_and_what_the_page_says_of_itself():
    sheet = read("<head><title>Acme | Home</title><base href='/en/'><meta property='og:site_name' content='Acme  Robotics'><meta name=description content=Robots><time datetime='2024-05-01'>1 May</time></head>"
                 "<h2>Our team</h2><h5>small</h5><a href='/team?a=1&amp;b=2'>Meet <b>the</b> team</a><p>Ann</p><a href='https://www.linkedin.com/in/ann-lee'><svg></svg></a><a>no address</a>")
    assert sheet.heads == [(2, "Our team")]
    assert sheet.links == [("Meet the team", "/team?a=1&b=2", 4), ("", "https://www.linkedin.com/in/ann-lee", 6)]
    assert sheet.about == {"title": "Acme | Home", "base": "/en/", "og:site_name": "Acme Robotics", "description": "Robots", "time": "2024-05-01"}


def test_a_large_page_is_read_in_under_two_seconds():
    person = "<div class='card' data-id='17'><img src='a.jpg' alt='Portrait'><h3 class='name'>Ann Lee</h3><p class='job'>Head of <b>Sales</b></p><a href='mailto:x@acme.com'>Mail</a></div>\n"
    html = "<body>" + person * (2_500_000 // len(person))
    began = time.process_time()
    assert len(read(html).lines) == lines_module.MOST_LINES
    assert time.process_time() - began < 2


@pytest.mark.parametrize("piece, most", [("<p>a", 20_000), ("<p>CEO</p>", 20_000), ("<tr><td>Ann Lee<td>CEO", 20_000), ("<ul><li>", 0), ("<b>", 0)])
def test_a_page_has_an_end(piece, most):
    """Three megabytes can be a million lines, or a million tags, and twelve such pages took more than two minutes."""
    began = time.process_time()
    sheet = read(piece * (3_000_000 // len(piece)))
    assert len(sheet.lines) == most and sheet.size > 1_000_000
    assert time.process_time() - began < 4


def test_an_ordinary_page_is_read_to_its_end():
    assert read("<p>Ann Lee</p>" * 15_000 + "<p>the end</p>").lines[-1] == "the end"
    assert read("<script>" + "x" * 2_900_000 + "</script><style>" + "x" * 90_000 + "</style><img src='data:" + "x" * 900_000 + "'><p>the end</p>").size < 300


@pytest.mark.parametrize("html", [
    "<div>", "<p>a</p>", "<", "<a ", "<a href='", "<a x=\"'>", "<!--", "<script>", "</div>", "a", "&amp", "<a href=x>", "<svg>", "=", " ", "<b>x</p>",
])
def test_a_page_built_to_hurt(html):
    began = time.process_time()
    for page in (html * (800_000 // len(html)), html * 100_000 + "</p>" * 100_000, "<meta " + html * (800_000 // len(html)) + ">"):
        read(page)
    assert time.process_time() - began < 10
