"""A web page the way somebody sees it: lines of text, and which of them stand together in one box.

One pass from front to back, however broken the page is. What a browser does not show (scripts, comments) is no text.
"""
from __future__ import annotations

import html
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from .names import clean

MOST_LETTERS = 1_500_000        # of one page, not counting its tags and scripts
MOST_LINES = 20_000             # three megabytes can be a million lines, and each of them is looked at several times
MOST_TAGS = 100_000             # or a million tags without a line
AS_LETTERS = 25                 # a line or a tag takes as long to read as so many letters
CARD = 14                       # lines, at most, of the box around one person
QUOTE = "“"                # put before the text of a <blockquote>

_TAG = re.compile(r"<(?:!--|[!?]|/?([a-zA-Z][a-zA-Z0-9:-]{0,30}))")
_UNSEEN = frozenset(("script", "style", "noscript", "svg", "template", "iframe"))
_BLOCKS = frozenset("h1 h2 h3 h4 h5 h6 p div li ul ol td th tr table section article header footer nav main aside title body figure figcaption dt dd dl "
                    "blockquote button br address option form hr".split())
_ALONE = frozenset("br img hr input meta link source wbr area base col embed param track".split())
#: These end where the next one of their kind begins, also when nobody closed them.
_NEXT = {"li": ("li",), "p": ("p",), "tr": ("tr",), "td": ("td", "th"), "th": ("td", "th"), "dt": ("dt", "dd"), "dd": ("dt", "dd"), "option": ("option",)}
_HOLDS_MORE = _BLOCKS - _NEXT.keys()
_VALUE = re.compile(r"(?<![\w:-])([a-zA-Z][\w:-]{0,40})\s{0,5}=\s{0,5}(\"[^\"]*\"|'[^']*'|[^\s\"'>]+)")
_END_OR_VALUE = re.compile(r"=\s{0,20}([\"'])|>")
_INVISIBLE = re.compile("[­​-‏⁠﻿]")
_NO_LETTER = re.compile(r"&#\d{8,};?")          # no letter has such a number, and from 4,300 digits on Python refuses to read it
_PICTURE_OF = re.compile(r"^(?:photo|picture|image|portrait|headshot) of |[-_ ]?\d+$", re.I)


@dataclass
class Sheet:
    """One page."""
    lines: list[str] = field(default_factory=list)
    boxes: set[tuple[int, int]] = field(default_factory=set)        # first line and end of each element that holds two lines or more, up to a card
    heads: list[tuple[int, str]] = field(default_factory=list)      # headings, with their lines
    links: list[tuple[str, str, int]] = field(default_factory=list)     # words, address, line
    about: dict[str, str] = field(default_factory=dict)             # what its <meta> tags say, its title, its first <time>
    data: list[str] = field(default_factory=list)                   # its <script type="application/ld+json">, unread
    size: int = 0                                                   # how much there was to read, in letters


def _values(tag: str) -> dict[str, str]:
    """The attributes of a tag."""
    return {name.lower(): " ".join(html.unescape(value.strip("\"'")).split()) for name, value in _VALUE.findall(tag[:4000])}


def _end_of_tag(text: str, at: int) -> int:
    """Where a tag ends. A value in quotes may hold a ">"."""
    while True:
        mark = _END_OR_VALUE.search(text, at)
        if not mark:
            return -1
        if not mark[1]:
            return mark.start()
        close = text.find(mark[1], mark.end(), mark.end() + 200_000)
        if close < 0:                           # a quote that nobody closed
            return text.find(">", mark.end())
        at = close + 1


def read(text: str) -> Sheet:
    """The lines, boxes, headings and links of an HTML page."""
    sheet = _Reading(text).sheet
    if len(sheet.lines) < HARDLY and "<script" in text:
        sheet.lines += _from_scripts(text)
    return sheet


HARDLY = 25                     # a page with fewer lines is one that a script builds: then the texts are in there
_SCRIPT, _SCRIPT_ENDS = re.compile(r"<script\b[^>]{0,500}>", re.I), re.compile("</script", re.I)
_STRING = re.compile(r'"((?:[^"\\]|\\.){3,600})"')
_NO_TEXT = re.compile(r"[{}<>=;_]|https?:|^[\w.#/:%-]+$|^[a-z][\w-]*(?: [a-z][\w:/.-]*)*$|\w\(|px\b|function")


def _from_scripts(text: str) -> list[str]:
    """The sentences and names in the data a script would build the page from."""
    found: dict[str, None] = {}
    for script in _scripts(text[:3_000_000]):
        script = script.replace('\\\\"', '"').replace('\\"', '"') if "__next_f" in script else script
        for string in _STRING.findall(script[:1_500_000]):
            try:
                string = json.loads(f'"{string}"')
            except ValueError:
                pass
            line = " ".join(html.unescape(re.sub("<[^<>]{0,300}>", " ", string)).split())
            if 3 <= len(line) <= 600 and not _NO_TEXT.search(line) and re.search(r"[^\W\d_]{2}", line):
                found.setdefault(line)
            if len(found) >= 1500:
                return list(found)
    return list(found)


