"""The few lines of a website that may say who runs the company, each with the page and the heading it stands under.

A website has thousands of lines and a question to a model costs by the letter, so only the lines around a word for a job are kept: the box of a team page that
holds it, or the lines above and below, or the words around it in a paragraph. Nothing is decided here."""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from . import names
from .lines import Sheet
from .words import find, fold, fold_with_places

MOST_TEXT = 4_200               # letters of all excerpts in one question
MOST_EXCERPTS = 26
LONGEST = 520                   # of one excerpt
LONG_LINE = 200                 # a longer one is a paragraph
AROUND = 170                    # letters on each side of a job in a paragraph
MOST_LOOKS = 1_500              # for a name beside a job in the paragraphs of one page; an ordinary one has less than a hundred
NEAR = 2                        # lines above and below a job, where the page has no boxes

_TOP = ("runs", "managing", "presides", "founded", "founded by", "owns", "by law")
_MAYBE = ("directs", "shares", "chairs", "interim", "publisher")
_PARTS = ("chief of", "leads", "heads", "deputy")
_ON_A_LEGAL_PAGE = ("by law, on a legal page only", "answers for the site")
_RANK = {"team": 0, "law": 1, "order": 1, "about": 2, "contact": 3, "home": 4, "person": 3, "data": 2, "news": 6}
_FORM = re.compile(r"©|\(c\)|copyright", re.I)
_CONTACT = re.compile(r"\S+@\S+|(?:\+|\b00)\d[\d ()/.-]{6,}\d|\b0\d[\d ()/.-]{6,}\d")


@dataclass(frozen=True)
class Excerpt:
    """Some lines of one page that stand together."""
    url: str
    kind: str                       # team, law, order, about, contact, home, person, news, data
    lines: tuple[str, ...]
    head: str = ""
    weight: int = 0                 # 3 a word for whoever runs a company, 2 one that may be, 1 the head of a part, 0 a name alone
    at: int = 0
    also: tuple[str, ...] = field(default=())       # other pages that say the same
    day: str = ""                   # of a page of news

    @property
    def text(self) -> str:
        return " | ".join(self.lines)


def excerpts(url: str, kind: str, sheet: Sheet) -> list[Excerpt]:
    """What one page has to say."""
    lines = sheet.lines
    marks: dict[int, int] = {}
    found: list[Excerpt] = []
    heads, looks = {row: text for row, text in sheet.heads}, MOST_LOOKS
    kinds = (*_TOP, *_MAYBE, *_PARTS, *(_ON_A_LEGAL_PAGE if kind == "law" else ()))
    for at, line in enumerate(lines):
        if len(found) + len(marks) > 160:
            break
        if len(line) > LONG_LINE:
            some, looks = _in_a_paragraph(url, kind, line[:12_000], at, _head(heads, at), looks)
            found += some
            continue
        hits = {hit.kind for hit in find(fold(line), *kinds)}
        if hits:
            marks[at] = 3 if hits & {*_TOP, *_ON_A_LEGAL_PAGE} else 2 if hits & set(_MAYBE) else 1
    rows: dict[int, int] = {}
    for at, weight in marks.items():
        if weight == 1 and kind not in ("team", "order", "about", "person"):
            continue
        for row in _around(sheet, at, kind):
            rows[row] = max(rows.get(row, 0), weight)
    for block in _blocks(sorted(rows)):
        weight, there = max(rows[row] for row in block), tuple(lines[row] for row in block if len(lines[row]) <= LONG_LINE)
        if there:
            named = any(names.clean(one) or names.names_in(one) for one in there)
            found += _cut(Excerpt(url, kind, there, _head(heads, block[0]), weight if named else 0, block[0]), {at - block[0] for at in marks})
    return found + _structured(url, sheet)


def people_alone(url: str, kind: str, sheet: Sheet) -> list[Excerpt]:
    """Lines with a name and no job, for the website of somebody who works alone and calls it nothing."""
    found = []
    for at, line in enumerate(sheet.lines[:600]):
        some = [name for name in names.names_in(line[:1500]) if names.is_known(name)]
        if some:
            plain = line.find(some[0].split()[0])
            words = line if len(line) <= LONG_LINE else line[max(0, plain - 60):plain + 240]
            found.append(Excerpt(url, kind, tuple(one for one in (*sheet.lines[max(0, at - 1):at], words, *sheet.lines[at + 1:at + 2]) if len(one) <= 300), "", 0, at))
        if len(found) >= 4:
            break
    return found


