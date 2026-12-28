"""The reader against a server that behaves as badly as each test wants. Nothing here needs the internet.

The reader refuses 127.0.0.1, and no option and no variable changes that. So the tests hand it a small internet of
their own, `Reader(_internet=...)`: made-up names with public addresses, and whoever dials one of these is connected
to the server of this test. Every check of the reader stays switched on."""
import dataclasses
import gzip
import pathlib
import shutil
import socket
import socketserver
import ssl
import subprocess
import threading
import time
import tracemalloc
import zlib
from itertools import pairwise

import pytest

from whorunsit import __version__, web
from whorunsit.web import Page, Reader

HOME = "http://acme.example/"


def reply(body="", status=200, **headers):
    """One whole answer of a web server, byte for byte. A header set to None is left out."""
    body = body.encode() if isinstance(body, str) else body
    fields = {"Content-Type": "text/html; charset=utf-8", "Content-Length": len(body)}
    fields.update((name.replace("_", "-"), value) for name, value in headers.items())
    head = f"HTTP/1.1 {status} So\r\n" + "".join(f"{name}: {value}\r\n" for name, value in fields.items() if value is not None)
    return head.encode() + b"\r\n" + body


def to(address, status=302):
    return reply(status=status, Location=address)


def slowly(answer, every=0.05):
    """A server that sends one byte and then rests."""
    def send(sock):
        for n in range(len(answer)):
            sock.sendall(answer[n:n + 1])
            time.sleep(every)
    return send


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        head = b""
        while b"\r\n\r\n" not in head:
            some = self.request.recv(65536)
            if not some:
                return
            head += some
        first, *lines = head.decode("latin-1").split("\r\n")
        headers = dict(line.split(": ", 1) for line in lines if line)
        what = headers["Host"] + first.split(" ")[1]
        self.server.asked.append(what)
        self.server.times.append(time.monotonic())
        self.server.headers.append(headers)
        answer = self.server.pages.get(what, reply("nothing here", 404))
        if callable(answer):
            answer(self.request)
        else:
            self.request.sendall(answer)


