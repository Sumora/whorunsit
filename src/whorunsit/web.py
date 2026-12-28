"""The polite reader: one public web page at a time, and an honest reason when there is none.

    page = Reader().get("https://acme.com/team")
    print(page.text or page.reason)

Polite: it says who it is, asks robots.txt first and takes no for an answer, leaves a pause between two requests to
one host, and opens neither LinkedIn nor pages to sign in. It keeps no cookies and runs no scripts.

Careful: it opens public websites only. Every address behind a name is checked, the connection goes to the very
address that was checked, and a redirect is treated like a new address. Size and time have limits: no page takes longer
than PAGE_SECONDS, and all pages of one website together (`one_website`) no longer than SITE_SECONDS.

What a page says is none of its business. Whatever has a `get(url)` that gives a `Page` can take its place.
"""
from __future__ import annotations

import codecs
import gzip
import io
import ipaddress
import math
import os
import re
import socket
import ssl
import threading
import time
import unicodedata
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.client import HTTPException, HTTPResponse, IncompleteRead
from typing import Any, NamedTuple
from urllib.parse import quote, urljoin, urlsplit

from .robots import Rules

USER_AGENT = "Mozilla/5.0 (compatible; whorunsit/0.1; +https://pypi.org/project/whorunsit/)"
ROBOT = "whorunsit"               # the name we listen to in a robots.txt

PAUSE = 0.5                         # seconds between two requests to one website, at least
LONGEST_PAUSE = 5.0                 # a robots.txt may ask for a longer one ("Crawl-delay"); up to this we wait
PAGES_OF_A_SLOW_SITE = 3            # where it asks for still more, we read so many pages and leave
ROBOTS_SECONDS = 24 * 3600.0        # a robots.txt is asked for once; only a program that runs for days asks again
NOT_NOW_SECONDS = 600.0             # a site that cannot answer, or says we ask too often, is left alone for so long
CONNECTION_SECONDS = 12.0           # until a connection stands, and the longest silence after that
PAGE_SECONDS = 25.0                 # one page in all: robots.txt, pauses, redirects, the last byte
SITE_SECONDS = 60.0                 # one website in all; then what was read has to do
PAGE_BYTES = 3_000_000              # after unpacking
ROBOTS_BYTES = 500_000              # what stands further down in a robots.txt is not read
REDIRECTS = 5
HOSTS_KEPT = 10_000

#: Why there is no page.
REASONS = {
    "robots": "the site's robots.txt asks programs like this one to stay away",
    "not found": "there is no such page",
    "refused": "the site does not let us in, or it is a page to sign in",
    "too slow": "the page did not arrive in time",
    "too big": "the page is bigger than what we read",
    "not a page": "a PDF, a picture, nothing at all, or redirects without an end",
    "no such site": "nobody has this name",
    "not a public address": "this is not the address of a public website",
    "closed source": "LinkedIn and the like are not read, whichever link leads there",
    "cannot connect": "no connection, no valid certificate, or an answer that broke off",
}
#: Networks that show people to members only and forbid programs to read them. With everything under these names.
CLOSED = ("linkedin.com", "lnkd.in", "facebook.com", "fb.com", "instagram.com", "threads.com", "threads.net", "x.com", "twitter.com", "tiktok.com", "xing.com")
#: Where systems keep the certificates they trust, for a Python that does not find them: Mac and Alpine, Red Hat.
CERTIFICATES = ("/etc/ssl/cert.pem", "/etc/pki/tls/certs/ca-bundle.crt")


@dataclass(frozen=True)
class Page:
    """What came back. Either `text` is the page, or `reason` is one of REASONS and `text` is empty."""
    url: str            # where the page stands: after a redirect not the address that was asked for
    status: int = 0     # what the server said (200, 404 ...); 0 when it was not asked or did not answer
    text: str = ""
    reason: str = ""
    note: str = ""      # a few words more about the reason, for a person


class _No(Exception):
    """There is no page. Carries the reason up to `Reader.get`."""

    def __init__(self, reason: str, note: str = "") -> None:
        super().__init__(reason)
        self.reason, self.note = reason, note


