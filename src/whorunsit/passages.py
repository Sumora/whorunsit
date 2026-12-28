"""Which lines of a page say who leads the company, and whose job it is.

A page is long and a question to a model costs money, so only the lines around a word for a job are looked at, one passage for each person. On a team page names
and jobs stand in lines of their own, and "Ann Lee | CEO | Bo Ray" has two names around one job. The page itself knows whose it is: the smallest box around the job
that holds one name is the card of that person.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from functools import lru_cache

from . import names, titles
from .lines import CARD, Sheet
from .words import WORD, Hit, find, fold, fold_with_places, listed

MOST_TEXT = 2_200               # letters of one question
MOST_PASSAGES = 16
BY_LAW = ("by law", "by law, on a legal page only", "answers for the site")      # how a legal page names who stands for the company
LONGEST = 330                   # letters of one passage
LONG_LINE = 160                 # a longer one is a paragraph
NEAR = 3                        # lines between a name and its job, where there is no box

_TOP = (*titles.RUNS[:-1], "founded by", "by law")
_JOBS = (*_TOP, "chairs", *titles.OF_A_PART, "deputy", "helps")
_SURE = ("runs", "managing", "presides", "owns", "by law")          # words for whoever runs it today; a founder may have left
_ENDS = re.compile(r"\s*(?:$|[,&|/()]|(?:and|und|et|y|og|och|e|i)\b)")
_SAYS = re.compile(r"\bwhat .{2,30} (?:say|think)|\b(?:success|customer) stor(?:y|ies)")


@dataclass(frozen=True)
class Passage:
    """A few lines of one page around a job."""
    url: str
    kind: str                       # team, law, about, home, contact, news
    lines: tuple[str, ...]
    head: str = ""                  # the heading they stand under
    who: str = ""                   # the line with the name, when the page itself shows whose job it is
    everybody: bool = False         # "Our founders", and under it their names
    others: bool = False            # they stand under a heading for people of others, or under praise
    among_others: bool = False      # the page shows several people, so whoever stands there like them is one as well
    how: int = 0                    # how telling: 0 names whom we look for, 1 perhaps, 2 heads of parts, more is less
    sentence: bool = False          # no card, a line of text
    at: int = 0                     # the line of the page

    @property
    def text(self) -> str:
        return " | ".join(self.lines)

    @property
    def score(self) -> tuple[int, int, bool, int]:
        """The smallest is the most telling."""
        order = ("team", "law", "about", "home", "contact")
        return self.how + 3 * self.others, order.index(self.kind) if self.kind in order else len(order), self.sentence, self.at


def is_of_others(head: str) -> bool:
    """A heading under which stand people of others ("What our customers say", "Investors"), or people who have gone."""
    plain = fold(head)
    if _SAYS.search(plain) or any(hit.kind != "our own people" for hit in find(plain, "never ours", "people who have gone", "our own people")):
        return True
    length = len(plain.split())                 # a longer one is a slogan: "We bring growers and their customers together"
    of_others = (length <= 6 and find(plain, "people of others")) or (length <= 4 and find(plain, "partners in a heading"))
    return bool(of_others) and not find(plain, "our own people")


@lru_cache(maxsize=16384)
def person_in(line: str) -> str:
    """The person a line of a card names. "Ann Lee", "Ann Lee, PhD", "Ann Lee, CEO" and "CEO Ann Lee" name her, "Founder & CEO, Globex" names nobody."""
    if not 3 <= len(line) <= LONG_LINE:
        return ""
    plain, places = fold_with_places(line)
    jobs = _top_hits(plain)
    if jobs and jobs[0].start > 2:
        before, behind = line[:places[jobs[0].start]].strip(" ,;:|-–—("), line[places[jobs[-1].end - 1] + 1:].strip()
        beside = next(iter(names.names_in(behind)), "")
        return names.clean(before) or (beside if names.is_known(beside) and behind.startswith(beside) else somebody(before))         # "Our founder and CEO Ann Lee says"
    if jobs:
        behind = line[places[jobs[-1].end - 1] + 1:]
        return "" if re.match(r"\s*[,|/&(-]", behind) else names.clean(behind)
    if re.search(r"\d", line):
        return ""
    others = [hit for hit in find(plain, *_JOBS, "fields", "beside a job", "small words") if hit.start > 2]
    return (names.clean(line) or names.clean(re.split(r"\s*[|(:]\s*|,\s+|\s[-–—·•]\s", line)[0])
            or (names.clean(line[:places[others[0].start]]) if others else ""))         # "Ann Lee Senior Data Scientist"


@lru_cache(maxsize=16384)
def somebody(text: str) -> str:
    """The first person a piece of text names."""
    return names.clean(text) or next(iter(names.names_in(text)), "")


def passages(url: str, kind: str, sheet: Sheet, ours: Sequence[str] = (), want: titles.Wanted | None = None) -> list[Passage]:
    """The lines of one page that may say who leads the company, or who holds the job `want`. `ours`: the names of the company."""
    return _Page(url, kind, sheet, ours, want).passages


def _top_hits(plain: str) -> list[Hit]:
    """The words for whoever runs a company. "Director" is one only where the title ends with it."""
    return [hit for hit in find(plain, *_JOBS) if hit.kind in _TOP and (hit.kind != "directs" or _ENDS.match(plain, hit.end))]


class _Page:
    def __init__(self, url: str, kind: str, sheet: Sheet, ours: Sequence[str], want: titles.Wanted | None) -> None:
        self.url, self.kind, self.sheet, self.lines, self.ours, self.want = url, kind, sheet, sheet.lines, ours, want
        self.cards = _Cards(sheet)
        self.several = sum(bool(names.clean(line)) for line in self.lines if 5 <= len(line) <= 40 and names.is_known(line)) >= 2
        self.jobs: dict[int, int] = {}              # the line of a job, and how telling it is
        self.passages: list[Passage] = []
        blocks: list[Passage] = []                  # a legal page, or a heading that is the job of everybody under it
        for at, line in enumerate(self.lines):
            if max(len(self.passages), len(blocks)) >= 40 or len(self.jobs) >= 200:
                break
            blocks += self._look_at(at, line)
        owners = self.cards.owners(sorted(self.jobs))
        theirs: dict[int, list[int]] = {}
        for at, how in self.jobs.items():
            line, person = self.lines[at], owners.get(at, -1)
            if person == at and not titles.is_nothing_else(line.replace(self.cards.person(at), " ")) or person < 0 and somebody(line):
                self._add((line,), at, how, sentence=True)          # no card but a sentence: "founded by Ann Lee in 2016"
            elif person >= 0 and abs(at - person) <= CARD:
                theirs.setdefault(person, []).append(at)
        for person, jobs in theirs.items():
            self._add(self._card(person, jobs[:3]), person, min(self.jobs[job] for job in jobs[:3]), who=self.lines[person])
        if any(one.who and one.score[0] < 2 for one in self.passages):
            # The cards have said it: what the text of the same page adds are the posts people had before.
            self.passages = [replace(one, how=one.how + 3) if one.sentence else one for one in self.passages]
        self.passages += blocks

    def _add(self, lines: tuple[str, ...], at: int, how: int, **more: object) -> None:
        self.passages.append(self._passage(lines, at, how, **more))

    def _passage(self, lines: tuple[str, ...], at: int, how: int, **more: object) -> Passage:
        kept, letters = [], 0
        for line in lines:
            if kept and letters + len(line) > LONGEST:
                break
            kept.append(line[:LONGEST])
            letters += len(line) + 3
        head = self._head_over(at)
        return Passage(self.url, self.kind, tuple(kept), head, others=self._is_praised(at) or is_of_others(head), among_others=self.several, how=how, at=at, **more)       # type: ignore[arg-type]

    def _look_at(self, at: int, line: str) -> list[Passage]:
        plain, places = fold_with_places(line[:4000])
        hits = _top_hits(plain)
        a_paragraph = len(line) > LONG_LINE or len(line.split()) > 14
        law = self.kind == "law" and not a_paragraph and (hits or find(plain, *BY_LAW))
        a_title = not a_paragraph and len(line) <= 90 and (self.kind == "team" or self.want)
        if not (hits or law or a_title) or self._are_initials(at):
            return []
        if self.want:
            how = 0 if titles.holds(line, self.want, self.ours) else 1 if hits and self.want.top else 2
        else:
            how = 0 if any(hit.kind in _SURE for hit in hits) else 1 if hits or law else 2
        if a_paragraph:
            before = -400
            for hit in hits[:12]:
                if places[hit.start] - before > 200:
                    before = places[hit.start]
                    text = _around(line, before, places[hit.end - 1] + 1)
                    if somebody(text):
                        self._add((text,), at, how, sentence=True)
        elif law:
            return self._block(at, range(max(0, at - 1), min(len(self.lines), at + 6)), how)
        elif hits and _names_everybody(plain, hits) and self.cards.heads_a_list(at):
            return self._block(at, range(at, min(len(self.lines), at + 12)), how, everybody=True)
        elif hits or {post.rank for post in titles.posts(line)} & {"chief", "leads", "heads", "directs", "shares"}:
            self.jobs[at] = how
        return []

    def _block(self, at: int, rows: range, how: int, **more: object) -> list[Passage]:
        if not any(self.cards.person(row) or somebody(self.lines[row]) for row in rows):
            return []
        text = tuple(self.lines[row] if len(self.lines[row]) <= 130 else self.lines[row][:60] + " ..." for row in rows)
        return [self._passage(text, rows[0], how, **more)]

    def _card(self, person: int, jobs: list[int]) -> tuple[str, ...]:
        first, last, name = min(person, *jobs), max(person, *jobs), self.cards.person(person)
        others = {row for row in range(first, last + 1) if row not in jobs and (row in self.jobs or self.cards.person(row) and not names.same(self.cards.person(row), name))}
        rows = [row for row in range(first, last + 1) if row == person or row in jobs or len(self.lines[row]) <= 60 and row not in others]       # nobody's card holds the job of somebody else
        under = self.lines[last + 1] if last > person and last + 1 < len(self.lines) else ""
        if 0 < len(under) <= 60 and (find(fold(under), "organisations", "legal forms") or titles.slug(under) in map(titles.slug, self.ours)):
            rows.append(last + 1)           # whose chief: the site of a group shows those of its daughters as well
        return tuple(self.lines[row] for row in rows)

    def _head_over(self, line: int) -> str:
        """The heading these lines stand under. One far above says nothing: the parts behind it may have none of their own."""
        if not any(line - CARD <= at <= line for at, _ in self.sheet.heads):
            return ""
        return next((text for at, text in reversed(self.sheet.heads) if at <= line and not person_in(text) and not any(map(names.is_known, names.names_in(text)))), "")

    def _is_praised(self, at: int) -> bool:
        """A sentence in quotation marks: somebody speaks, and under it stands who."""
        return any(len(line) >= 26 and (line[0] in "\"“„«‘" or line[-1] in "\"”“»") for line in self.lines[max(0, at - 3):at + 1])

    def _are_initials(self, at: int) -> bool:
        """In the place of a picture: "VD" beside Vera Dahl is no "verkställande direktör"."""
        if not re.fullmatch(r"[^\W\d_]{2,3}", self.lines[at]) or not self.lines[at].isupper():
            return False
        beside = [name.split() for name in map(person_in, self.lines[max(0, at - 2):at + 3]) if name]
        return any(self.lines[at] in ("".join(word[0] for word in name), name[0][0] + name[-1][0]) for name in beside)


def _around(line: str, start: int, end: int) -> str:
    """The words around a job in a long paragraph, cut at whole words."""
    first, last = max(0, start - 150), min(len(line), end + 150)
    first = line.find(" ", first) + 1 if first else 0
    last = line.rfind(" ", 0, last) if last < len(line) else last
    return line[first:last if last > end else len(line)].strip()


def _names_everybody(plain: str, hits: list[Hit]) -> bool:
    """Nothing but the job itself: "Meet our founders", "Geschäftsführung"."""
    rest = plain
    for hit in reversed(hits):
        rest = rest[:hit.start] + rest[hit.end:]
    return all(word in listed("small words") or word in ("meet", "team") for word in WORD.findall(rest)) and not any(hit.kind == "by law" for hit in hits)


class _Cards:
    """Whose job is it? Where a page has no boxes, its other cards tell whether names stand above their jobs or below."""

    def __init__(self, sheet: Sheet) -> None:
        self.lines, self._people = sheet.lines, {}
        self._heads = {line for line, _ in sheet.heads}
        self._boxes: dict[int, list[tuple[int, int]]] = {}
        for first, end in sorted(sheet.boxes, key=lambda box: box[1] - box[0]):
            for line in range(first, min(end, len(self.lines))):
                self._boxes.setdefault(line, []).append((first, min(end, len(self.lines))))

    def person(self, line: int) -> str:
        if line not in self._people:
            self._people[line] = person_in(self.lines[line]) if 0 <= line < len(self.lines) else ""
        return self._people[line]

    def _people_in(self, rows: Iterable[int]) -> list[int]:
        """The lines that name somebody. Where one first name is known, "Learn Cooking" beside it is nobody."""
        some = [row for row in rows if self.person(row)]
        return [row for row in some if names.is_known(self.person(row))] or some

    def heads_a_list(self, line: int) -> bool:
        """Under this line stand names and no other job: "Our founders", "Geschäftsführer:". In German the word for one of them is the word for all, so a
        single name under it is only its own card."""
        surely = re.search(r"s\b(?: team)?\W*$|:\s*$", self.lines[line]) is not None or line in self._heads
        boxed, card = self._in_a_box(line)
        ends = any(first < line and end == line + 1 for first, end in self._boxes.get(line, ()))           # the last line of a card is no heading: "Ann & Bo Lee", and under it "Owners"
        if ends or (boxed and card >= 0) or (not surely and any(map(self.person, range(line - NEAR, line)))):
            return False
        people = 0
        for row in range(line + 1, min(len(self.lines), line + 9)):
            if self.person(row):
                people += 1
            elif len(self.lines[row]) <= 90 and (titles.posts(self.lines[row]) or find(fold(self.lines[row]), "helps")):
                break
        return people >= 2 or (people == 1 and surely)

    def _in_a_box(self, line: int, jobs: Sequence[int] = ()) -> tuple[bool, int]:
        """Is there a card around this line, and in which line stands its one name? -1 when it holds several, or one we cannot read: then the name in
        the next card is not theirs."""
        card = None
        for first, end in self._boxes.get(line, ()):
            rows = self._people_in(row for row in range(first, end) if row != line)
            if not rows:
                bare = end - first == 2 and any(re.search(r"\d|@", self.lines[row]) for row in range(first, end) if row != line)          # "Managing Director | Tel. 0201 47110": her name stands outside
                card = (first, end) if end - first >= 2 and not bare else card
            elif card and any(first <= job < end and not card[0] <= job < card[1] for job in jobs):
                return True, -1
            elif all(names.same(self.person(rows[0]), self.person(row)) for row in rows[1:]):
                return True, min(rows, key=lambda row: len(self.person(row).split()))       # of "Acme Portrait Ann Lee" and "Ann Lee" the plain one
            else:
                return False, -1
        return False, -1

    def _is_a_label(self, row: int) -> bool:
        """A few words that name nobody and are no heading: they may be a job that we do not know."""
        return 0 <= row < len(self.lines) and row not in self._heads and 2 < len(self.lines[row]) <= 40 and not self.person(row) and not re.search(r"\d|@", self.lines[row])

    def owners(self, jobs: Sequence[int]) -> dict[int, int]:
        """The line of the name for the line of each job, as far as the page tells."""
        found: dict[int, int] = {}
        left = []
        for job in jobs:
            boxed, row = self._in_a_box(job, jobs)
            if self.person(job):
                found[job] = job
            elif row >= 0:
                found[job] = row
            elif not boxed:
                left.append(job)
        above, below = sum(row < job for job, row in found.items()), sum(row > job for job, row in found.items())
        up = {job: next(iter(self._people_in(range(job - 1, max(-1, job - NEAR - 1), -1))), None) for job in left}
        down = {job: next(iter(self._people_in(range(job + 1, min(len(self.lines), job + NEAR + 1)))), None) for job in left}
        if above == below and left:         # the first of a row has a name above it, or the last one has one below
            above = sum(up[job] is not None and down[job] is None for job in left) + (up[left[0]] is not None)
            below = sum(down[job] is not None and up[job] is None for job in left) + (up[left[0]] is None)
            first_name, last_name = up[left[0]], down[left[-1]]
            if first_name is not None and last_name is not None and self._is_a_label(first_name - 1) and not self._is_a_label(last_name + 1):
                above, below = 0, 1         # "Your contact | Kim Fox | Managing Director | Ann Lee": a word stands above the first name and none below the last one
                if len(left) == 1:
                    return found            # or "Contact us | Ann Lee | Managing Director | Bo Ray": nobody can tell
        first, second = (up, down) if above >= below else (down, up)
        for job in left:
            row = first[job]
            if row is None and (above == 0 or below == 0 or len(left) == 1) and second[job] not in found.values():
                row = second[job]
            if row is not None:
                found[job] = row
        return found


def names_somebody(found: Iterable[Passage]) -> bool:
    """Some passage has whom we look for: then their own news need not be read."""
    return any(one.score[0] == 0 for one in found)


def best(found: Iterable[Passage], room: int = MOST_TEXT) -> list[Passage]:
    """The most telling passages that fit into one question. What stands in every footer counts once."""
    chosen: list[Passage] = []
    seen: list[set[str]] = []
    people: set[str] = set()
    for one in sorted(found, key=lambda one: one.score):
        words, there = set(WORD.findall(one.text.lower())), set(names.names_in(one.text))
        repeated = any(len(words & old) >= 0.8 * min(len(words), len(old)) for old in seen)
        if words and not repeated and not (one.score[0] == 2 and there <= people) and len(one.text) <= room and len(chosen) < MOST_PASSAGES:
            chosen.append(one)
            seen.append(words)
            people |= there
            room -= len(one.text)
    return chosen