def best(all_of_them: Iterable[Excerpt], most: int = MOST_TEXT) -> list[Excerpt]:
    """The most telling ones that fit into one question, page by page. What stands on every page counts once."""
    chosen: list[Excerpt] = []
    seen: list[set[str]] = []
    size = 0
    for one in sorted(all_of_them, key=lambda one: (-one.weight, _RANK.get(one.kind, 5), one.at)):
        words = set(re.findall(r"\w+", fold(one.text)))
        twin = next((at for at, old in enumerate(seen) if len(words & old) >= 0.85 * len(words)), None)
        if twin is not None:
            if one.url != chosen[twin].url and one.url not in chosen[twin].also and one.kind != "news":
                chosen[twin] = replace(chosen[twin], also=(*chosen[twin].also, one.url))
            continue
        if size + len(one.text) > most or len(chosen) >= MOST_EXCERPTS or not words:
            continue
        chosen.append(one)
        seen.append(words)
        size += len(one.text) + 40
    return sorted(chosen, key=lambda one: (_RANK.get(one.kind, 5), one.url, one.at))


def named_chief(some: Iterable[Excerpt]) -> bool:
    """Somebody stands beside a word for whoever runs a company, on a page that is about this company."""
    return any(one.weight >= 3 and one.kind not in ("home", "news") for one in some)


# How a page is cut.

def _around(sheet: Sheet, at: int, kind: str) -> range:
    """The box of the page that holds this line and somebody's name, else the lines above and below."""
    boxes = sorted((end - first, first, end) for first, end in sheet.boxes if first <= at < end and end - first >= 2)
    for size, first, end in boxes:
        if size <= 9 and any(names.clean(sheet.lines[row]) for row in range(first, min(end, len(sheet.lines))) if row != at):
            return range(first, min(end, len(sheet.lines)))
    after = 5 if kind == "law" else NEAR
    return range(max(0, at - NEAR), min(len(sheet.lines), at + after + 1))


def _blocks(rows: Sequence[int]) -> Iterator[list[int]]:
    block: list[int] = []
    for row in rows:
        if block and (row > block[-1] + 1 or len(block) >= 12):
            yield block
            block = []
        block.append(row)
    if block:
        yield block


def _cut(one: Excerpt, marks: set[int]) -> list[Excerpt]:
    """In pieces that are not too long."""
    out, some, size = [], [], 0
    for line in one.lines:
        if some and size + len(line) > LONGEST:
            out.append(replace(one, lines=tuple(some)))
            some, size = [], 0
        some.append(line)
        size += len(line) + 3
    return [*out, replace(one, lines=tuple(some))]


def _in_a_paragraph(url: str, kind: str, line: str, at: int, head: str, looks: int) -> tuple[list[Excerpt], int]:
    """And how often we may still look for a name on this page."""
    plain, places = fold_with_places(line)
    found, until = [], -1
    for hit in find(plain, *_TOP, *_MAYBE):
        begin, end = places[hit.start], places[min(hit.end, len(places)) - 1] + 1
        if begin < until or len(found) >= 5 or looks <= 0:
            continue
        looks -= 1
        first, last = max(0, begin - AROUND), min(len(line), end + AROUND)
        first = line.find(" ", first) + 1 if first else 0
        last = line.rfind(" ", 0, last) if last < len(line) else last
        words = line[first:max(last, end)]
        some = names.names_in(words)
        if some:
            found.append(Excerpt(url, kind, (words,), head, (3 if hit.kind in _TOP else 2) if any(map(names.is_known, some)) else 1, at))
            until = last
    return found, looks


def _head(heads: dict[int, str], at: int) -> str:
    return next((heads[row][:70] for row in range(at, max(-1, at - 25), -1) if row in heads), "")


# What a page says for machines.