@dataclass
class _Site:
    """What this process remembers of one host."""
    rules: Rules = field(default_factory=Rules)
    robots: str = ""                        # the file itself, for the site map it names
    no: tuple[str, str] | None = None       # reason and note, while the site is left alone
    ask_again: float = -math.inf            # when robots.txt is due
    last_request: float = -math.inf
    lock: threading.Lock = field(default_factory=threading.Lock)        # held while somebody asks for robots.txt


_SITES: dict[str, _Site] = {}
_LOCK = threading.Lock()


class _Clock(threading.local):
    """Each thread reads one website at a time."""
    ends = math.inf                         # when the time of this website is over
    last = -math.inf                        # when this thread has last asked anybody for anything
    pages = 0                               # of a slow website, for this one question


_CLOCK = _Clock()


@contextmanager
def one_website() -> Iterator[None]:
    """What this thread reads in here belongs to one website, and all of it together gets SITE_SECONDS."""
    _CLOCK.ends, _CLOCK.pages = time.monotonic() + SITE_SECONDS, 0
    try:
        yield
    finally:
        _CLOCK.ends = math.inf


class Reader:
    """Reads public web pages, see above. Several threads may use one; all readers of a process share their manners."""

    def __init__(self, *, _internet: _Internet | None = None) -> None:
        # `_internet` is for the tests alone: names and addresses of their own. Nothing else can set it.
        self._internet = _internet or _Internet()
        self._sites = _SITES if _internet is None else {}
        self._tls: ssl.SSLContext | None = None

    def get(self, url: str) -> Page:
        """Read one page. Never raises: when there is no page, `reason` says why."""
        at, status, until, english = str(url), 0, min(time.monotonic() + PAGE_SECONDS, _CLOCK.ends), True
        try:
            for step in range(REDIRECTS + 1):
                status, address = 0, _address(at)
                at = address.url
                if address.path == "/robots.txt":
                    return self._robots(address, until)
                until = self._wait_our_turn(address.host, self._may_we(address, until))
                with self._request(address, until, english) as answer:
                    status, onward = answer.status, _onward(answer, at)
                    if status == 404 and step and english and _address(str(url)).path == "/":
                        onward, english = str(url), False       # sent to a page in English that is not there: then in the language of the house
                    if status == 429:
                        site = self._site(address.host)
                        site.no, site.ask_again = ("refused", "the site says that we ask too often"), time.monotonic() + NOT_NOW_SECONDS
                    if not onward:
                        return Page(at, status, _read_page(answer))
                at = onward
            raise _No("not a page", f"it sends us on more than {REDIRECTS} times")
        except Exception as trouble:  # noqa: BLE001  (this is the promise: a reason, never an exception)
            if isinstance(trouble, TimeoutError) and time.monotonic() >= _CLOCK.ends:
                return Page(at, status, "", "too slow", f"a website gets {SITE_SECONDS:g} seconds in all, and they are over")
            return Page(at, status, "", *_why(trouble))

    def _robots(self, address: _Address, until: float) -> Page:
        """The robots.txt we have read anyway: nobody is asked for it twice."""
        site = self._site(address.host)
        with site.lock:
            if time.monotonic() >= site.ask_again:
                self._read_robots(site, address, until)
        return Page(address.url, 200, site.robots) if site.robots else Page(address.url, 404, "", "not found")

    # Manners.

    def _site(self, host: str) -> _Site:
        with _LOCK:
            if len(self._sites) >= HOSTS_KEPT and host not in self._sites:
                del self._sites[next(iter(self._sites))]
            return self._sites.setdefault(host, _Site())

    def _may_we(self, address: _Address, until: float) -> float:
        """Raises when the site does not want us on this page. Gives the end of its time, see `_wait_our_turn`."""
        site = self._site(address.host)
        with site.lock:
            if time.monotonic() >= site.ask_again:
                until = self._read_robots(site, address, until)
        if site.no:
            raise _No(*site.no)
        if not site.rules.allow(address.path):
            raise _No("robots", "its robots.txt asks us not to read this page")
        if site.rules.delay > LONGEST_PAUSE:
            _CLOCK.pages += 1
            if _CLOCK.pages > PAGES_OF_A_SLOW_SITE:
                raise _No("robots", f"its robots.txt wants {site.rules.delay:g} seconds between two pages, so we read {PAGES_OF_A_SLOW_SITE} and no more")
        return until

    def _read_robots(self, site: _Site, address: _Address, until: float) -> float:
        """RFC 9309: no such file (any 4xx) allows everything, a server that cannot answer allows nothing for now."""
        at, text, not_now = f"{address.scheme}://{address.host}/robots.txt", "", False
        for _ in range(REDIRECTS + 1):
            there = _address(at)
            until = self._wait_our_turn(there.host, until)
            with self._request(there, until) as answer:
                at = _onward(answer, at)
                if at and not _address(at).path.partition("?")[0].endswith("/robots.txt"):
                    break                   # to a page: nobody has asked its website yet whether we may, so this counts as "no such file"
                if not at:
                    not_now = answer.status >= 500 or answer.status == 429      # "too many requests" is no invitation either
                    if answer.status == 200:
                        text = _body(answer, ROBOTS_BYTES, cut=True).decode("utf-8-sig", "replace")
                    break
        site.rules, site.robots = Rules(text, ROBOT), text
        site.no = ("robots", "its robots.txt cannot be read at the moment, and without it we do not go on") if not_now else None
        site.ask_again = time.monotonic() + (NOT_NOW_SECONDS if not_now else ROBOTS_SECONDS)
        return until

    def _wait_our_turn(self, host: str, until: float) -> float:
        """Leave a pause since the last request to this website, whichever thread it came from. How long we stood behind other threads of ours is not
        the website's time, so its end moves by that much. Gives the new one."""
        pause, website = max(PAUSE, min(self._site(host).rules.delay, LONGEST_PAUSE)), self._site(registrable(host))
        with _LOCK:
            now = time.monotonic()
            alone, turn = max(now, _CLOCK.last + pause), max(now, website.last_request + pause)
            if alone >= until:
                raise TimeoutError
            website.last_request = _CLOCK.last = turn
        time.sleep(turn - now)
        behind = max(0.0, turn - alone)
        _CLOCK.ends += behind
        return until + behind

    # The wire.

    @contextmanager
    def _request(self, address: _Address, until: float, english: bool = True) -> Iterator[HTTPResponse]:
        """Ask for one address. Gives the answer as soon as its first lines are there; the body is still to be read."""
        try:
            connection = self._connect(address, min(until, time.monotonic() + CONNECTION_SECONDS))
        except TimeoutError:
            if time.monotonic() >= until:
                raise
            raise _No("cannot connect", "nobody answers there") from None
        with connection:
            wire = _Wire(connection, until)
            wire.send(f"GET {address.path} HTTP/1.1\r\nHost: {address.host}\r\nUser-Agent: {USER_AGENT}\r\n"
                      "Accept: text/html,application/xhtml+xml,*/*;q=0.5\r\n" + ("Accept-Language: en,*;q=0.5\r\n" if english else "") +
                      "Accept-Encoding: gzip, deflate\r\nConnection: close\r\n\r\n")
            with HTTPResponse(wire, method="GET") as answer:        # type: ignore[arg-type]  # of a socket it wants only makefile()
                answer.begin()
                yield answer

    def _connect(self, address: _Address, until: float) -> socket.socket:
        """The name is looked up once, every address it has is checked, and we dial one of those we have checked:
        a name that changes its mind in between gains nothing."""
        tls = None
        if address.scheme == "https":
            tls = self._tls = self._tls or _trusted()
        found = self._look_up(address.host, until)
        for one in found:
            if not _is_public(one):
                raise _No("not a public address", f"{address.host} leads to {one}")
        found = sorted(found, key=lambda one: ":" in one)[:4]       # the older kind first: not every network knows the newer one
        for untried in range(len(found), 0, -1):
            try:
                sock = self._internet.dial(found[-untried], 443 if tls else 80, _left(until) / untried)
                break
            except OSError:
                if untried == 1:
                    raise
        if not tls:
            return sock
        try:
            sock.settimeout(_left(until))
            return tls.wrap_socket(sock, server_hostname=address.host)
        except BaseException:
            sock.close()
            raise

    def _look_up(self, host: str, until: float) -> list[str]:
        """The addresses of a name. The system's look-up knows no time limit, so it runs beside us and is left behind
        when it takes too long."""
        said: list[list[str] | Exception] = []

        def ask() -> None:
            try:
                said.append(self._internet.look_up(host))
            except Exception as trouble:  # noqa: BLE001  (raised again below, in the thread that asked)
                said.append(trouble)

        asking = threading.Thread(target=ask, daemon=True)
        asking.start()
        asking.join(_left(until))
        found = said[0] if said else TimeoutError()
        if isinstance(found, Exception):
            raise found
        if not found:
            raise _No("no such site")
        return found


