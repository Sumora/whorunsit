"""Reading one website: page after page, until it has said who runs the company or has nothing more that sounds like it."""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import replace
from datetime import date, timedelta
from urllib.parse import urljoin

from . import evidence, pages
from .evidence import Excerpt
from .lines import Sheet, read
from .passages import Passage
from .removed import registrable
from .titles import slug
from .web import Page

MOST_LETTERS = 8_000_000                    # of one website, as `Sheet.size` counts them. An ordinary one has less than a million
AN_OLD_ARTICLE = timedelta(days=400)        # of their own news: later somebody else may have come
_REFRESH = re.compile(r"<meta[^>]{0,80}http-equiv=[\"']?refresh[\"']?[^>]{0,80}url=[\"']?([^\"'>\s]{1,300})", re.I)
_FILLER = re.compile(r"\blorem ipsum\b|\bdolor sit amet\b|\bconsectetu\w+ adipis\w+|\b(?:name surname|john doe|jane doe|your name here)\b|(?:©|\bcopyright)\W{0,3}(?:(?:19|20)\d\d\W{0,3})?(?:your )?company name\b(?!\s*:)", re.I)
#: The rest of the Latin, and the sample text of a website kit, whose "About us" shows an invented crew until somebody writes their own. A line of it counts once.
_SAMPLE = re.compile(r"\bexcepteur sint\b|\bcupidatat non proident\b|\bdeserunt mollit\b|\beiusmod tempor\b|\bduis aute irure\b|\bquis nostrud exercitation\b|\bwrite one or two paragraphs describing your product|"
                     r"\bstart with the customer\W{1,3}find out what they want\b|\bone of the iconic people in life who can say they love what they do\b", re.I)
_NO_NUMBER = re.compile(r"(?<!\d)(?<!\d[ .-])(?:\(?000\)?[ .-]{1,9}(?:000|111|123)[ .-]{1,9}\d{3,4}|\(?123\)?[ .-]{0,9}456[ .-]{0,9}7890|\+?1?[ .-]{0,9}\(?555\)?[ .-]{1,9}555[ .-]{1,9}\d{4})(?!\d)")
_MAPS = re.compile(r"^[^\S\n]*sitemap:\s*(https?://\S+)", re.I | re.M)      # within its line: from each of many empty lines \s* would run to the end
_DATED = re.compile(r'"date(?:Modified|Published)"\s*:\s*"((?:19|20)\d\d-\d\d-\d\d)')
_CAME_OUT = re.compile(r'"datePublished"\s*:\s*"((?:19|20)\d\d-\d\d-\d\d)')
_IN_ADDRESS = re.compile(r"/(20\d\d)[/-](\d\d)(?:[/-](\d\d))?(?:/|-|$)")


