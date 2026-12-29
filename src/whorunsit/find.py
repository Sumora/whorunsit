"""From a website to an answer.

    answer = whorunsit("acme.com")
    print(answer.name or answer.why)
"""
from __future__ import annotations

import logging
import re
import time
import unicodedata
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from typing import Any, Protocol
from urllib.parse import unquote, urljoin

from . import core, registers, web
from .core import Person, Proof
from .model import Model
from .post import MAX_CENTS, Purse
from .proof import without_contacts
from .reading import Reading
from .removed import is_removed, registrable
from .web import REASONS, Page, Reader

PATIENCE = 15.0         # seconds in which we go on trying other addresses for the front page

_log = logging.getLogger("whorunsit")


@dataclass(frozen=True)
class Answer:
    """Who it is, or why there is nobody. `if answer:` asks whether somebody was found."""
    website: str
    company: str = ""                   # its name, as it was given or as the website has it
    name: str = ""
    job: str = ""                       # as the page writes it
    level: str = "nobody"               # sure, likely, nobody
    but: str = ""                       # what keeps a likely one from being a sure one
    pages: tuple[Proof, ...] = ()       # the proof: addresses and words
    others: tuple[Person, ...] = ()     # who else may run it
    why: str = ""                       # why nobody is named
    cents: float = 0.0                  # what it has cost, by what the service says
    seconds: float = 0.0
    profile: str = ""                   # their address on LinkedIn, where the company's own page links it

    def __bool__(self) -> bool:
        return bool(self.name)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class Reads(Protocol):
    """Anything that gives a page for an address. `Reader` does."""

    def get(self, url: str) -> Page: ...


class Asks(core.Asks, Protocol):
    """Anything that answers questions for money. `Model` does."""

    def paying_from(self, purse: Purse) -> Asks:
        """The same for one company, whose questions are paid from this purse."""


class NotAWebsite(ValueError):
    """What was typed is no website of a company. The text says in one line what to type instead."""


def whorunsit(website: str, company: str | None = None, *, reader: Reads | None = None, model: Asks | str | None = "env",
              register: bool = True, country: str = "", max_cents: float = MAX_CENTS) -> Answer:
    """Who runs the company with this website?

    `company` is its name, if you know it. `reader` can be anything with a `get(url)` that gives a `Page`. `model` is taken from the environment ("env"),
    left out (None), or yours (`Asks` above). `register=False` leaves the official registers alone; `country` helps to find the right one. No more than `max_cents` is spent.

    Raises `NotAWebsite` when `website` is none, and ValueError when WHORUNSIT_MODEL wants a model that cannot be had."""
    began, start, purse = time.monotonic(), _start(website), Purse(max_cents)
    given = Model.from_env() if isinstance(model, str) else model
    asked = given.paying_from(purse) if given else None
    company = " ".join((company or "").split())[:120]

    said: dict[int, list[Person]] = {}

    def is_hidden(text: str) -> bool:
        return _speaks_of_one(text, domains)

    def by_rules(so_far: Reading) -> list[Person]:
        """What the rules make of the pages up to here. They are asked again only when a page more has been read."""
        pages = len(so_far.sheets)
        if pages not in said:
            said.clear()
            said[pages] = core.from_rules(site.website, company, so_far, is_hidden)
        return said[pages]

    with web.one_website():
        site = Site(start, reader or Reader())
        domains = {registrable(site.website), registrable(site.front.url)}
        reading = Reading(site.front, site.get, None if asked else lambda so_far: bool(by_rules(so_far))) if site.front.text else None
    people: list[Person] = []
    if reading:
        by_model = core.from_site(site.website, company, reading, asked, is_hidden) if asked else None
        people = by_rules(reading) if by_model is None else by_model
        if register and not any(one.level == core.SURE for one in people):
            people = core.with_register(people, registers.officers(site.website, company, reading.sheets, country=country), company, core.called(site.website, reading))
    people = [replace(one, job="" if is_hidden(one.job) else _plain(one.job), but="the wording leaves a doubt" if is_hidden(one.but) else one.but, pages=tuple(_quiet(page, is_hidden) for page in one.pages))
              for one in people if not _asked_out(one.name, domains)]
    troubles = asked.troubles if asked else []
    called = reading.called()[:300] if reading and not company else ""
    answer = Answer(site.website, company or ("" if is_hidden(called) else _plain(called)), cents=round(purse.spent, 4), seconds=round(time.monotonic() - began, 2))
    if not people:
        return replace(answer, why="; ".join(dict.fromkeys([_why(site), *troubles])))
    for trouble in troubles:                    # an answer has no place for them, but whoever owns the key wants to know
        _log.warning("%s", trouble)
    first = people[0]
    return replace(answer, name=first.name, job=first.job, level=first.level, but=first.but, pages=first.pages, others=tuple(people[1:]), profile=first.profile)


def _why(site: Site) -> str:
    """Why there is nobody. Where somebody asked not to be named it is the ordinary reason, word for word."""
    page = site.front
    if page.text:
        return "nobody was found on the pages that were read"
    return f"the website could not be read: {REASONS[page.reason]}" + (f" ({page.note})" if page.note else "")


# No contacts.