class _Internet:
    """The two calls that leave this computer."""

    def look_up(self, host: str) -> list[str]:
        return [str(found[4][0]) for found in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)]

    def dial(self, address: str, port: int, seconds: float) -> socket.socket:
        return socket.create_connection((address, port), seconds)


class _Wire(io.RawIOBase):
    """A connection that looks at the clock before every read and counts what comes in, so that neither a server that
    sends one byte a second nor one that never stops gets more than its share."""

    def __init__(self, connection: socket.socket, until: float) -> None:
        self._connection, self._until = connection, until
        self._room = PAGE_BYTES + 200_000       # the body and what is around it

    def send(self, text: str) -> None:
        self._connection.settimeout(_left(self._until))
        self._connection.sendall(text.encode("ascii"))

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Any) -> int:
        self._connection.settimeout(_left(self._until))
        got = self._connection.recv_into(buffer)
        self._room -= got
        if self._room < 0:
            raise _No("too big")
        return got

    def makefile(self, mode: str) -> io.BufferedReader:
        return io.BufferedReader(self)


def _left(until: float) -> float:
    left = min(CONNECTION_SECONDS, until - time.monotonic())
    if left <= 0:
        raise TimeoutError
    return left


def _trusted() -> ssl.SSLContext:
    """TLS with the certificates this computer trusts. Python from python.org has none on a Mac until somebody
    installs them; the list of the system does as well."""
    context, folder = ssl.create_default_context(), ssl.get_default_verify_paths().capath
    context.set_alpn_protocols(["http/1.1"])        # as Python's own library says it; some servers let nobody in who does not
    if context.cert_store_stats()["x509_ca"] or folder and any(name.endswith(".0") for name in os.listdir(folder)):
        return context
    for path in CERTIFICATES:
        if os.path.exists(path):
            context.load_verify_locations(path)
            return context
    raise _No("cannot connect", "Python finds no trusted certificates on this computer, so no https page can be checked. On a Mac open the folder "
                                "of your Python in Applications and run \"Install Certificates.command\"; elsewhere install the package ca-certificates.")