class Internet(socketserver.ThreadingTCPServer):
    """Names, their addresses, and one server that answers for all of them."""
    daemon_threads = True
    request_queue_size = 50

    def __init__(self, tls=None):
        super().__init__(("127.0.0.1", 0), Handler)
        self.tls = tls
        self.pages = {}         # "acme.example/team" -> a whole answer, or a function that gets the connection
        self.names = {}         # a name -> its addresses, an exception, or a function; any other name is at 8.8.8.8
        self.asked, self.times, self.headers, self.spoken = [], [], [], []
        self.looked_up, self.dialled = [], []
        threading.Thread(target=self.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()

    def look_up(self, host):
        self.looked_up.append(host)
        found = self.names.get(host, ["8.8.8.8"])
        found = found() if callable(found) else found
        if isinstance(found, Exception):
            raise found
        return found

    def dial(self, address, port, seconds):
        self.dialled.append(f"{address} {port}")
        return socket.create_connection(self.server_address, seconds)

    def get_request(self):
        sock, who = super().get_request()
        if self.tls:
            sock = self.tls.wrap_socket(sock, server_side=True)
            self.spoken.append(sock.selected_alpn_protocol())
        return sock, who

    def handle_error(self, request, client_address):
        pass                    # the reader hung up, as it should


@pytest.fixture
def net():
    internet = Internet()
    yield internet
    internet.shutdown()
    internet.server_close()


@pytest.fixture
def quick(monkeypatch):
    """No pause between two requests, so that a test takes no longer than it must."""
    monkeypatch.setattr(web, "PAUSE", 0.0)


@pytest.fixture
def reader(net, quick):
    return Reader(_internet=net)


def pages_asked(net):
    return [what for what in net.asked if not what.endswith("/robots.txt")]


# An ordinary page.

def test_reads_a_page(net, reader):
    net.pages["acme.example/team"] = reply("<h1>Ann Lee, Managing Director</h1>")
    assert reader.get("http://acme.example/team") == Page("http://acme.example/team", 200, "<h1>Ann Lee, Managing Director</h1>")


def test_a_page_is_small_and_cannot_be_changed():
    assert [f.name for f in dataclasses.fields(Page)] == ["url", "status", "text", "reason", "note"]
    with pytest.raises(dataclasses.FrozenInstanceError):
        Page("https://acme.example/", 200, "hello").text = "other"


def test_says_who_it_is_and_brings_nothing_else(net, reader):
    net.pages["acme.example/"] = reply("hello", Set_Cookie="visitor=1")
    reader.get(HOME)
    reader.get(HOME)
    for sent in net.headers:
        assert sent["User-Agent"] == "Mozilla/5.0 (compatible; whorunsit/0.1; +https://pypi.org/project/whorunsit/)"
        assert not {"Cookie", "Authorization", "Referer"} & set(sent)
    assert __version__.startswith("0.1.")       # the User-Agent names it: change both


def test_follows_a_redirect_and_says_where_the_page_stands(net, reader):
    net.pages.update({"acme.example/": to("http://www.acme.example/en", 301), "www.acme.example/en": to("team/", 307), "www.acme.example/team/": reply("Bo Ray")})
    assert reader.get(HOME) == Page("http://www.acme.example/team/", 200, "Bo Ray")


@pytest.mark.parametrize("url, asked", [
    ("http://acme.example", "acme.example/"),
    ("HTTP://ACME.example.:80/Team#board", "acme.example/Team"),
    ("http://acme.example/über uns/geschäftsführung?wer=chefin&ü", "acme.example/%C3%BCber%20uns/gesch%C3%A4ftsf%C3%BChrung?wer=chefin&%C3%BC"),
    ("http://acme.example/%C3%BCber?a=1%20b", "acme.example/%C3%BCber?a=1%20b"),
    ("http://faß.example/", "xn--fa-hia.example/"),
    ("http://ann:secret@acme.example/", "acme.example/"),
])
def test_writes_an_address_the_way_the_network_wants_it(net, reader, url, asked):
    net.pages[asked] = reply("hello")
    page = reader.get(url)
    assert (page.text, page.url, pages_asked(net)) == ("hello", "http://" + asked, [asked])


def test_a_front_page_that_is_not_there_in_our_language(net, reader):
    """One website in a hundred sends whoever would like English to /en, and has no such page."""
    net.pages["acme.example/"] = lambda sock: sock.sendall(to("/en") if "Accept-Language" in net.headers[-1] else reply("<p>Guten Tag</p>"))
    assert reader.get(HOME) == Page(HOME, 200, "<p>Guten Tag</p>")
    assert pages_asked(net) == ["acme.example/", "acme.example/en", "acme.example/"]


def test_any_other_page_that_is_not_there_is_asked_for_once(net, reader):
    net.pages["acme.example/team"] = to("/en/team")
    assert reader.get(HOME + "team").reason == reader.get(HOME).reason == "not found"
    assert pages_asked(net) == ["acme.example/team", "acme.example/en/team", "acme.example/"]


def test_a_redirect_may_be_written_carelessly(net, reader):
    net.pages.update({"acme.example/": to("/über uns"), "acme.example/%C3%BCber%20uns": reply("hello")})
    assert reader.get(HOME).text == "hello"


@pytest.mark.parametrize("url", ["", "acme", "acme.example", "http://", "http:///x", "http://[", "http://[::1]/", "http://acme..example/", "http://acme.example:99999/", "http://acme.example:x/",
                                 "http://exa mple.example/", "http://acme.example\r\nX: y/", "http://" + "a" * 64 + ".example/", "http://localhost/", "//acme.example/", None, 5, b"http://acme.example/"])
def test_never_raises_whatever_it_is_given(net, reader, url):
    assert reader.get(url).reason == "not a public address"
    assert not net.looked_up


# robots.txt and good manners.

def test_asks_robots_first_and_once_for_each_host(net, reader):
    net.pages.update({"acme.example/": reply("a"), "acme.example/team": reply("b"), "www.acme.example/": reply("c")})
    for url in (HOME, HOME + "team", HOME, "http://www.acme.example/"):
        assert reader.get(url).text
    assert net.asked == ["acme.example/robots.txt", "acme.example/", "acme.example/team", "acme.example/", "www.acme.example/robots.txt", "www.acme.example/"]


def test_all_readers_of_a_process_share_what_the_sites_said():
    assert Reader()._sites is Reader()._sites


def test_a_company_keeps_us_away_with_two_lines(net, reader):
    net.pages.update({"acme.example/robots.txt": reply("User-agent: whorunsit\nDisallow: /\n"), "acme.example/": reply("hello")})
    page = reader.get(HOME)
    assert (page.reason, page.text, page.status) == ("robots", "", 0)
    assert "robots.txt" in page.note
    assert not pages_asked(net)


def test_the_host_a_redirect_leads_to_is_asked_as_well(net, reader):
    net.pages.update({"acme.example/": to("http://globex.example/x"), "globex.example/robots.txt": reply("User-agent: *\nDisallow: /x"), "globex.example/x": reply("hello")})
    assert reader.get(HOME) == Page("http://globex.example/x", 0, "", "robots", reader.get("http://globex.example/x").note)
    assert pages_asked(net) == ["acme.example/"]


@pytest.mark.parametrize("status, reason", [(400, ""), (401, ""), (403, ""), (404, ""), (410, ""), (204, ""), (429, "robots"), (500, "robots"), (503, "robots")])
def test_a_robots_file_that_is_not_there_allows_and_a_broken_one_means_not_now(net, reader, status, reason):
    net.pages.update({"acme.example/robots.txt": reply("User-agent: *\nDisallow: /", status), "acme.example/": reply("hello")})
    assert reader.get(HOME).reason == reason
    assert reader.get(HOME).reason == reason
    assert net.asked.count("acme.example/robots.txt") == 1


def test_a_broken_robots_file_is_asked_again_after_a_while(net, reader, monkeypatch):
    net.pages.update({"acme.example/robots.txt": reply("", 503), "acme.example/": reply("hello")})
    assert reader.get(HOME).reason == "robots"
    monkeypatch.setattr(web, "NOT_NOW_SECONDS", 0.0)
    net.pages["globex.example/robots.txt"] = reply("", 503)
    assert reader.get("http://globex.example/").reason == "robots"
    net.pages.update({"globex.example/robots.txt": reply("", 404), "globex.example/": reply("hello")})
    assert reader.get("http://globex.example/").text == "hello"


def test_a_robots_file_may_have_moved(net, reader):
    net.pages.update({"acme.example/robots.txt": to("http://www.acme.example/robots.txt"), "www.acme.example/robots.txt": reply("User-agent: *\nDisallow: /team"), "acme.example/": reply("hello")})
    assert reader.get(HOME + "team").reason == "robots"
    assert reader.get(HOME).text == "hello"


def test_a_robots_file_that_goes_round_in_circles_is_none(net, reader):
    net.pages.update({"acme.example/robots.txt": to("/robots.txt"), "acme.example/": reply("hello")})
    assert reader.get(HOME).text == "hello"
    assert len(net.asked) == 7


def test_the_rules_are_applied_to_the_whole_path(net, reader):
    net.pages.update({"acme.example/robots.txt": reply("\ufeffUser-agent: *\nDisallow: /*?wer=\nDisallow: /über"), "acme.example/team": reply("hello")})
    assert reader.get(HOME + "team").text == "hello"
    assert reader.get(HOME + "team?wer=chefin").reason == "robots"
    assert reader.get(HOME + "über-uns").reason == "robots"


def test_a_site_that_says_we_ask_too_often_is_left_alone(net, reader):
    net.pages.update({"acme.example/": reply("slow down", 429), "acme.example/team": reply("hello")})
    assert [reader.get(url).reason for url in (HOME, HOME + "team", HOME)] == ["refused"] * 3
    assert net.asked == ["acme.example/robots.txt", "acme.example/"]


def test_waits_between_two_requests_to_one_host_but_not_between_hosts(net):
    reader = Reader(_internet=net)
    net.pages.update({"acme.example/": reply("a"), "globex.example/": reply("b")})
    everybody = [threading.Thread(target=reader.get, args=(url,)) for url in (HOME, HOME, HOME + "x", "http://globex.example/")]
    for one in everybody:
        one.start()
    for one in everybody:
        one.join()
    acme = sorted(when for when, what in zip(net.times, net.asked) if what.startswith("acme"))
    assert len(acme) == 4 and min(b - a for a, b in pairwise(acme)) > 0.3
    assert max(when for when, what in zip(net.times, net.asked) if what.startswith("globex")) < acme[-1]
    assert web.PAUSE == 0.5


def test_waits_longer_when_robots_asks_for_it(net, reader):
    net.pages.update({"acme.example/robots.txt": reply("User-agent: *\nCrawl-delay: 0.7"), "acme.example/": reply("a")})
    for _ in range(3):
        assert reader.get(HOME).text == "a"
    assert min(b - a for a, b in pairwise(net.times)) > 0.4


def test_reads_three_pages_where_robots_wants_a_very_long_wait(net, reader, monkeypatch):
    assert web.LONGEST_PAUSE == 5
    monkeypatch.setattr(web, "LONGEST_PAUSE", 0.1)
    net.pages.update({"acme.example/robots.txt": reply("User-agent: *\nCrawl-delay: 30"), "acme.example/": reply("a")})
    pages = [reader.get(HOME) for _ in range(5)]
    assert [page.reason for page in pages] == ["", "", "", "robots", "robots"]
    assert "30 seconds" in pages[-1].note
    assert len(pages_asked(net)) == 3


# Only public websites.

def test_a_reader_without_our_small_internet_refuses_this_computer(net, monkeypatch):
    dialled = []
    monkeypatch.setattr(socket, "create_connection", lambda *to_whom: dialled.append(to_whom))
    for host in (f"127.0.0.1:{net.server_address[1]}", "127.0.0.1", "0.0.0.0", "10.0.0.1", "169.254.169.254", "localhost", "[::1]"):
        assert Reader().get(f"http://{host}/").reason == "not a public address"
    assert not dialled and not net.asked


def test_no_variable_and_no_option_opens_that_door():
    source = pathlib.Path(web.__file__).read_text(encoding="utf-8")
    assert not [word for word in ("environ", "getenv", "argv") if word in source]
    assert source.count("_internet:") == 1      # the one switch, and it is an argument that starts with an underscore


@pytest.mark.parametrize("address, public", [
    ("8.8.8.8", True), ("2606:4700:4700::1111", True), ("64:ff9b::808:808", True), ("::ffff:8.8.8.8", True),
    ("127.0.0.1", False), ("10.1.2.3", False), ("172.16.0.1", False), ("192.168.1.1", False), ("169.254.169.254", False), ("100.64.0.1", False), ("0.0.0.0", False),
    ("224.0.0.1", False), ("255.255.255.255", False), ("192.0.2.1", False), ("198.18.0.1", False),
    ("::1", False), ("::", False), ("fe80::1%eth0", False), ("fc00::1", False), ("fec0::1", False), ("ff02::1", False), ("2001:db8::1", False),
    # An address of the older kind inside one of the newer kind.
    ("::ffff:127.0.0.1", False), ("::127.0.0.1", False), ("64:ff9b::7f00:1", False), ("64:ff9b:1::a00:1", False), ("2002:7f00:1::1", False), ("2001:0:7f00:1::1", False),
])
def test_knows_a_public_address(address, public):
    assert web._is_public(address) is public


def test_one_private_address_among_public_ones_is_enough_to_refuse(net, reader):
    net.names["acme.example"] = ["8.8.8.8", "10.0.0.1"]
    page = reader.get(HOME)
    assert (page.reason, net.dialled) == ("not a public address", [])
    assert "10.0.0.1" in page.note


def test_a_name_that_changes_its_mind_gains_nothing(net, reader):
    answers = iter([["8.8.8.8"], ["1.1.1.1"], ["127.0.0.1"]])
    net.names["acme.example"] = lambda: next(answers)
    net.pages["acme.example/"] = to("/again")
    assert reader.get(HOME) == Page("http://acme.example/again", 0, "", "not a public address", "acme.example leads to 127.0.0.1")
    assert net.dialled == ["8.8.8.8 80", "1.1.1.1 80"]       # one look for each request, and what was checked is what was dialled
    assert net.asked == ["acme.example/robots.txt", "acme.example/"]


@pytest.mark.parametrize("target, reason", [
    ("http://127.0.0.1/admin", "not a public address"),
    ("http://inside.example/", "not a public address"),
    ("file:///etc/passwd", "not a public address"),
    ("ftp://globex.example/", "not a public address"),
    ("javascript:alert(1)", "not a public address"),
    ("data:text/html,hello", "not a public address"),
    ("http://globex.example:8080/", "not a public address"),
    ("https://globex.example:80/", "not a public address"),
    ("https://www.linkedin.com/company/acme", "closed source"),
    ("//LinkedIn.com./in/ann-lee", "closed source"),
    ("https://acme.example/login?next=/team", "refused"),
    ("https://login.globex.example/", "refused"),
])
def test_a_redirect_opens_no_other_door(net, reader, target, reason):
    net.names.update({"127.0.0.1": ["127.0.0.1"], "inside.example": ["192.168.0.7"]})
    net.pages["acme.example/"] = to(target)
    page = reader.get(HOME)
    assert (page.reason, page.text) == (reason, "")
    assert page.url.split(":")[0] == (target.split(":")[0] if ":" in target else "http")     # the address where it stopped
    assert net.asked == ["acme.example/robots.txt", "acme.example/"]


def test_an_endless_redirect_ends(net, reader):
    net.pages["acme.example/"] = to("/")
    page = reader.get(HOME)
    assert page.reason == "not a page"
    assert len(pages_asked(net)) == 6           # the page and five redirects


@pytest.mark.parametrize("host", ["linkedin.com", "www.linkedin.com", "de.linkedin.com", "LINKEDIN.COM", "linkedin.com.", "linkedin。com", "ｌｉｎｋｅｄｉｎ.com", "\U0001d40binkedin.com",
                                  "lnkd.in", "www.facebook.com", "instagram.com", "x.com", "mobile.twitter.com", "www.xing.com"])
def test_closed_sources_are_not_even_looked_up(net, reader, host):
    assert reader.get(f"https://{host}/in/ann-lee").reason == "closed source"
    assert not net.looked_up


@pytest.mark.parametrize("host", ["notlinkedin.com", "linkedin.com.acme.example", "acme-x.com", "linkedin.example"])
def test_a_name_that_only_looks_like_one_is_open(net, reader, host):
    net.pages[f"{host}/"] = reply("hello")
    assert reader.get(f"http://{host}/").text == "hello"


@pytest.mark.parametrize("path, open_to_us", [("/login", False), ("/en/sign-in/", False), ("/users/sign_in?x=1", False), ("/wp-login.php", False), ("/Login.aspx", False),
                                              ("/blogging", True), ("/plugin", True), ("/login-systems-inc", True), ("/news?from=/login", True)])
def test_pages_to_sign_in_are_not_read(net, reader, path, open_to_us):
    net.pages["acme.example" + path] = reply("hello")
    assert reader.get("http://acme.example" + path).reason == ("" if open_to_us else "refused")


# Names and connections.

def test_a_name_nobody_has(net, reader):
    net.names["acme.example"] = socket.gaierror(socket.EAI_NONAME, "Name or service not known")
    assert reader.get(HOME).reason == "no such site"


def test_a_name_service_that_is_away_is_something_else(net, reader):
    net.names["acme.example"] = socket.gaierror(socket.EAI_AGAIN, "Temporary failure in name resolution")
    assert reader.get(HOME).reason == "cannot connect"


def test_a_name_without_an_address(net, reader):
    net.names["acme.example"] = []
    assert reader.get(HOME).reason == "no such site"


def test_a_name_service_that_does_not_answer(net, reader, monkeypatch):
    monkeypatch.setattr(web, "CONNECTION_SECONDS", 0.3)
    net.names["acme.example"] = lambda: time.sleep(20) or ["8.8.8.8"]
    began = time.monotonic()
    assert reader.get(HOME) == Page(HOME, 0, "", "cannot connect", "nobody answers there")
    assert time.monotonic() - began < 5


def test_tries_the_next_address_when_one_does_not_answer(net, reader, monkeypatch):
    net.names["acme.example"] = ["2606:4700:4700::1111", "1.1.1.1", "8.8.8.8"]
    net.pages["acme.example/"] = reply("hello")
    dial = net.dial

    def only_one_works(address, port, seconds):
        sock = dial(address, port, seconds)
        if address == "8.8.8.8":
            return sock
        sock.close()
        raise OSError(113, "No route to host")

    monkeypatch.setattr(net, "dial", only_one_works)
    assert reader.get(HOME).text == "hello"
    assert net.dialled == ["1.1.1.1 80", "8.8.8.8 80"] * 2       # the older kind first: not every network knows the newer one


def test_nobody_answers_there(net, reader, monkeypatch):
    def refused(address, port, seconds):
        raise ConnectionRefusedError(111, "Connection refused")

    monkeypatch.setattr(net, "dial", refused)
    assert reader.get(HOME) == Page(HOME, 0, "", "cannot connect", "Connection refused")


# What comes back.

@pytest.mark.parametrize("status, reason", [(404, "not found"), (410, "not found"), (400, "refused"), (401, "refused"), (403, "refused"), (429, "refused"), (451, "refused"), (202, "refused"),
                                            (500, "cannot connect"), (503, "cannot connect"), (204, "not a page"), (304, "not a page"), (302, "not a page")])
def test_every_answer_has_its_reason(net, reader, status, reason):
    net.pages["acme.example/"] = reply("some words", status) if status not in (204, 304) else reply("", status, Content_Length=None)
    page = reader.get(HOME)
    assert (page.status, page.reason, page.text) == (status, reason, "")


@pytest.mark.parametrize("answer", [
    reply(b"%PDF-1.7 ...", Content_Type="application/pdf"),
    reply(b"\x89PNG\r\n\x1a\n", Content_Type="image/png"),
    reply("<svg/>", Content_Type="image/svg+xml"),
    reply(b"PK\x03\x04", Content_Type="application/octet-stream"),
    reply(b"%PDF-1.7 one that says it is a page"),
    reply(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR one more"),
    reply(b"GIF89a\0\0", Content_Type=None),
    reply(""),
    reply(" \r\n\t "),
])
def test_what_is_not_a_page(net, reader, answer):
    net.pages["acme.example/"] = answer
    page = reader.get(HOME)
    assert (page.reason, page.text, page.status) == ("not a page", "", 200)


def test_a_pdf_is_not_even_fetched(net, reader):
    sent = []

    def big_file(sock):
        sock.sendall(reply(Content_Type="application/pdf", Content_Length=50_000_000))
        for _ in range(50):
            sock.sendall(bytes(1_000_000))
            sent.append(1)

    net.pages["acme.example/"] = big_file
    assert reader.get(HOME).reason == "not a page"
    time.sleep(0.1)
    assert len(sent) < 40


@pytest.mark.parametrize("kind", ["text/html", "TEXT/HTML ; charset=utf-8", "application/xhtml+xml", "text/plain", "application/xml", "text/xml; charset=utf-8", "application/json", "text/html,text/html", "", None])
def test_what_is_a_page(net, reader, kind):
    net.pages["acme.example/"] = reply("Dana Cole", Content_Type=kind)
    assert reader.get(HOME).text == "Dana Cole"


BOTH = "<p>Zoë Müller’s team</p>"


@pytest.mark.parametrize("answer, text", [
    (reply(BOTH.encode()), BOTH),
    (reply(BOTH.encode("cp1252"), Content_Type="text/html; charset=windows-1252"), BOTH),
    # Browsers read "iso-8859-1" as windows-1252, or the apostrophe would be lost.
    (reply(BOTH.encode("cp1252"), Content_Type='text/html; charset="ISO-8859-1"'), BOTH),
    (reply(b"<meta charset=latin1>" + BOTH.encode("cp1252"), Content_Type="text/html"), "<meta charset=latin1>" + BOTH),
    (reply(b'<META http-equiv=x content="text/html; charset=windows-1251">\xc0\xed\xed\xe0', Content_Type="text/html"), '<META http-equiv=x content="text/html; charset=windows-1251">Анна'),
    (reply(b"<?xml version='1.0' encoding='iso-8859-2'?>\xb3", Content_Type="text/html"), "<?xml version='1.0' encoding='iso-8859-2'?>ł"),
    (reply("<meta charset=shift_jis>代表".encode("cp932"), Content_Type="text/html"), "<meta charset=shift_jis>代表"),
    (reply("代表".encode("euc-kr"), Content_Type="text/html; charset=ks_c_5601-1987"), "代表"),
    # The header goes before the page's own word, and a mark at the very beginning before both.
    (reply("<meta charset=latin1>ü".encode()), "<meta charset=latin1>ü"),
    (reply(b"\xef\xbb\xbf" + "ü".encode(), Content_Type="text/html; charset=latin1"), "ü"),
    (reply("﻿ü".encode("utf-16-le"), Content_Type="text/html"), "ü"),
    # Nobody says anything: UTF-8, and if it is not that, what old Western pages are written in.
    (reply(BOTH.encode(), Content_Type="text/html"), BOTH),
    (reply(BOTH.encode("cp1252"), Content_Type="text/html"), BOTH),
    # Names of letters we do not know, or that are none.
    (reply("ü".encode(), Content_Type="text/html; charset=klingon"), "ü"),
    (reply("ü".encode(), Content_Type="text/html; charset=" + "x" * 5000), "ü"),
    (reply("ü".encode(), Content_Type="text/html; charset=punycode"), "ü"),
    (reply("ü+AGEAYg-".encode(), Content_Type="text/html; charset=utf-7"), "ü+AGEAYg-"),
    (reply("ü\\x41".encode(), Content_Type="text/html; charset=unicode_escape"), "ü\\x41"),
    (reply("ü".encode(), Content_Type="text/html; charset=zlib"), "ü"),
    (reply("<meta charset=utf-16>ü".encode(), Content_Type="text/html"), "<meta charset=utf-16>ü"),
    (reply(b"a\xffb"), "a�b"),
])
def test_reads_the_letters_right(net, reader, answer, text):
    net.pages["acme.example/"] = answer
    assert reader.get(HOME).text == text


# Size.

def packed(body, wbits):
    packer = zlib.compressobj(9, zlib.DEFLATED, wbits)
    return packer.compress(body) + packer.flush()


@pytest.mark.parametrize("answer", [
    reply(gzip.compress(b"Ann Lee"), Content_Encoding="gzip"),
    reply(gzip.compress(b"Ann ") + gzip.compress(b"Lee"), Content_Encoding="x-gzip"),
    reply(packed(b"Ann Lee", 15), Content_Encoding="deflate"),
    reply(packed(b"Ann Lee", -15), Content_Encoding="Deflate"),
    reply("Ann Lee", Content_Encoding="gzip"),          # it only says so
    reply("Ann Lee", Content_Encoding="utf-8"),         # some write this
    reply("7\r\nAnn Lee\r\n0\r\n\r\n", Transfer_Encoding="chunked", Content_Length=None),
    reply("Ann Lee", Content_Length=None),
])
def test_unpacks_a_page(net, reader, answer):
    net.pages["acme.example/"] = answer
    assert reader.get(HOME).text == "Ann Lee"
    assert net.headers[-1]["Accept-Encoding"] == "gzip, deflate"


@pytest.mark.parametrize("path", ["", "robots.txt"])
def test_a_wrapping_we_did_not_ask_for(net, reader, path):
    net.pages.update({"acme.example/": reply("hello"), "acme.example/" + path: reply(b"\x0b\x02\x80", Content_Encoding="br")})
    assert reader.get(HOME) == Page(HOME, 0 if path else 200, "", "cannot connect", "its answer comes packed in a way we did not ask for (br)")


@pytest.mark.parametrize("name, body", [
    ("gzip", gzip.compress(bytes(20_000_000)) * 100),               # two gigabytes in a hundred parts
    ("gzip", gzip.compress(bytes(200_000_000))),
    ("deflate", packed(bytes(200_000_000), 15)),
], ids=["many parts", "one part", "deflate"])
def test_a_small_body_that_unpacks_to_gigabytes(net, reader, name, body):
    assert len(body) < 2_500_000
    net.pages["acme.example/"] = reply(body, Content_Encoding=name)
    tracemalloc.start()
    page = reader.get(HOME)
    most = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert (page.reason, page.text) == ("too big", "")
    assert most < 25_000_000


def test_a_body_of_a_hundred_thousand_empty_parts(net, reader):
    net.pages["acme.example/"] = reply(gzip.compress(b"") * 100_000, Content_Encoding="gzip")
    began = time.monotonic()
    assert reader.get(HOME).reason == "not a page"
    assert time.monotonic() - began < 60


@pytest.mark.parametrize("length, chunked", [(50_000_000, False), (None, False), (None, True)])
def test_a_page_of_fifty_megabytes(net, reader, length, chunked):
    sent = []

    def send(sock):
        sock.sendall(reply(Content_Length=length, Transfer_Encoding="chunked" if chunked else None))
        for _ in range(500):
            sock.sendall(b"186a0\r\n" + b"x" * 100_000 + b"\r\n" if chunked else b"x" * 100_000)
            sent.append(1)

    net.pages["acme.example/"] = send
    page = reader.get(HOME)
    assert (page.reason, page.text) == ("too big", "")
    time.sleep(0.1)
    assert len(sent) < 400                      # what fits into the pipes, and not fifty megabytes


def test_exactly_three_megabytes_are_fine(net, reader):
    net.pages["acme.example/"] = reply("x" * 3_000_000)
    assert len(reader.get(HOME).text) == 3_000_000
    net.pages["acme.example/"] = reply("x" * 3_000_001)
    assert reader.get(HOME).reason == "too big"


def test_a_robots_file_of_a_hundred_megabytes(net, reader):
    sent = []

    def send(sock):
        sock.sendall(reply("User-agent: *\nDisallow: /team\n", Content_Length=100_000_000))
        for _ in range(1000):
            sock.sendall(b"# nothing to see here, but a lot of it\n" * 2500)
            sent.append(1)

    net.pages.update({"acme.example/robots.txt": send, "acme.example/": reply("hello")})
    assert reader.get(HOME + "team").reason == "robots"
    assert reader.get(HOME).text == "hello"
    assert len(sent) < 500


def test_half_a_line_at_the_end_of_a_cut_robots_file_is_no_rule(net, reader, monkeypatch):
    monkeypatch.setattr(web, "ROBOTS_BYTES", 48)             # cuts "/team-of-1999" down to "/team"
    net.pages.update({"acme.example/robots.txt": reply("User-agent: *\nDisallow: /private\nDisallow: /team-of-1999\n"), "acme.example/team": reply("hello")})
    assert reader.get(HOME + "team").text == "hello"
    assert reader.get(HOME + "private").reason == "robots"


# Time.

def silent(sock):
    time.sleep(20)


@pytest.mark.parametrize("answer", [
    slowly(reply("x" * 1000)),                                              # everything byte by byte, the first line as well
    slowly(b"HTTP/1.1 200 OK\r\nX: " + b"x" * 1000),                        # a header without an end
    slowly(reply("3e8\r\n" + "x" * 1000, Transfer_Encoding="chunked", Content_Length=None)),
    silent,
])
def test_a_server_that_takes_its_time(net, reader, monkeypatch, answer):
    monkeypatch.setattr(web, "PAGE_SECONDS", 0.8)
    net.pages["acme.example/"] = answer
    began = time.monotonic()
    page = reader.get(HOME)
    assert (page.reason, page.text) == ("too slow", "")
    assert 0.7 < time.monotonic() - began < 5


def test_a_robots_file_that_takes_its_time(net, reader, monkeypatch):
    monkeypatch.setattr(web, "PAGE_SECONDS", 0.5)
    net.pages["acme.example/robots.txt"] = slowly(reply("User-agent: *\n" * 100))
    began = time.monotonic()
    assert reader.get(HOME).reason == "too slow"
    assert time.monotonic() - began < 5
    assert not pages_asked(net)


def test_a_silence_ends_before_the_time_of_the_page(net, reader, monkeypatch):
    monkeypatch.setattr(web, "CONNECTION_SECONDS", 0.4)
    net.pages["acme.example/"] = silent
    began = time.monotonic()
    assert reader.get(HOME).reason == "too slow"
    assert time.monotonic() - began < 5


def test_the_clock_runs_on_over_redirects(net, reader, monkeypatch):
    monkeypatch.setattr(web, "PAGE_SECONDS", 0.6)

    def late(sock):
        time.sleep(0.25)
        sock.sendall(to("/"))

    net.pages["acme.example/"] = late
    assert reader.get(HOME).reason == "too slow"        # with a new clock for each it would end as "not a page"


def test_a_website_gets_a_minute_for_all_its_pages(net, reader, monkeypatch):
    """Each page kept within its own time, and twelve of them took four and a half minutes."""
    monkeypatch.setattr(web, "SITE_SECONDS", 0.8)
    net.pages.update({"acme.example/": reply("hello"), "acme.example/team": slowly(reply("x" * 1000))})
    began = time.monotonic()
    with web.one_website():
        pages = [reader.get(HOME + name) for name in ("", "team", "about", "contact")]
    assert time.monotonic() - began < 2
    assert [page.reason for page in pages] == ["", "too slow", "too slow", "too slow"] and "0.8 seconds" in pages[-1].note
    assert pages_asked(net) == ["acme.example/", "acme.example/team"]       # after that nobody is asked any more
    assert reader.get(HOME).text == "hello"                                 # and the next website begins anew


def test_waiting_behind_our_own_threads_is_not_the_time_of_the_website(net, monkeypatch):
    """Many rows of a table may stand on one host. Their threads queue up there, and most of them read that the page did not arrive in time."""
    monkeypatch.setattr(web, "PAUSE", 0.05)
    monkeypatch.setattr(web, "PAGE_SECONDS", 0.5)
    monkeypatch.setattr(web, "SITE_SECONDS", 0.5)
    reader, found = Reader(_internet=net), []
    net.pages.update({f"acme.example/{n}": reply("hello") for n in range(30)})

    def one(n):
        with web.one_website():
            found.append(reader.get(f"{HOME}{n}").reason)
    everybody = [threading.Thread(target=one, args=(n,)) for n in range(30)]
    for thread in everybody:
        thread.start()
    for thread in everybody:
        thread.join()
    assert found == [""] * 30 and max(net.times) - min(net.times) > 1.4


def test_waits_as_well_when_a_website_leads_on_to_its_www(net):
    net.pages.update({"acme.example/": to("http://www.acme.example/"), "www.acme.example/": reply("hello")})
    assert Reader(_internet=net).get(HOME).text == "hello"
    assert len(net.times) == 4 and min(b - a for a, b in pairwise(net.times)) > 0.3


def test_the_limits_are_the_ones_we_promise():
    assert (web.CONNECTION_SECONDS, web.PAGE_SECONDS, web.SITE_SECONDS, web.PAGE_BYTES, web.REDIRECTS) == (12, 25, 60, 3_000_000, 5)


# Answers that are broken.

@pytest.mark.parametrize("answer", [
    reply("5\r\nAnn L\r\n", Transfer_Encoding="chunked", Content_Length=None),              # ends before its last piece
    reply("ff\r\nAnn Lee", Transfer_Encoding="chunked", Content_Length=None),               # ends inside a piece
    reply("-5\r\nAnn Lee\r\n0\r\n\r\n", Transfer_Encoding="chunked", Content_Length=None),
    reply("what?\r\nAnn Lee", Transfer_Encoding="chunked", Content_Length=None),
    reply("Ann Lee", Content_Length=500),
    reply(gzip.compress(b"Ann Lee" * 100)[:-12], Content_Encoding="gzip"),
    reply(packed(b"Ann Lee" * 100, 15)[:-6], Content_Encoding="deflate"),
    reply(gzip.compress(b"Ann Lee")[:10] + b"\xff" * 20, Content_Encoding="gzip"),
    b"",
    b"hello, I am no web server\r\n",
    b"HTTP/1.1 abc\r\n\r\n",
    b"HTTP/1.1 200 OK\r\n" + b"X: y\r\n" * 5000 + b"\r\nAnn Lee",
    b"HTTP/1.1 200 OK\r\nX: " + b"y" * 100_000 + b"\r\n\r\nAnn Lee",
])
def test_an_answer_that_breaks_off_or_makes_no_sense(net, reader, answer):
    net.pages["acme.example/"] = answer
    page = reader.get(HOME)
    assert (page.reason, page.text) == ("cannot connect", "")
    assert page.note


def test_a_piece_of_less_than_nothing_does_not_fill_the_memory(net, reader):
    def send(sock):
        sock.sendall(reply("-1\r\n", Transfer_Encoding="chunked", Content_Length=None))
        while True:
            sock.sendall(bytes(1_000_000))

    net.pages["acme.example/"] = send
    tracemalloc.start()
    page = reader.get(HOME)
    most = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert page.reason in ("too big", "cannot connect") and most < 25_000_000


def test_a_mistake_of_our_own_is_no_crash_either(net, reader, monkeypatch):
    monkeypatch.setattr(web, "_text", lambda *_: 1 / 0)
    net.pages["acme.example/"] = reply("hello")
    assert reader.get(HOME) == Page(HOME, 200, "", "cannot connect", "ZeroDivisionError")


def test_every_reason_is_explained():
    assert set(web.REASONS) == {"robots", "not found", "refused", "too slow", "too big", "not a page", "no such site", "not a public address", "closed source", "cannot connect"}


# Certificates.

@pytest.fixture(scope="session")
def authority(tmp_path_factory):
    """An authority of our own and the certificates it gave out: name -> (certificate, key)."""
    if not shutil.which("openssl"):
        pytest.skip("this test makes its certificates with the openssl command")
    home = tmp_path_factory.mktemp("certificates")

    def openssl(*words):
        subprocess.run(["openssl", *words], cwd=home, check=True, capture_output=True)

    (home / "index.txt").touch()
    (home / "ca.cnf").write_text(
        "[req]\ndistinguished_name=dn\n[dn]\n[ca]\ndefault_ca=it\n[it]\ndatabase=index.txt\nnew_certs_dir=.\nrand_serial=yes\ndefault_md=sha256\npolicy=any\nunique_subject=no\ncopy_extensions=copy\n"
        "x509_extensions=leaf\n[any]\ncommonName=supplied\n[leaf]\nbasicConstraints=CA:FALSE\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n"
        "[root]\nbasicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\n", encoding="utf-8")
    openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "ca.key", "-out", "ca.pem", "-days", "2", "-subj", "/CN=Test authority", "-config", "ca.cnf", "-extensions", "root")
    for name, host, dates in (("good", "acme.example", ["-days", "2"]), ("expired", "acme.example", ["-startdate", "20240101000000Z", "-enddate", "20240201000000Z"]), ("other", "globex.example", ["-days", "2"])):
        openssl("req", "-newkey", "rsa:2048", "-nodes", "-keyout", f"{name}.key", "-out", f"{name}.csr", "-subj", f"/CN={host}", "-config", "ca.cnf", "-addext", f"subjectAltName=DNS:{host}")
        openssl("ca", "-batch", "-config", "ca.cnf", "-cert", "ca.pem", "-keyfile", "ca.key", "-in", f"{name}.csr", "-out", f"{name}.pem", "-notext", *dates)
    openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "alone.key", "-out", "alone.pem", "-days", "2", "-subj", "/CN=acme.example", "-config", "ca.cnf", "-addext", "subjectAltName=DNS:acme.example")
    return home