def _scripts(text: str) -> Iterator[str]:
    """What stands in the first scripts with 200 letters or more."""
    at = 0
    for _ in range(60):
        begins = _SCRIPT.search(text, at)
        ends = _SCRIPT_ENDS.search(text, begins.end() + 200) if begins else None
        if not begins or not ends:              # without an end here there is none further down
            return
        yield text[begins.end():ends.start()]
        at = ends.end()


class _Reading:
    def __init__(self, text: str) -> None:
        self.text, self.sheet = text, Sheet()
        self.pending: list[str] = []                        # the text of the line we are in
        self.open: list[tuple[str, int]] = []               # the open elements, and the line each began with
        self.how_many: dict[str, int] = {}                  # of each kind are open
        self.link: tuple[str, int, int] | None = None       # the open <a>: address, line, and where its words begin
        self.unclosed: set[str] = set()                     # scripts and the like without an end: from there on they are ignored
        at = letters = tags = 0
        while letters < MOST_LETTERS and len(self.sheet.lines) < MOST_LINES and tags < MOST_TAGS:
            tag, tags = _TAG.search(text, at), tags + 1
            self.pending.append(text[at:tag.start() if tag else len(text)])
            letters += len(self.pending[-1])
            at = self._tag(tag) if tag else -1
            if at < 0:
                break
        self._line_ends()
        self.sheet.size = letters + AS_LETTERS * (tags + len(self.sheet.lines))

    def _line_ends(self) -> None:
        line = " ".join(_INVISIBLE.sub("", html.unescape(_NO_LETTER.sub("\ufffd", "".join(self.pending)))).split())
        self.pending.clear()
        if line:
            self.sheet.lines.append(line)

    def _tag(self, tag: re.Match[str]) -> int:
        """Take in one tag or comment. Gives the place behind it, or -1 when nothing follows."""
        text, sheet = self.text, self.sheet
        if tag[1] is None:
            mark = "-->" if tag[0] == "<!--" else ">"
            end = text.find(mark, tag.start() + 2)
            return end + len(mark) if end >= 0 else -1
        name, closes = tag[1].lower(), text[tag.start() + 1] == "/"
        end = text.find(">", tag.end()) if closes else _end_of_tag(text, tag.end())
        if end < 0:
            return -1
        inside = text[tag.end():end]
        if name in _UNSEEN and not closes and name not in self.unclosed and not inside.endswith("/"):
            hidden = re.compile(f"</{name}", re.I).search(text, end)
            if hidden:
                if name == "script" and "ld+json" in inside.lower() and len(sheet.data) < 20:
                    sheet.data.append(text[end + 1:hidden.start()][:300_000])
                return hidden.start()
            self.unclosed.add(name)
        if name in _BLOCKS:
            self._line_ends()
            if name == "blockquote" and not closes:
                self.pending.append(QUOTE)
            if name == "title" and closes and sheet.lines:
                sheet.about.setdefault("title", sheet.lines[-1])
        else:
            self.pending.append(" ")
        if closes:
            self._close(name, tag.start())
            return end + 1
        if name == "a" and "href" in inside.lower():
            self.link = (_values(inside).get("href", ""), len(sheet.lines), end + 1)
        elif name == "img" and "alt" in inside.lower():
            alt = _PICTURE_OF.sub("", _values(inside).get("alt", "")[:80])
            if clean(alt):
                self._line_ends()
                sheet.lines.append(alt)                     # on many pages only the picture says who it is
        elif name in ("meta", "time", "base"):
            said = _values(inside)
            what = said.get("property") or said.get("name") or said.get("itemprop") or name
            sheet.about.setdefault(what.lower(), said.get("content") or said.get("datetime") or said.get("href") or "")
        if name in _NEXT:
            before = next((kind for kind, _ in reversed(self.open) if kind in _NEXT[name] or kind in _HOLDS_MORE), "")
            self._pop(before if before in _NEXT[name] else "")
        if name not in _ALONE and not inside.endswith("/") and len(self.open) < 400:
            self.open.append((name, len(sheet.lines)))
            self.how_many[name] = self.how_many.get(name, 0) + 1
        return end + 1

    def _close(self, name: str, at: int) -> None:
        sheet = self.sheet
        if name == "a" and self.link and len(sheet.links) < 5000:
            href, line, begins = self.link
            words = " ".join(html.unescape(re.sub("<[^<>]*>", " ", self.text[begins:min(at, begins + 4000)])).split())
            sheet.links.append((words[:200], href, line))
            self.link = None
        self._pop(name)

    def _pop(self, name: str) -> None:
        """An element ends, and with it whatever nobody closed inside of it."""
        sheet = self.sheet
        while self.how_many.get(name):
            inner, first = self.open.pop()
            self.how_many[inner] -= 1
            end = len(sheet.lines) + any(map(str.strip, self.pending))
            if 2 <= end - first <= CARD:
                sheet.boxes.add((first, end))
            if inner == name:
                if name in ("h1", "h2", "h3") and len(sheet.lines) > first:
                    sheet.heads.append((first, sheet.lines[first][:300]))           # it is read again for each card below it, and may have a million letters
                break