# Addresses.

class _Address(NamedTuple):
    """An address we are willing to open, written the way the network wants it."""
    scheme: str
    host: str
    path: str           # with the question mark and what follows

    @property
    def url(self) -> str:
        return f"{self.scheme}://{self.host}{self.path}"


_HOST = re.compile(r"[a-z0-9_-]{1,63}(?:\.[a-z0-9_-]{1,63})+")
_SIGN_IN = re.compile(r"(?i)(?:^(?:login|signin|sso|accounts)\.[^/]+\.[^/]+|/(?:wp-)?(?:log|sign)[-_]?in(?:\.\w+)?)(?:/|$)")
_SAFE = "/%:@!$&'()*+,;=~[]|"


def network_name(host: str) -> str:
    """`München.example.` as the network writes it: small letters, no last dot, other alphabets in their ASCII form."""
    if len(host) > 253:
        return ""
    labels = unicodedata.normalize("NFKC", host).lower().replace("。", ".").rstrip(".").split(".")
    return ".".join(label if label.isascii() else "xn--" + label.encode("punycode").decode("ascii") for label in labels)


#: Nobody can register `co.uk`, so with `acme.co.uk` three words count.
_SHARED = re.compile("ac|com?|edu|gob?|gou?v|gv|id|ltd|me|mil|net?|nom|org?|plc|sch")


