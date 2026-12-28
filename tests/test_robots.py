"""The rules of a robots.txt, as RFC 9309 wants them read."""
import time
import tracemalloc

import pytest

from whorunsit.robots import Rules


@pytest.mark.parametrize("robots, path, allowed", [
    ("", "/", True),
    ("User-agent: *\nDisallow:", "/", True),
    ("User-agent: *\nDisallow: /", "/", False),
    ("user-agent:*\r\ndisallow:/team # not for you\r\n", "/team/ann", False),
    ("<html><body>User-agent: we have no such file</body></html>", "/", True),
    # Our own name goes before the star, wherever it stands and however it is written.
    ("User-agent: *\nDisallow: /\n\nUser-agent: Whorunsit\nAllow: /", "/", True),
    ("User-agent: *\nDisallow: /\n\nUser-agent: whorunsit", "/", True),
    ("User-agent: whorunsit/0.1\nDisallow: /\n\nUser-agent: *\nAllow: /", "/", False),
    ("User-agent: who\nDisallow: /\n\nUser-agent: decides\nDisallow: /", "/", True),
    ("User-agent: GPTBot\nUser-agent: whorunsit\nDisallow: /", "/", False),
    ("User-agent: whorunsit\nUser-agent: GPTBot\nDisallow: /", "/", False),
    ("User-agent: GPTBot\nDisallow: /\nUser-agent: *\nDisallow: /cart", "/", True),
    # One robot may have its lines in two places; an empty line or a sitemap ends nothing.
    ("User-agent: *\nDisallow: /a\n\nUser-agent: x\nDisallow: /\n\nUser-agent: *\nDisallow: /b", "/b", False),
    ("User-agent: *\n\nSitemap: https://acme.example/s.xml\nDisallow: /a", "/a", False),
    # The longest line decides, whatever the order; between two of one length the friendlier one.
    ("User-agent: *\nDisallow: /\nAllow: /team", "/team", True),
    ("User-agent: *\nAllow: /\nDisallow: /team", "/team", False),
    ("User-agent: *\nDisallow: /team\nAllow: /team", "/team", True),
    # The two signs.
    ("User-agent: *\nDisallow: /*.php$", "/a/b.php", False),
    ("User-agent: *\nDisallow: /*.php$", "/a/b.php?x=1", True),
    ("User-agent: *\nDisallow: /*?", "/a?x=1", False),
    ("User-agent: *\nDisallow: /*?", "/a", True),
    ("User-agent: *\nDisallow: /\nAllow: /$", "/", True),
    ("User-agent: *\nDisallow: /\nAllow: /$", "/a", False),
    ("User-agent: *\nDisallow: /a*b*c$", "/a-b-bc", False),
    ("User-agent: *\nDisallow: /ab*bc$", "/abc", True),
    ("User-agent: *\nDisallow: *", "/a", False),
    # One letter written in two ways.
    ("User-agent: *\nDisallow: /über", "/%C3%BCber-uns", False),
    ("User-agent: *\nDisallow: /%c3%bcber", "/%C3%BCber-uns", False),
])
def test_who_may_read_what(robots, path, allowed):
    assert Rules(robots, "whorunsit").allow(path) is allowed


@pytest.mark.parametrize("value, seconds", [("2", 2), ("0.7", 0.7), ("10 # please", 10), ("", 0), ("nan", 0), ("inf", 0), ("-3", 0), ("9" * 5000, 999_999_999)])
def test_the_pause_a_site_wants(value, seconds):
    assert Rules(f"User-agent: *\nCrawl-delay: {value}", "whorunsit").delay == seconds


def test_the_pause_somebody_else_must_leave_is_not_ours():
    assert Rules("User-agent: GPTBot\nCrawl-delay: 9\n\nUser-agent: *\nDisallow: /cart", "whorunsit").delay == 0


@pytest.mark.parametrize("names", ["User-agent: *\n" * 1_000, "User-agent: whorunsit\nUser-agent: *\n" * 500, "".join(f"User-agent: {a}{b}\n" for a in "abcdefghijklmnopqrstuvwxyz" for b in "abcdefghijklmnopqrstuvwxyz") + "User-agent: *\n"])
def test_a_file_with_a_thousand_names_before_its_rules(names):
    """Each rule was kept once for every name above it: half a megabyte of robots.txt took 44 gigabytes of memory."""
    tracemalloc.start()
    rules = Rules(names + "Disallow: /x\n" * 2_000, "whorunsit")
    most = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert not rules.allow("/x") and len(rules._paths) <= 2_000 and most < 3_000_000


def test_a_hostile_file_costs_no_time():
    rules = Rules("User-agent: *\n" + ("Disallow: /" + "*a" * 30 + "*b$\n") * 3 + "Disallow: /" + "*a" * 200_000, "whorunsit")
    began = time.monotonic()
    assert rules.allow("/" + "a" * 5000)
    assert time.monotonic() - began < 2