def _structured(url: str, sheet: Sheet) -> list[Excerpt]:
    """Schema.org: a Person with a job, and the founders of an Organization."""
    found: dict[str, int] = {}
    for script in sheet.data:
        for role, thing in _things(_parsed(script)):
            job, name = _word(thing.get("jobTitle")), _word(thing.get("name"))
            if not name or not names.clean(name) or not (job or role == "founder") or role == "author" and not job:
                continue
            house = _word((thing.get("worksFor") or {}).get("name") if isinstance(thing.get("worksFor"), dict) else "")
            hits = {hit.kind for hit in find(fold(job), *_TOP, *_MAYBE)}
            words = f"{name} | {job or 'Founder'}{f' | works for {house}' if house else ''}"
            found[words] = 3 if hits & set(_TOP) or role == "founder" else 2 if hits else 0
    return [Excerpt(url, "data", (words,), "", weight, 0) for words, weight in list(found.items())[:12] if weight]


_OUR_HOUSE = ("founder", "founders", "employee", "employees")


def stated(sheet: Sheet, is_ours: Callable[[str, str], bool]) -> list[tuple[str, str]]:
    """Whom an organisation names in schema.org as its founders and its crew, with their jobs. `is_ours`: whether a name and an address are those of this company: a page also describes customers,
    and whoever speaks there or has written it is nobody of ours."""
    found: dict[tuple[str, str], None] = {}
    for script in sheet.data:
        for house in _houses(_parsed(script)):
            if not is_ours(_word(house.get("name")), _word(house.get("url") or house.get("@id"))):
                continue
            for role in _OUR_HOUSE:
                some = house.get(role)
                for one in (some if isinstance(some, list) else [some])[:200]:
                    if isinstance(one, dict) and "Organization" not in str(one.get("@type")):
                        name, job = names.clean(_word(one.get("name"))), _word(one.get("jobTitle"))
                        if name and (job or role.startswith("founder")):
                            found.setdefault((name, job or "Founder"))
    return list(found)


def _houses(data: Any, deep: int = 0) -> Iterator[dict[str, Any]]:
    """Everything in there that has founders or a crew."""
    if deep > 8:
        return
    if isinstance(data, list):
        for one in data[:200]:
            yield from _houses(one, deep + 1)
    elif isinstance(data, dict):
        if any(role in data for role in _OUR_HOUSE):
            yield data
        for one in data.values():
            if isinstance(one, (dict, list)):
                yield from _houses(one, deep + 1)


def _parsed(script: str) -> Any:
    try:
        return json.loads(re.sub(r"[\x00-\x1f]", " ", script))
    except (ValueError, RecursionError):
        return None


def _things(data: Any, role: str = "", deep: int = 0) -> Iterator[tuple[str, dict[str, Any]]]:
    if deep > 8:
        return
    if isinstance(data, list):
        for one in data[:200]:
            yield from _things(one, role, deep + 1)
    elif isinstance(data, dict):
        kind = data.get("@type")
        if "Person" in (kind if isinstance(kind, list) else [kind]) or role == "founder" and "Organization" not in str(kind):
            yield role, data
        for what, one in data.items():
            if isinstance(one, (dict, list)):
                yield from _things(one, what if what != "@graph" else "", deep + 1)


def _word(value: Any) -> str:
    value = value[0] if isinstance(value, list) and value else value
    return " ".join(value.split())[:120] if isinstance(value, str) else ""


# Whose website it is.

def identity(sheets: Iterable[tuple[str, str, Sheet]], most: int = 5) -> list[str]:
    """What the website calls its company: its title, its name for other programs, and the lines with a legal form or a copyright."""
    found: list[str] = []
    rows = list(sheets)
    for kind, _, sheet in rows:
        if kind == "home":
            found += [sheet.about.get("og:site_name", ""), sheet.about.get("title", "")[:90]]
    legal: dict[str, int] = {}
    for kind, _, sheet in rows:
        for line in sheet.lines:
            if len(line) <= 110 and (find(fold(line), "legal forms") or _FORM.search(line)):
                line = _CONTACT.sub("", line).strip()
                legal[line] = legal.get(line, 0) + (3 if kind == "law" else 1)
    found += [line for line, _ in sorted(legal.items(), key=lambda row: -row[1])[:4]]
    return list(dict.fromkeys(line for line in found if line))[:most + 2]