#: Two signs that look like those of an ordinary address or number and are others: the wide @, and the dots and hyphens of good typesetting. And an AT in capitals.
_WIDE = re.compile(r"[^\s,;|()]{1,64}＠[^\s,;|()]{1,64}|(?<![\w.+-])(?:[a-z][\w.+-]{0,40}|\w{1,40}\.[\w.+-]{1,40}) AT [\w-]{1,40}(?:\.[\w-]{1,40}){1,3}")
_SET = re.compile(r"(?:\+\d(?:[\s()/.\-–‑·]{0,3}\d){5,16}|(?:\(|\b)\d(?:[\s()/.\-–‑·]{0,3}\d){6,16})\b")
_YEARS = re.compile(r"\(?(?:19|20)\d\d\D{1,3}(?:19|20)\d\d")


def _plain(text: str) -> str:
    """The text without e-mail addresses, telephone numbers and birthdays, also in four spellings that `without_contacts` does not know."""
    text = _SET.sub(lambda number: " " if re.search("[‑·]", number[0]) and not _YEARS.fullmatch(number[0]) else number[0], _WIDE.sub(" ", text))
    return without_contacts(text)


# People who asked not to be named.

def _asked_out(name: str, domains: set[str]) -> bool:
    return any(is_removed(name, domain) for domain in domains)


def _speaks_of_one(text: str, domains: set[str]) -> bool:
    """Whether a text, a job or an address (`/team/ann-lee`) names somebody who asked not to be named."""
    words = [word for word in re.split(r"[^\w'’.]+|_|(?<=\w{3})\.", unquote(text)) if word]
    if "//" in text:                    # /team/annlee
        words += [f"{word[:cut]} {word[cut:]}" for word in words if 5 <= len(word) <= 30 and word.isascii() for cut in range(2, len(word) - 1)]
    bare = [re.sub(r"(?<=\w{2})(?:['’]s?|s)$", "", word) for word in words]                       # "Ann Lee's company", "Jörg Müllers Nachfolger"
    return any(_asked_out(" ".join(some[at:at + size]), domains) for some in ((words, bare) if bare != words else (words,)) for at in range(len(some)) for size in (6, 1))      # one by one for the names that are written without a space


def _quiet(proof: Proof, is_hidden: Callable[[str], bool]) -> Proof:
    """The proof without e-mail addresses and telephone numbers, and without its words or its page where they name somebody who asked not to be named: then the front page stands for it."""
    words = _plain(proof.words).strip(" |,")
    return Proof(urljoin(proof.url, "/") if is_hidden(proof.url) else proof.url, "" if is_hidden(proof.words) else words)


# The website.

class Site:
    """The company's website, as the core gets it."""

    def __init__(self, start: web._Address, reader: Reads) -> None:
        self.website = start.host.removeprefix("www.")
        self._reader = reader
        self._read: dict[str, Page] = {}        # nobody is asked for one page twice
        self.front = self._open(start)

    def get(self, link: str) -> Page:
        """Read another page. The link may be relative to the front page. Never raises."""
        try:
            link = urljoin(self.front.url, link)
        except ValueError:
            pass                        # the reader will say what is wrong with it
        if link not in self._read:
            self._read[link] = self._reader.get(link)
        return self._read[link]

    def _open(self, start: web._Address) -> Page:
        """The front page. Some companies answer only with www, some only without, and some only without https, or with a certificate that is broken or that of somebody else."""
        began, hosts = time.monotonic(), [start.host]
        if self.website == registrable(start.host):
            hosts.append(self.website if start.host != self.website else f"www.{self.website}")
        tried: list[Page] = []
        for address in dict.fromkeys(f"{scheme}://{host}{start.path}" for scheme in (start.scheme, "http") for host in hosts):
            tried.append(self._reader.get(address))
            if tried[-1].reason not in ("no such site", "cannot connect"):
                return tried[-1]        # it is there; and where it says no, we do not try the back door
            if time.monotonic() - began > PATIENCE:
                break
        return tried[0]


_ENDING = re.compile(r"\.(?:[a-z]{2,63}|xn--[a-z0-9-]+)")          # .com, .org: something an address in numbers does not have


def _start(typed: str) -> web._Address:
    """`www.Acme.com/en` -> the address to begin with. Raises when it is no website."""
    text = _seen(str(typed or "")).strip()
    if "@" in text and "://" not in text:
        raise NotAWebsite("That is an e-mail address. Type the company's website instead, such as acme.com.")
    try:
        start = web._address(text if "://" in text else f"https://{text}")
    except web._No as no:
        raise NotAWebsite(_INSTEAD.get(no.reason, _OTHERWISE)) from None
    if not _ENDING.fullmatch(start.host[start.host.rindex("."):]):
        raise NotAWebsite(_OTHERWISE)
    return start


def _seen(typed: str) -> str:
    """Without the signs that nobody sees, such as a space of no width: they come along when an address is copied from a page or a chat. Two of them are
    letters of a kind in Persian and Hindi, so where there are other letters than ours they stay."""
    text = "".join(sign for sign in typed if unicodedata.category(sign) != "Cf" or sign in "\u200c\u200d")
    return text if re.search("[^\0-\x7f\u200c\u200d]", text) else re.sub("[\u200c\u200d]", "", text)


_OTHERWISE = "That is no public website. Type one, such as acme.com: this looks up companies, never a person by name."
_INSTEAD = {
    "closed source": "LinkedIn, Facebook and the like are not read. Type the company's own website, such as acme.com.",
    "refused": "That is a page to sign in. Type the front page of the company's website, such as acme.com.",
}