class Reading:
    """The pages of one website that were read, and the lines on them that may name whoever runs the company."""

    def __init__(self, front: Page, get: Callable[[str], Page], names_somebody: Callable[[Reading], bool] | None = None) -> None:
        self._names_somebody = names_somebody                   # without a model: whether the rules have found a name. For `evidence` a customer who praises us as "CEO" is a chief, and then two pages would be all we read
        self.sheets: list[tuple[str, str, Sheet]] = []          # kind, address, page
        self.days: dict[str, str] = {}                          # address: the day a page gives as its own
        self.new: set[str] = set()                              # the pieces of news that came out in these 400 days, whenever they were changed
        self.found: list[Excerpt] = []
        self.cut: dict[str, list[Passage]] = {}                 # address: what the rules look at
        self._seen: set[int] = set()
        self._letters = 0
        sheet = read(front.text)
        onward = _REFRESH.search(front.text[:20_000]) if len(sheet.lines) < 25 else None
        if onward:
            there = get(pages.join(front.url, onward[1]))
            if there.text:
                front, sheet = there, read(there.text)
        self.front, self._home = front.url, registrable(front.url)
        self._take("home", front.url, front.text, sheet)
        self.tour = pages.Tour(front.url, sheet, sparing=names_somebody is not None)
        self.refused: dict[str, str] = {}                       # address: why there is no page
        self._walk(self.tour, get)
        if not any(one.weight >= 2 for one in self.found):
            for kind, url, page in self.sheets:
                if kind != "news":
                    self.found += evidence.people_alone(url, kind, page)

    def _walk(self, tour: pages.Tour, get: Callable[[str], Page]) -> None:
        asked = 1
        while asked < pages.MOST_PAGES and self._letters < MOST_LETTERS:
            known = evidence.named_chief(self.found) and (self._names_somebody is None or self._names_somebody(self))
            onward = tour.next(least=40 if known else 1)
            if onward is None or (not known and onward[2] < 40):
                if not known and tour.map_needed():
                    named = _MAPS.findall(get(urljoin(self.front, "/robots.txt")).text)     # it was read already: no site is asked twice
                    maps = [one for one in named if pages.join(one) and registrable(one) == self._home][:2] or [urljoin(self.front, "/sitemap.xml")]
                    maps = [one for first in maps for one in tour.take_map(get(first).text)][:2]
                    asked += 1
                    for one in maps:
                        tour.take_map(get(one).text)
                        asked += 1
                    if onward:
                        tour.back(onward)
                    continue
                if onward is None:
                    return
            if known and asked >= pages.CORE:
                return
            kind, url, _ = onward
            page = get(url)
            asked += 1
            if not page.text:
                self.refused[url] = page.reason
            if not page.text or registrable(page.url) != self._home or pages.asks_for_a_human(page.text):
                continue                    # /team may open the page of the company that bought this one
            sheet = read(page.text)
            if self._take(kind, page.url, page.text, sheet):
                tour.see(page.url, sheet, kind)

    def _take(self, kind: str, url: str, text: str, sheet: Sheet) -> bool:
        self._letters += sheet.size
        same = hash(tuple(sheet.lines))
        if same in self._seen or never_filled_in(sheet):
            return False                    # the front page once more
        self._seen.add(same)
        kind = "news" if kind == "article" else kind
        day = _day(kind, url, text, sheet)
        if kind == "news" and day and date.fromisoformat(day) < date.today() - AN_OLD_ARTICLE:
            return True                     # its links are good, its words are old
        self.sheets.append((kind, url, sheet))
        self.days[url] = day
        if kind == "news" and _came_out(url, text, sheet) >= (date.today() - AN_OLD_ARTICLE).isoformat():
            self.new.add(url)
        self.found += [replace(one, day=day if kind == "news" else "") for one in evidence.excerpts(url, kind, sheet)]
        return True

    def identity(self) -> list[str]:
        """What the website calls its company."""
        return evidence.identity(self.sheets)

    def called(self) -> str:
        """The company's name, as the front page has it."""
        about = self.sheets[0][2].about if self.sheets else {}
        said = [about.get("og:site_name", ""), *re.split(r"\s+[|–—·•:-]+\s+|\s*[|•]\s*", about.get("title", ""))]
        label = re.sub("[^a-z0-9]", "", self._home.partition(".")[0])
        return next((one for one in said if one and slug(one)[:4] == label[:4]), next((one for one in said if 0 < len(one) <= 40), ""))


def never_filled_in(sheet: Sheet) -> bool:
    """A bought template with its invented people: filler text or a telephone number nobody can have, more than once."""
    text = "\n".join(sheet.lines)
    return len(_FILLER.findall(text)) + len(_NO_NUMBER.findall(text)) + sum(_SAMPLE.search(line) is not None for line in sheet.lines) >= 2


def _came_out(url: str, text: str, sheet: Sheet) -> str:
    """The first day that a piece of news gives as its own, "" without one. A website that has moved has changed all its old ones since."""
    there = _IN_ADDRESS.search(url)
    said = [*(sheet.about.get(what, "") for what in ("article:published_time", "datepublished", "date", "time")), *_CAME_OUT.findall(text), f"{there[1]}-{there[2]}-{there[3] or '28'}" if there else ""]
    return min((one[:10] for one in said if re.match(r"(?:19|20)\d\d-\d\d-\d\d", one)), default="")


def _day(kind: str, url: str, text: str, sheet: Sheet) -> str:
    """The day a page gives as its own, "2024-05-01". A year in its small print says nothing: that is a copyright."""
    said = [sheet.about.get(what, "") for what in ("article:modified_time", "og:updated_time", "article:published_time", "datemodified", "datepublished", "date")]
    said += _DATED.findall(text) + ([sheet.about.get("time", "")] if kind == "news" else [])
    if kind == "news" and (there := _IN_ADDRESS.search(url)):
        said.append(f"{there[1]}-{there[2]}-{there[3] or '28'}")
    days = []
    for one in said:
        try:
            days.append(date.fromisoformat(one[:10]).isoformat())
        except ValueError:
            continue
    return max(days, default="")