def registrable(website: str) -> str:
    """The domain a company has registered: `https://www.acme.co.uk/team` -> `acme.co.uk`."""
    try:
        host = network_name(urlsplit(website if "//" in website else f"//{website}").hostname or "")
    except ValueError:
        return ""
    labels = host.removeprefix("www.").split(".")
    three = len(labels) > 2 and len(labels[-1]) == 2 and _SHARED.fullmatch(labels[-2])
    return ".".join(labels[-3 if three else -2:])


def _address(url: str) -> _Address:
    """The parts of an address. Raises when it is none we open."""
    try:
        parts = urlsplit(url.strip())
        host, port = network_name(parts.hostname or ""), parts.port
    except ValueError:
        raise _No("not a public address") from None
    usual = {"http": 80, "https": 443}.get(parts.scheme)
    if not usual or port not in (None, usual) or not _HOST.fullmatch(host):
        raise _No("not a public address")
    if any(f".{host}".endswith(f".{closed}") for closed in CLOSED):
        raise _No("closed source", f"{host} is not read, whichever link leads there")
    path = quote(parts.path or "/", safe=_SAFE)
    if _SIGN_IN.search(host + path):
        raise _No("refused", "this is a page to sign in")
    return _Address(parts.scheme, host, path + ("?" + quote(parts.query, safe=_SAFE + "?") if parts.query else ""))


def _is_public(text: str) -> bool:
    """Not a machine of the reader's own network, also not one whose address is wrapped in one of the newer kind."""
    address = ipaddress.ip_address(text.partition("%")[0])
    if isinstance(address, ipaddress.IPv6Address):
        wrapped = address.ipv4_mapped or address.sixtofour
        if address in ipaddress.ip_network("64:ff9b::/96"):
            wrapped = ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)
        if wrapped is None:
            return address.is_global and address in ipaddress.ip_network("2000::/3")
        address = wrapped
    return address.is_global and not address.is_multicast


# What comes back.

def _onward(answer: HTTPResponse, at: str) -> str:
    """Where a redirect leads, or nothing."""
    target = (answer.headers.get("Location") or "").strip()
    if answer.status not in (301, 302, 303, 307, 308) or not target:
        return ""
    return urljoin(at, target.encode("latin-1", "replace").decode("utf-8", "replace"))      # the library reads headers as Latin-1


_READABLE = re.compile(r"|text/(?:html|plain|xml|markdown)|application/(?:(?:xhtml|rss|atom|ld)\+)?(?:xml|json)")


def _read_page(answer: HTTPResponse) -> str:
    """The text of an answer. Raises when it is no page; a PDF is not even fetched."""
    status, kind = answer.status, answer.headers.get("Content-Type") or ""
    if status in (404, 410):
        raise _No("not found")
    if status == 202 or 400 <= status < 500:        # 202 means "accepted, but": some sites send a check for humans with it
        raise _No("refused", f"the site answers with {status}")
    if status >= 500:
        raise _No("cannot connect", f"the site has a fault of its own ({status})")
    if status not in (200, 203):
        raise _No("not a page", f"the site answers with {status}")
    if not _READABLE.fullmatch(re.split("[;,]", kind)[0].strip().lower()):
        raise _No("not a page", f"it is {kind[:60]}")
    body = _body(answer, PAGE_BYTES)
    text = _text(body, kind)
    if body.startswith(b"%PDF-") or "\0" in text[:200]:
        raise _No("not a page", "it says it is one, but it is a file")
    if not text.strip():
        raise _No("not a page", "it is empty")
    return text


