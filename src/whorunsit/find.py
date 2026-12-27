"""From a website to an answer.

    answer = whorunsit("acme.com")
    print(answer.name or answer.why)
"""
from __future__ import annotations

import logging
import re
import time
from dataclasses import asdict, dataclass, replace
from typing import Any
from urllib.parse import urljoin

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

    def __bool__(self) -> bool:
        return bool(self.name)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class NotAWebsite(ValueError):
    """What was typed is no website of a company. The text says in one line what to type instead."""


def whorunsit(website: str, company: str | None = None, *, reader: Reader | None = None, model: Model | str | None = "env",
              register: bool = True, country: str = "", max_cents: float = MAX_CENTS) -> Answer:
    """Who runs the company with this website?

    `company` is its name, if you know it. `reader` can be anything with a `get(url)` that gives a `Page`. `model` is taken from the environment ("env"),
    left out (None), or yours. `register=False` leaves the official registers alone; `country` helps to find the right one. No more than `max_cents` is spent.

    Raises `NotAWebsite` when `website` is none, and ValueError when WHORUNSIT_MODEL wants a model that cannot be had."""
    began, start, purse = time.monotonic(), _start(website), Purse(max_cents)
    asked = Model.from_env() if model == "env" else model
    asked = asked.paying_from(purse) if asked else None
    company = " ".join((company or "").split())[:120]

    site = Site(start, reader or Reader())
    people, reading = [], None
    if site.front.text:
        reading = Reading(site.front, site.get)
        people = core.from_site(site.website, company, reading, asked) if asked else None
        if people is None:
            people = core.from_rules(site.website, company, reading)
        if register and not any(one.level == core.SURE for one in people):
            people = core.with_register(people, registers.officers(site.website, company, reading.sheets, country=country), company)
    domains = {registrable(site.website), registrable(site.front.url)}
    people = [replace(one, job=without_contacts(one.job), pages=tuple(_quiet(page, domains) for page in one.pages)) for one in people if not _asked_out(one.name, domains)]
    troubles = asked.troubles if asked else []
    answer = Answer(site.website, company or (reading.called() if reading else ""), cents=round(purse.spent, 4), seconds=round(time.monotonic() - began, 2))
    if not people:
        return replace(answer, why="; ".join(dict.fromkeys([_why(site), *troubles])))
    for trouble in troubles:                    # an answer has no place for them, but whoever owns the key wants to know
        _log.warning("%s", trouble)
    first = people[0]
    return replace(answer, name=first.name, job=first.job, level=first.level, but=first.but, pages=first.pages, others=tuple(people[1:]))


def _why(site: Site) -> str:
    """Why there is nobody. Where somebody asked not to be named it is the ordinary reason, word for word."""
    page = site.front
    if page.text:
        return "no page that we could read says who runs it"
    return f"the website could not be read: {REASONS[page.reason]}" + (f" ({page.note})" if page.note else "")


# People who asked not to be named.

def _asked_out(name: str, domains: set[str]) -> bool:
    return any(is_removed(name, domain) for domain in domains)


def _quiet(proof: Proof, domains: set[str]) -> Proof:
    """The proof without e-mail addresses and telephone numbers, and without its words when they name somebody else who asked not to be named."""
    proof = Proof(proof.url, without_contacts(proof.words).strip(" |,"))
    words = proof.words.split()
    named = any(_asked_out(" ".join(words[at:at + 6]), domains) for at in range(len(words)))
    return Proof(proof.url, "") if named else proof


# The website.

class Site:
    """The company's website, as the core gets it."""

    def __init__(self, start: web._Address, reader: Reader) -> None:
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
        """The front page. Some companies answer only with www, some only without, and some only without https."""
        began, hosts = time.monotonic(), [start.host]
        if self.website == registrable(start.host):
            hosts.append(self.website if start.host != self.website else f"www.{self.website}")
        tried: list[Page] = []
        for address in dict.fromkeys(f"{scheme}://{host}{start.path}" for scheme in (start.scheme, "http") for host in hosts):
            if tried and address.startswith("http:") and "certificate" in tried[0].note:
                break                   # a wrong certificate is not forgiven by asking without one
            tried.append(self._reader.get(address))
            if tried[-1].reason not in ("no such site", "cannot connect"):
                return tried[-1]        # it is there; and where it says no, we do not try the back door
            if time.monotonic() - began > PATIENCE:
                break
        return tried[0]


_ENDING = re.compile(r"\.(?:[a-z]{2,63}|xn--[a-z0-9-]+)")          # .com, .org: something an address in numbers does not have


def _start(typed: str) -> web._Address:
    """`www.Acme.com/en` -> the address to begin with. Raises when it is no website."""
    text = str(typed or "").strip()
    if "@" in text and "://" not in text:
        raise NotAWebsite("That is an e-mail address. Type the company's website instead, such as acme.com.")
    try:
        start = web._address(text if "://" in text else f"https://{text}")
    except web._No as no:
        raise NotAWebsite(_INSTEAD.get(no.reason, _OTHERWISE)) from None
    if not _ENDING.fullmatch(start.host[start.host.rindex("."):]):
        raise NotAWebsite(_OTHERWISE)
    return start


_OTHERWISE = "That is no public website. Type one, such as acme.com: this looks up companies, never a person by name."
_INSTEAD = {
    "closed source": "LinkedIn, Facebook and the like are not read. Type the company's own website, such as acme.com.",
    "refused": "That is a page to sign in. Type the front page of the company's website, such as acme.com.",
}