@pytest.mark.parametrize("which, reason", [("good", ""), ("expired", "cannot connect"), ("other", "cannot connect"), ("alone", "cannot connect")])
def test_a_certificate_must_be_valid(authority, quick, monkeypatch, which, reason):
    monkeypatch.setenv("SSL_CERT_FILE", str(authority / "ca.pem"))
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(authority / f"{which}.pem", authority / f"{which}.key")
    net = Internet(server)
    net.pages["acme.example/"] = reply("hello")
    page = Reader(_internet=net).get("https://acme.example/")
    net.shutdown()
    net.server_close()
    assert (page.reason, page.text) == (reason, "" if reason else "hello")
    assert net.dialled[0] == "8.8.8.8 443"
    assert bool(net.asked) is not bool(reason)      # a site without a valid certificate never learns what we wanted
    assert "certificate" in page.note or not reason


def test_says_which_protocol_it_speaks(authority, quick, monkeypatch):
    """As every browser and Python's own library do. Some doors stay shut for whoever leaves it out."""
    monkeypatch.setenv("SSL_CERT_FILE", str(authority / "ca.pem"))
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(authority / "good.pem", authority / "good.key")
    server.set_alpn_protocols(["h2", "http/1.1"])
    internet = Internet(server)
    internet.pages["acme.example/"] = reply("<p>Hello</p>")
    assert Reader(_internet=internet).get("https://acme.example/").text == "<p>Hello</p>"
    assert internet.spoken and set(internet.spoken) == {"http/1.1"}
    internet.shutdown()
    internet.server_close()