def _body(answer: HTTPResponse, limit: int, cut: bool = False) -> bytes:
    """The body without its wrapping, never more than `limit` bytes. A few kilobytes can unpack to gigabytes, so we stop
    while unpacking and do not look afterwards. With `cut`, the whole lines of the first `limit` bytes will do."""
    body = raw = answer.read(limit + 1)
    if len(raw) <= limit and answer.length:
        raise IncompleteRead(raw)                   # fewer bytes than were announced
    wrapping = (answer.headers.get("Content-Encoding") or "").strip().lower()
    if wrapping in ("br", "zstd", "compress"):
        raise _No("cannot connect", f"its answer comes packed in a way we did not ask for ({wrapping})")
    if wrapping in ("gzip", "x-gzip") and raw.startswith(b"\x1f\x8b") and (cut or len(raw) <= limit):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as packed:
            body = packed.read(limit + 1)
    elif wrapping == "deflate" and (cut or len(raw) <= limit):
        headed = raw[:1] == b"\x78" and int.from_bytes(raw[:2], "big") % 31 == 0        # some servers leave these two bytes out
        unpacker = zlib.decompressobj(zlib.MAX_WBITS if headed else -zlib.MAX_WBITS)
        body = unpacker.decompress(raw, limit + 1)
        if len(body) <= limit and not unpacker.eof:
            raise EOFError
    if len(body) > limit and not cut:
        raise _No("too big", f"more than {limit / 1e6:g} megabytes")
    return body if len(body) <= limit else body[:limit].rpartition(b"\n")[0]


#: The alphabets of web pages, by Python's names, and what browsers take in the place of some. Python knows many more, but
#: some of those are no alphabets at all, and with others a page takes minutes.
_ALPHABETS = re.compile(r"utf-8|cp(?:866|874|932|949|950|125\d)|koi8-[ru]|mac-roman|gb18030|big5hkscs|euc_jp|iso2022_jp|iso8859-\d+")
_INSTEAD = {"ascii": "cp1252", "iso8859-1": "cp1252", "iso8859-9": "cp1254", "iso8859-11": "cp874", "tis-620": "cp874",
            "gb2312": "gb18030", "gbk": "gb18030", "shift_jis": "cp932", "euc_kr": "cp949", "big5": "big5hkscs"}
_NAMED = r"(?i:charset|encoding)\s{0,20}=\s{0,20}(?:[\"']\s{0,20})?([\w.:-]{1,40})"


def _text(body: bytes, content_type: str) -> str:
    """The letters of a page: as its first bytes say, or its header, or its own first lines, else UTF-8."""
    for mark, alphabet in ((codecs.BOM_UTF8, "utf-8"), (codecs.BOM_UTF16_LE, "utf-16-le"), (codecs.BOM_UTF16_BE, "utf-16-be")):
        if body.startswith(mark):
            return body[len(mark):].decode(alphabet, "replace")
    for said in (re.search(_NAMED, content_type), re.search(rf"<[^>]*?\b{_NAMED}", body[:4096].decode("latin-1"))):
        try:
            name = codecs.lookup(said.group(1)).name if said else ""
        except (LookupError, UnicodeError):
            continue
        if _ALPHABETS.fullmatch(_INSTEAD.get(name, name)):
            return body.decode(_INSTEAD.get(name, name), "replace")
    text = body.decode("utf-8", "replace")
    if "�" in text and not re.search("[^\0-\x7f�]", text):        # not one special letter came out right
        return body.decode("cp1252", "replace")
    return text


def _why(trouble: Exception) -> tuple[str, str]:
    """What an exception means to whoever asked for the page: reason and note."""
    if isinstance(trouble, _No):
        return trouble.reason, trouble.note
    if isinstance(trouble, TimeoutError):
        return "too slow", f"it did not arrive within {PAGE_SECONDS:g} seconds, or fell silent for {CONNECTION_SECONDS:g}"
    if isinstance(trouble, socket.gaierror):
        if trouble.errno in (socket.EAI_NONAME, getattr(socket, "EAI_NODATA", None)):
            return "no such site", ""
        return "cannot connect", "names cannot be looked up at the moment; is this computer online?"
    if isinstance(trouble, ssl.SSLCertVerificationError):
        return "cannot connect", f"its certificate is not valid: {trouble.verify_message}"
    if isinstance(trouble, ssl.SSLError):
        return "cannot connect", f"no secure connection: {trouble.reason or trouble}"
    if isinstance(trouble, (HTTPException, EOFError, zlib.error, gzip.BadGzipFile)):
        return "cannot connect", "its answer broke off or makes no sense"
    return "cannot connect", getattr(trouble, "strerror", None) or type(trouble).__name__