def test_a_server_that_speaks_no_tls(net, reader, monkeypatch):
    def greeting(address, port, seconds):
        ours, theirs = socket.socketpair()
        with theirs:
            theirs.sendall(b"220 mail server ready\r\n")
        return ours

    monkeypatch.setattr(net, "dial", greeting)
    assert reader.get("https://acme.example/").reason == "cannot connect"


@pytest.fixture
def no_certificates(monkeypatch, tmp_path):
    """Python from python.org on a Mac, before anybody has installed certificates."""
    monkeypatch.setenv("SSL_CERT_FILE", str(tmp_path / "missing.pem"))
    monkeypatch.setenv("SSL_CERT_DIR", str(tmp_path))
    monkeypatch.setattr(web, "CERTIFICATES", (str(tmp_path / "also-missing.pem"),))


def test_without_any_certificates_it_says_what_to_do(net, quick, no_certificates):
    page = Reader(_internet=net).get("https://acme.example/")
    assert (page.reason, net.dialled) == ("cannot connect", [])
    assert "Install Certificates.command" in page.note


def test_the_list_of_the_system_is_good_enough(authority, quick, monkeypatch, no_certificates):
    monkeypatch.setattr(web, "CERTIFICATES", ("/no/such/file.pem", str(authority / "ca.pem")))
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(authority / "good.pem", authority / "good.key")
    net = Internet(server)
    net.pages["acme.example/"] = reply("hello")
    assert Reader(_internet=net).get("https://acme.example/").text == "hello"
    net.shutdown()
    net.server_close()
