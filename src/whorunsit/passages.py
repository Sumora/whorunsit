"""Which lines of a page say who leads the company, and whose job it is.

A page is long and a question to a model costs money, so only the lines around a word for a job are looked at, one passage for each person. On a team page names
and jobs stand in lines of their own, and "Ann Lee | CEO | Bo Ray" has two names around one job. The page itself knows whose it is: the smallest box around the job
that holds one name is the card of that person.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache

from . import names, titles
from .lines import CARD, Sheet
from .words import WORD, Hit, find, fold, fold_with_places, listed

MOST_TEXT = 2_200               # letters of one question
MOST_PASSAGES = 16
BY_LAW = ("by law", "by law, on a legal page only", "answers for the site", "answers for the site, in English")      # how a legal page names who stands for the company
LONGEST = 330                   # letters of one passage
LONG_LINE = 160                 # a longer one is a paragraph
NEAR = 3                        # lines between a name and its job, where there is no box

_TOP = (*titles.RUNS[:-1], "founded by", "by law")
_JOBS = (*_TOP, "chairs", *titles.OF_A_PART, "deputy", "helps")
_SURE = ("runs", "managing", "presides", "owns", "by law")          # words for whoever runs it today; a founder may have left
_ENDS = re.compile(r"\s*(?:$|[,&|/()]|(?:and|und|et|y|og|och|e|i)\b)")
_CONTACT = re.compile(r"@|\d{3}|\bwww\.|://|\b[\w-]+\.(?:com|net|org|eu|[a-z]{2})\b(?!\.)")          # "ann@acme.se" is no company with the legal form SE
_SINCE = re.compile(r"\b(?:since|seit|depuis|desde|dal|sinds|sedan|siden|od|from) (?:19|20)\d\d\b", re.I)
_PLACES = frozenset("studio studios agence agentur agency praxis arztpraxis kanzlei cabinet clinic hospital hotel restaurant center centre school church pharmacy museum institut institute academy".split())
_AN_OFFICE = re.compile(r"(?:agence|studio|cabinet|clinic|centre|center) (?:de|d'|di|in|of|a) ?\w+")         # "Agence de Lyon", where two of a crew of five work; "Studio legale Globex" is a house of its own
_OFFICES = frozenset("studio studios agence agentur agency praxis arztpraxis kanzlei cabinet clinic".split())
_STARS = re.compile(r"[★☆⭐✭✩✮\s]{3,}(?:\d[.,]?\d?(?: ?/ ?5)?)?")            # over a customer who speaks
_AT_A_HOUSE = re.compile(r"\s+(?:@|at|bei|chez|hos|presso|bij|ved)\s*[^\W_]", re.I)
_FOR_WHOM = re.compile(r"(?:for|fur|pour|para|voor|dla|per (?:i|gli|le|la|chi)) \w")
_A_BADGE = re.compile(r"\b(?:rated|ratings?|reviews?|google|trustpilot|bewertungen|kundenbewertungen|avis|resenas|recensioni|beoordelingen)\b")         # "Rated excellent", "120 reviews on Google"
_OUR_PARTNERS = frozenset(("our partners", "unsere partner", "nos partenaires", "nuestros socios", "i nostri partner", "onze partners", "vara partners", "vare partnere", "vores partnere", "nasi partnerzy"))
_SIGNED = re.compile(r"\b(?:geschaftsfuhrung|geschaftsleitung|direction|directie|direzione|direccion|management)\W*$")
_A_SCHOOL = re.compile(r"\b(?:university|college|business school|universitat|hochschule)\b")
#: "Founded by", "founded in 2019 by", "founded as a one-man firm in Leeds by". Whoever owns it runs it as well.
FOUNDED_BY = re.compile(r"\b(?:(?:co-?)?founded(?: [^.;:|()]{0,60}?)?|(?:wholly |100% |still )?owned) by (?:(?:the|its|our|two|three) )?(?:founders? )?|\bgegründet(?: [^.;:|()]{0,40}?)? von |\bfondée?(?: [^.;:|()]{0,40}?)? par |"
                        r"\bfundad[oa](?: [^.;:|()]{0,40}?)? por |\bfondat[oa](?: [^.;:|()]{0,40}?)? da |\bopgericht(?: [^.;:|()]{0,40}?)? door |\bgrun(?:dat|dlagt|nlagt)(?: [^.;:|()]{0,40}?)? a[vf] ", re.I)
#: A sentence that goes on about whoever stands above: "She is", "He's", "Ann is".
_GOES_ON = re.compile(r"(?:^|(?<=[.!?”\"] ))([^\W\d_][\w-]{0,20})(?:['’]s| is| ist| est| es| è| é| jest| är| er)\s+(?=(?:the|our|an?|one of|der|die|unsere?|eine?r?|le|la|une?|el|il|o|uno|una|founder|co-?founder|ceo)\b)", re.I)
_PRONOUNS = frozenset("she he they sie er elle il ella el lei lui hon han hun ela ele ona on".split())
_A_LABEL = ("testimonial", "customer", "client", "review", "customer story", "customer review", "case study", "kundenstimme", "kunde", "temoignage", "testimonio", "testimonianza")
_LEGAL_HEADS = ("impressum", "imprint", "legal notice", "site notice", "mentions legales", "aviso legal", "note legali", "anbieterkennzeichnung", "colofon")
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
    under_a_firm: bool = False      # the heading is the name of a company, "Globex Polska Sp. z o.o.", and no line of the card above
    at: int = 0                     # the line of the page
    schools: bool = False           # the page shows of several people where they studied
    whole: str = ""                 # the paragraph out of which a sentence was cut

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
    of_others = (length <= 6 and find(plain, "people of others", "daughters in a heading")) or (length <= 4 and find(plain, "partners in a heading"))
    return bool(of_others) and not find(plain, "our own people")


#: Under such a heading people stand with the job they have elsewhere: "Andrea Lee, President and CEO", and that is another company's.
_A_BOARD = re.compile(r"\b(?:board of directors|supervisory board|advisory board|board members|(?:our|the) board|aufsichtsrat|verwaltungsrat|beirat|conseil d.administration|conseil de surveillance|consejo de administracion|"
                      r"consiglio di amministrazione|raad van (?:commissarissen|toezicht)|styret|styrelsen?|bestyrelsen?|rada nadzorcza|dozorci rada)\b|^\W*board\W*$")


def is_a_board(head: str) -> bool:
    return bool(_A_BOARD.search(fold(head)))


def _is_a_heading(text: str) -> bool:
    """And not the name of the person below it. "Rada Nadzorcza" and "Zarząd Acme" have the shape of a name as well; and "Tim" is the Croatian word for a team."""
    plain = fold(text)
    ours = [hit for hit in find(plain, "our own people") if not names.listed_first(plain[hit.start:hit.end])]
    if is_a_board(text) or ours and ours[0].start == 0:
        return True
    person = person_in(text)
    if person and person != " ".join(text.split()) or any(map(names.is_known, names.names_in(text))):
        return False                        # "Ann Lee, partner"
    return bool(ours) or not person or is_of_others(text)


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
        return names.clean(before) or (beside if names.is_known(beside) and behind.lstrip(" ,:–—-").startswith(beside) else somebody(before))         # "Our founder and CEO Ann Lee says"
    if jobs:
        behind = line[places[jobs[-1].end - 1] + 1:]
        name = names.clean(behind)
        return "" if re.match(r"\s*[,|/&(-]", behind) or jobs[-1].about == "en" and re.match(r"\s*[–—]", behind) and not names.is_known(name) else name             # "Founder and CEO – Globex Biologics"
    if re.search(r"\d", line):
        return ""
    plainly = next((hit for hit in find(plain, *_JOBS) if hit.kind == "directs" and hit.start <= 2), None)
    if plainly and names.is_known(names.clean(line[places[plainly.end - 1] + 1:])):
        return names.clean(line[places[plainly.end - 1] + 1:])          # "Director Ann Lee"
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


#: A link with one of these names opens a page and is nobody's title.
_A_PAGE = ("page team", "page order", "page about", "partners in a heading")


def _menu(sheet: Sheet) -> set[int]:
    """The lines of the menus: "About", "Visiting Oslo", "Partners", "CEO & Director's Message", one link after the other and hardly a name among them. Where a crew stands as links, half of the lines are names. A menu
    ends at a heading, and whoever stands there with a name we know is somebody all the same."""
    heads = {at for at, _ in sheet.heads}
    links = sorted({at for words, address, at in sheet.links if at < len(sheet.lines) and sheet.lines[at] == words and len(words) <= 45 and not _CONTACT.search(words) and not address.lower().startswith(("tel:", "mailto:"))})
    found = {at for at in links if any(fold(sheet.lines[at]) in listed(kind) for kind in _A_PAGE)}
    row: list[int] = []
    for at in [*links, len(sheet.lines) + 9]:
        if row and (at - row[-1] > 3 or any(one in heads or len(sheet.lines[one]) > 45 for one in range(row[-1] + 1, min(at + 1, len(sheet.lines))))):
            nobody = [one for one in range(row[0], row[-1] + 1) if not names.is_known(person_in(sheet.lines[one]))]
            if len(row) >= 5 and len(row) >= .6 * (row[-1] + 1 - row[0]) and len(nobody) >= .8 * (row[-1] + 1 - row[0]):
                found.update(nobody)
            row = []
        row.append(at)
    return found


class _Page:
    def __init__(self, url: str, kind: str, sheet: Sheet, ours: Sequence[str], want: titles.Wanted | None) -> None:
        self.url, self.kind, self.sheet, self.lines, self.ours, self.want = url, kind, sheet, sheet.lines, ours, want
        self.cards, self.heads = _Cards(sheet), dict(sheet.heads)
        self.legal = self._legal_part() if kind in ("about", "home", "contact") else range(0)
        self.menu = self.cards.menu
        self.several = sum(bool(names.clean(line)) for line in self.lines if 5 <= len(line) <= 40 and names.is_known(line)) >= 2
        self.schools = sum(len(line) <= 60 and _A_SCHOOL.search(fold(line)) is not None and any(map(self.cards.person, range(max(0, at - 3), at))) for at, line in enumerate(self.lines[:1000])) > 1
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
            if person == at and (FOUNDED_BY.search(line) or not titles.is_nothing_else(line.replace(self.cards.person(at), " "))) or person < 0 and somebody(line):
                self._add((line,), at, how, sentence=True)          # no card but a sentence: "founded by Ann Lee in 2016"
            elif person >= 0 and abs(at - person) <= CARD:
                theirs.setdefault(person, []).append(at)
        for person, jobs in theirs.items():
            self._add(self._card(person, jobs[:3]), person, min(self.jobs[job] for job in jobs[:3]), who=self.lines[person])
        if any(one.who and one.score[0] < 2 for one in self.passages):
            # The cards have said it: what the text of the same page adds are the posts people had before.
            self.passages = [replace(one, how=one.how + 3) if one.sentence else one for one in self.passages]
        self.passages += blocks

    def _legal_part(self) -> range:
        """The lines under a heading "Impressum" or "Legal notice" on a page about something else: small companies have one page for everything. It ends where the next heading of its size would, after 40 lines at most."""
        for at, text in sorted(self.sheet.heads):
            plain = fold(text)
            if len(plain) <= 50 and any(plain == one or plain.startswith((f"{one} ", f"{one}:", f"{one},")) for one in _LEGAL_HEADS):
                return range(at + 1, min(len(self.lines), at + 41))
        return range(0)

    def _add(self, lines: tuple[str, ...], at: int, how: int, **more: object) -> None:
        self.passages.append(self._passage(lines, at, how, **more))

    def _passage(self, lines: tuple[str, ...], at: int, how: int, **more: object) -> Passage:
        kept, letters = [], 0
        for line in lines:
            if kept and letters + len(line) > LONGEST:
                break
            kept.append(line[:LONGEST])
            letters += len(line) + 3
        if more.get("who") and more["who"] not in kept:
            kept.append(str(more["who"]))       # a long letter from the chief, signed at its foot
        head = self._head_over(at)
        return Passage(self.url, "law" if at in self.legal else self.kind, tuple(kept), head, others=self._is_praised(at) or is_of_others(head), among_others=self.several, how=how, at=at, schools=self.schools, under_a_firm=self._is_under_a_firm(at, head), **more)       # type: ignore[arg-type]

    def _look_at(self, at: int, line: str) -> list[Passage]:
        plain, places = fold_with_places(line[:4000])
        hits = _top_hits(plain)
        a_paragraph = len(line) > LONG_LINE or len(line.split()) > 14
        law = (self.kind == "law" or at in self.legal) and not a_paragraph and (hits or find(plain, "publisher", *BY_LAW))
        a_title = not a_paragraph and len(line) <= 90 and (self.kind == "team" or self.want or bool(titles.by_another_name(line)))
        if not hits and not law and at not in self.menu and (there := FOUNDED_BY.search(line[:4000])):         # "Acme was founded as a one-woman firm in 2019 by Ann Lee"
            self._add((_around(line, there.start(), there.end()),), at, 1, sentence=True, whole=line[:2000])
        if not (hits or law or a_title) or self._are_initials(at) or at in self.menu:
            return []
        if fold(line) in _OUR_PARTNERS:
            return []                       # nor is that the title of somebody
        if hits and self.kind != "law" and at not in self.legal and len(line) <= 60 and _FOR_WHOM.match(plain) and not person_in(line) and not (_SIGNED.search(plain) and names.is_known(self.cards.person(at + 1))):
            return []                       # "For Owners" is a page for those who have bought something; "Für die Geschäftsführung", and below it her name, is how a welcome is signed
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
                    row = next((row for row in (at - 1, at - 2) if self.cards.person(row) and len(self.lines[row]) <= 60), -1)
                    goes_on = next((there for there in _GOES_ON.finditer(text) if fold(there[1]) in _PRONOUNS or row >= 0 and fold(there[1]) == fold(self.cards.person(row).split()[0])), None) if row >= 0 else None
                    if goes_on:                 # "Ann Lee", and below it "Ann is one of the founders of Acme", or "... She's the founder and CEO of Acme."
                        self._add((self.lines[row], text[goes_on.start(1):]), at, how, sentence=True, whole=line[:2000])
                    elif somebody(text):
                        self._add((text,), at, how, sentence=True, whole=line[:2000])
        elif law:
            ends = next((row for row in range(at + 1, min(len(self.lines), at + 6)) if self._begins_something_else(row) or self._is_a_quotation(row)), min(len(self.lines), at + 6))
            return self._block(at, range(max(0, at - 1), ends), how)
        elif hits and _names_everybody(plain, hits) and self.cards.heads_a_list(at):
            ends = next(filter(self._begins_something_else, range(at + 1, min(len(self.lines), at + 12))), min(len(self.lines), at + 12))
            return self._block(at, range(at, ends), how, everybody=True)
        elif hits and at in self.heads and is_of_many(line) and not self.cards.person(at) and not self.cards.person(at - 1):
            return []                       # "Acme's Founders", and below it everybody has a title of their own
        elif hits and self.cards.is_a_department(at):
            return []                       # "Geschäftsführung", and below it everybody has a job of their own
        elif hits or titles.by_another_name(line) or {post.rank for post in titles.posts(line)} & {"chief", "leads", "heads", "directs", "shares"}:
            self.jobs[at] = how
        return []

    def _begins_something_else(self, row: int) -> bool:
        return row in self.heads and _is_a_heading(self.heads[row])

    def _block(self, at: int, rows: range, how: int, **more: object) -> list[Passage]:
        if not any(self.cards.person(row) or somebody(self.lines[row]) for row in rows):
            return []
        text = tuple(self.lines[row] if len(self.lines[row]) <= 130 else self.lines[row][:60] + " ..." for row in rows)
        return [self._passage(text, rows[0], how, **more)]

    def _card(self, person: int, jobs: list[int]) -> tuple[str, ...]:
        first, last, name = min(person, *jobs), max(person, *jobs), self.cards.person(person)
        others = {row for row in range(first, last + 1) if row not in jobs and (row in self.jobs or self.cards.person(row) and not names.same(self.cards.person(row), name))}
        rows = [row for row in range(first, last + 1) if row == person or row in jobs or len(self.lines[row]) <= 60 and row not in others]       # nobody's card holds the job of somebody else
        under = self.lines[last + 1] if last >= person and last + 1 < len(self.lines) else ""
        if 0 < len(under) <= 60 and not _CONTACT.search(_SINCE.sub("", under) if not re.search(r"[,(–-]\s*$", _SINCE.split(under)[0]) else under) and not self._is_shared(under, last + 1) and not names.is_known(self.cards.person(last + 1)) and not self.cards.begins_a_part(last + 1) and (find(fold(under), "organisations", "legal forms") or titles.slug(under) in map(titles.slug, self.ours)):
            rows.append(last + 1)           # whose chief: the site of a group shows those of its daughters as well
        return tuple(self._in_full(row, name, first, last) if row in jobs and row != person else self.lines[row] for row in rows)

    def _in_full(self, job: int, name: str, first: int, last: int) -> str:
        """The title as the text of the picture has it, right above the card or below: "Ann Lee, Founder & CTO at Globex", where the card has "Founder & CTO" and "Globex" in two lines. Not where
        everybody has it, or the title of the page: so we are called ourselves."""
        for row in (first - 1, last + 1, first - 2, last + 2):
            said, _, behind = (self.lines[row] if 0 <= row < len(self.lines) else "").partition(self.lines[job])
            there = _AT_A_HOUSE.match(behind) if len(behind) <= 60 and name in said else None
            house = behind[there.end() - 1:] if there else ""
            is_ours = sum(line.endswith(behind) for line in self.lines[:2000]) > 1 or titles.slug(house) in titles.slug(" ".join(self.sheet.about.get(what, "")[:200] for what in ("title", "og:site_name")))
            if house and house in self.lines[last + 1:last + 4] and not is_ours:
                return self.lines[job] + behind
        return self.lines[job]

    def _is_shared(self, under: str, row: int) -> bool:
        """"Agence de Lyon" below two people is where they work, when it is the word for a place and most of the page's people have it. A slider shows two of one customer, and a board two of one fund."""
        house = self._words_for_a_house(under)
        if not house or not house <= _PLACES:
            return False
        is_of_ours = self.kind == "team" or bool(find(fold(self._head_over(row)), "our own people"))
        if is_of_ours and house <= _OFFICES and len(under.split()) <= 3:           # "Kanzlei München" below two and "Kanzlei Köln" below three: whoever has two offices shows for each who works there
            alike = sum(len(line) <= 60 and self._words_for_a_house(line) == house and any(map(self.cards.person, range(max(0, at - 3), at))) for at, line in enumerate(self.lines[:400]))
            if alike >= 3 and alike + 1 >= sum(names.is_known(self.cards.person(at)) for at in range(min(len(self.lines), 400))):
                return True
        if self.lines.count(under) < 2:
            return False
        there = [at for at, line in enumerate(self.lines) if line == under][:20] if self.lines.count(under) > 1 and not names.is_a_firm(under) else []
        theirs = {name for at in there for name in [next((self.cards.person(row) for row in range(at - 1, max(-1, at - 4), -1) if self.cards.person(row)), "")] if name}
        crew = {self.cards.person(row) for row in range(min(len(self.lines), 400)) if names.is_known(self.cards.person(row))}
        return len(theirs) > 1 and (2 * len(theirs) > len(crew) or is_of_ours and _AN_OFFICE.fullmatch(fold(under)) is not None)

    def _words_for_a_house(self, line: str) -> set[str]:
        plain = fold(line)
        return {word for hit in find(plain, "organisations", "legal forms") for word in plain[hit.start:hit.end].split()}

    def _head_over(self, line: int) -> str:
        """The heading these lines stand under. One far above says nothing: the parts behind it may have none of their own."""
        if not any(line - CARD <= at <= line for at, _ in self.sheet.heads):
            return ""
        return next((text for at, text in reversed(self.sheet.heads) if at <= line and _is_a_heading(text)), "")

    def _is_under_a_firm(self, line: int, head: str) -> bool:
        """"Globex Polska Sp. z o.o.", and below it the people of that daughter."""
        at = next((at for at, text in reversed(self.sheet.heads) if at <= line and text == head), 0) if names.is_a_firm(head) else 0
        return at > 0 and self.cards.begins_a_part(at)

    def _is_praised(self, at: int) -> bool:
        """A sentence in quotation marks, or one beside stars: somebody speaks, and under it stands who."""
        rows = range(max(0, at - 3), at + 1)
        if any(row < len(self.lines) and row not in self.heads and fold(self.lines[row]) in _A_LABEL and self.lines.count(self.lines[row]) > 1 for row in range(at + 1, at + 4)):
            return True                         # "Ann Lee, CEO", "Globex", and below each of them "Testimonial"
        return any(map(self._is_a_quotation, rows)) or any(_STARS.fullmatch(self.lines[row]) and self._are_for_us(row, at) for row in rows) or any(self._is_a_small_heading(row) and not any(map(self.cards.person, range(row + 1, at))) for row in rows[:-1])

    def _is_a_small_heading(self, at: int) -> bool:
        """"What our clients say", "Unsere Partner", set smaller than h3, two lines above the name at most."""
        line = self.lines[at]
        if at in self.heads or at in self.menu or not 8 <= len(line) <= 45 or len(line.split()) < 2 or self.cards.person(at):
            return False
        return fold(line) in _OUR_PARTNERS or fold(line).strip(" :?!.") in listed("people of others") or bool(_SAYS.search(fold(line))) and not titles.posts(line)

    def _are_for_us(self, stars: int, name: int) -> bool:
        """Stars of a customer: "★★★★★", "Excellent service", "Bo Ray". Three or four of them are those of a hotel, and so are five under its name; those under the job of a stylist are his, and
        behind a heading begins something else, unless it is the title of what the customer writes."""
        above, line = self.lines[stars - 1] if stars else "", self.lines[stars]
        if re.fullmatch(r"\s*(?:★\s*){3,4}", line) or stars - 1 in self.heads and (find(fold(above), "organisations") or any(len(titles.slug(own)) > 2 and titles.slug(own) in titles.slug(above) for own in self.ours)):
            return False
        if any(row in self.heads and (row == name - 1 or find(fold(self.lines[row]), "our own people")) for row in range(stars + 1, name)):
            return False
        if any(_A_BADGE.search(fold(self.lines[row])) for row in range(stars + 1, name)):
            return False
        whose = self.cards.whose(stars)
        if whose >= 0:
            return names.same(self.cards.person(whose), self.cards.person(name))
        return stars + 1 < name or not any(map(self.cards.person, range(max(0, stars - 2), stars)))

    def _is_a_quotation(self, at: int) -> bool:
        line = self.lines[at]
        return len(line) >= 26 and (line[0] in "\"“„«‘" or line[-1] in "\"”“»")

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


def _is_a_page(line: str) -> bool:
    """"Contact" and "Impressum" begin a footer or a menu; "Inhaber" may be the name of a page and is a title."""
    return not find(fold(line), *titles.RUNS) and any(fold(line) in listed(kind) for kind in ("page contact", "page about", "page team", "page law", "page news", "page order"))


#: "Front of house" and "Empfang im Haus" are what somebody does.
_TO_YOU = re.compile(r"\b(?:we|us|our|your?|wir|uns|unser[emnrs]?|ihr[emnrs]?|sie|nous|vous|notre|votre|vos|nos|tou(?:s|t|te|tes)|noi|nostr[aeio]|vostr[aeio]|tutt[aeio]|nosotr[ao]s|nuestr[ao]s?|sus?|wij|ons|onze|jullie|uw|vi|oss|var|vara|vores|dere|jer|nas|nasi|nasz[ae]?)\b")


def _is_an_opening(line: str) -> bool:
    """"Your contacts", "Wir sind für Sie da", "Toute l'équipe": what may stand between a heading and the first name, and is nobody's job."""
    plain = fold(line)
    return not titles.posts(line) and bool(find(plain, "our own people") or _TO_YOU.search(plain))


#: One word for one and for several, or for the whole of them.
_OF_ALL = re.compile(r"(?:^|\W)(?:inhaber|geschaftsfuhrer|grunder|eigentumer|geschaftsfuhrung|geschaftsleitung|leitung|direction|directie|direzione|direccion|management)\W*$")


def is_of_many(line: str) -> bool:
    """"Our founders", "Geschäftsführer:". Not "Direktorius", "Valdes loceklis" and "Tulajdonos": in Lithuania, Latvia and Hungary the title of one person ends in s as well."""
    if re.search(r":\s*$", line):
        return True
    plain = fold(line)
    return re.search(r"s\b(?: team)?\W*$", line) is not None and any(plain[hit.start:hit.end - cut] in listed(kind) for hit in (_top_hits(plain) or find(plain, *titles.RUNS))[-1:] for cut in (1, 2) if plain[hit.end - cut:hit.end] in ("s", "es") for kind in titles.RUNS)


def _names_everybody(plain: str, hits: list[Hit]) -> bool:
    """Nothing but the job itself: "Meet our founders", "Geschäftsführung"."""
    rest = plain
    for hit in reversed(hits):
        rest = rest[:hit.start] + rest[hit.end:]
    return all(word in listed("small words") or word in ("meet", "team") for word in WORD.findall(rest)) and not any(hit.kind == "by law" for hit in hits)


_LIKE_A_NAME = re.compile(r"[^\W\d_a-z][\w'’.-]+(?: [^\W\d_][\w'’.-]+){1,3}")


class _Cards:
    """Whose job is it? Where a page has no boxes, its other cards tell whether names stand above their jobs or below."""

    def __init__(self, sheet: Sheet) -> None:
        self.lines, self._people, self.menu = sheet.lines, {}, _menu(sheet)
        self._heads = {line for line, _ in sheet.heads}
        self._boxes: dict[int, list[tuple[int, int]]] = {}
        for first, end in sorted(sheet.boxes, key=lambda box: box[1] - box[0]):
            for line in range(first, min(end, len(self.lines))):
                self._boxes.setdefault(line, []).append((first, min(end, len(self.lines))))

    def person(self, line: int) -> str:
        if line not in self._people:
            text = self.lines[line] if 0 <= line < len(self.lines) else ""
            is_nobody = line in self.menu or len(text) <= 60 and (names.is_a_firm(text) or is_a_board(text) and not find(fold(text), *titles.RUNS))         # "Globex Sp. z o.o.", "Rada Nadzorcza"
            self._people[line] = "" if is_nobody else person_in(text)
        return self._people[line]

    def _people_in(self, rows: Iterable[int]) -> list[int]:
        """The lines that name somebody. Where one first name is known, "Learn Cooking" beside it is nobody."""
        some = [row for row in rows if self.person(row)]
        return [row for row in some if names.is_known(self.person(row))] or some

    def whose(self, line: int) -> int:
        """The line with the one name of the card around this one, or -1."""
        return self._in_a_box(line)[1]

    def heads_a_list(self, line: int) -> bool:
        """Under this line stand names and no other job: "Our founders", "Geschäftsführer:". In German the word for one of them is the word for all, so a
        single name under it is only its own card."""
        surely = is_of_many(self.lines[line]) or line in self._heads
        boxed, card = self._in_a_box(line)
        ends = any(first < line and end == line + 1 for first, end in self._boxes.get(line, ()))           # the last line of a card is no heading: "Ann & Bo Lee", and under it "Owners"
        hers = line - 1 in self._heads and self.person(line - 1)          # a name set as a heading, and right under it "CEO"
        if ends or hers or (boxed and card >= 0) or (not surely and any(map(self.person, range(line - NEAR, line)))):
            return False
        people = 0
        if not surely and len("".join(self.lines[line + 1:line + 2])) > 90 and self._is_a_name_we_cannot_read(line - 1):
            return False                        # "Gerente", and below it what he says about his work: that is the end of his card
        for row in range(line + 1, min(len(self.lines), line + 9)):
            if self._has_a_job(row) or people and row in self._heads and not self.person(row):
                break
            if self.person(row):
                people += 1
                if self.is_a_department(line) and self._is_a_label(row + 1) and not _is_a_page(self.lines[row + 1]) and not find(fold(self.lines[row + 1]), "beside a job", "behind a name", "before a name"):
                    return False            # "Bo Ray", and below it "Einkauf": a job that we do not know
        return people >= 2 or (people == 1 and surely)

    def _has_a_job(self, row: int) -> bool:
        """"CFO", "Assistant", or a name with a job behind it."""
        text = self.lines[row].replace(self.person(row), " ") if self.person(row) else self.lines[row]
        return len(text) <= 90 and bool(titles.posts(text) or not self.person(row) and find(fold(text), "helps"))

    def is_a_department(self, line: int) -> bool:
        """A heading that is nothing but the word for several people, "Geschäftsführung", "Direction". Not "Vorsitzende der Geschäftsleitung", nor "Our founders", who are founders all of them."""
        plain = fold(self.lines[line])
        hits = _top_hits(plain) if line in self._heads else []
        return bool(hits) and all(hit.kind != "founded" and plain[hit.start:hit.end] in listed("our own people") for hit in hits) and _names_everybody(plain, hits) and not (line - 1 in self._heads and self.person(line - 1))

    def begins_a_part(self, line: int) -> bool:
        """This line is a heading over what follows, and not the last line of the card above it: "Bo Ray", "Managing Director", "Globex Ltd". Where no box tells, the page has such a line for each of its people."""
        if line not in self._heads:
            return False
        if any(first < line < end and self.person(first) for first, end in self._boxes.get(line, ()) if end - first <= 6):
            return False                        # in one small box with the name above
        if any(end == line and any(map(self.person, range(first, end))) for first, end in self._boxes.get(line - 1, ())):
            return True                         # the card above has ended
        return not self.person(line - 1) and not find(fold(self.lines[line - 1]), *_JOBS) or self._has_few_firms

    @cached_property
    def _has_few_firms(self) -> bool:
        """Hardly half as many headings are firms as there are people."""
        firms = sum(names.is_a_firm(self.lines[head]) for head in self._heads if head < len(self.lines))
        return 2 * firms <= sum(bool(self.person(row)) for row in range(min(len(self.lines), 400)))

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
            elif card and self._has_a_heading(card, line) and any(first <= rows[0] < end and not first <= line < end for first, end in self._boxes.get(rows[0], ())):
                return True, -1             # "Dona Webb", "Owner", and beside it "Kim Fox", "Accounts": we do not know Dona for a name, and Kim has a card
            elif all(names.same(self.person(rows[0]), self.person(row)) for row in rows[1:]):
                return True, min(rows, key=lambda row: len(self.person(row).split()))       # of "Acme Portrait Ann Lee" and "Ann Lee" the plain one
            else:
                return False, -1
        return False, -1

    def _has_a_heading(self, card: tuple[int, int], line: int) -> bool:
        """One with the shape of a name that we do not know: two to four words with capitals, and none that a page has over its parts."""
        rows = [row for row in range(*card) if row in self._heads and row != line and _LIKE_A_NAME.fullmatch(self.lines[row])]
        return any(not _is_a_page(self.lines[row]) and not _TO_YOU.search(fold(self.lines[row])) and not find(fold(self.lines[row]), "our own people", "people of others", "organisations", "legal forms", "fields", "other fields", "parts", *titles.OF_A_PART) and not (fold(self.lines[row]).split()[0] in listed("starts no name") and names.listed_first(self.lines[row].split()[-1])) and not _names_everybody(
            fold(self.lines[row]), _top_hits(fold(self.lines[row]))) for row in rows)

    def _in_the_row_above(self, job: int) -> int:
        """A table, or two columns of a page builder, with all names in one box and all jobs in the next: the third job is that of the third name, also where a telephone number stands below each of
        them. -1 where it is not built like that, -2 where one of the jobs is missing: then nobody can tell whose this one is."""
        found = -1
        for first, end in self._boxes.get(job, ()):             # the smallest first: a cell with two lines, and then its row
            above = next((box for box in self._boxes.get(first - 1, ()) if box[1] == first and self._are_several(*box)), None) if first else None
            cells = self._cells(first, end) if above else []
            strangers = [self.person(row) for row in range(first, end) if self.person(row)]
            if not above or any(map(names.is_known, strangers)) or strangers and (len(cells) < 3 or len(cells) != above[1] - above[0]):         # "Front Desk" has the shape of a name
                continue
            at = next(at for at, (begins, ends) in enumerate(cells) if begins <= job < ends)
            is_of_all = is_of_many(self.lines[job]) or _OF_ALL.search(fold(self.lines[job])) is not None          # "Ann Lee", "Bo Ray", and below them "Owners", "Tel. 1", "info@acme.com": that is both of them
            found = above[0] + at if len(cells) == above[1] - above[0] else found if found >= 0 or is_of_all else -2
        return found

    def _are_several(self, first: int, end: int) -> bool:
        """Nothing but the names of two people or more, and not one twice, as below her picture."""
        people = [self.person(row) for row in range(first, end)]
        return all(people) and any(map(names.is_known, people)) and not any(names.surely_same(people[0], other) for other in people[1:])

    def _cells(self, first: int, end: int) -> list[tuple[int, int]]:
        """What stands side by side in this box: single lines, and the boxes in it."""
        cells, row = [], first
        while row < end:
            size = max((ends for begins, ends in self._boxes.get(row, ()) if begins == row and ends <= end and (begins, ends) != (first, end)), default=row + 1)
            cells.append((row, size))
            row = size
        return cells

    def _are_near(self, job: int, name: int) -> bool:
        """Below a job stands at most one line that we do not know before the name comes, and no heading. "Owner", "People", "Access", "Ann Lee" is the head of a table and one of its rows."""
        between = range(job + 1, name)
        return sum(map(self._is_a_label, between)) < 2 and not any(row in self._heads and not self.person(row) for row in between)

    def _has_a_card(self, name: int, job: int) -> bool:
        """The box around this name and a job of theirs has ended before the next job begins."""
        return any(first <= name < end <= job and any(titles.posts(self.lines[row]) for row in range(first, end) if row != name) for first, end in self._boxes.get(name, ()) if end - first <= 6)

    def _is_a_label(self, row: int) -> bool:
        """A few words that name nobody and are no heading: they may be a job that we do not know."""
        return 0 <= row < len(self.lines) and row not in self._heads and row not in self.menu and 2 < len(self.lines[row]) <= 40 and not self.person(row) and not re.search(r"\d|@", self.lines[row])

    def _shape_around(self, job: int) -> str:
        """The lines from the heading above a job to the next heading or the footer, P for a person and L for a label: "PLPLPL" has the names above their jobs, "LPLPLP" below, where they begin
        right under a heading (#): without one the first label may be the title of the page. Numbers and addresses are left out."""
        def kind(row: int) -> str:
            line = self.lines[row]
            if self.person(row):
                return "P"
            if row in self._heads:
                return "#"
            if row in self.menu or len(line) > 60 or row != job and (_is_a_page(line) or row - 1 in self._heads and _is_an_opening(line)):
                return "."
            return "-" if re.search(r"\d|@", line) else "L"

        before = re.match(r"[PL-]*#?", "".join(map(kind, range(job, max(-1, job - 60), -1))))[0][::-1]
        behind = re.match(r"[PL-]*", "".join(map(kind, range(job + 1, min(len(self.lines), job + 60)))))[0]
        return f"{before}{behind}".replace("-", "")

    def _begins_another(self, job: int, row: int) -> bool:
        """This job is that of somebody whose name we cannot read. The name stands above it, and below it a text about that person; or it stands below it, and then comes the title of a deputy:
        "Prezes Zarządu", "dr n. hum. X", "Wiceprezes Zarządu", "Bo Ray"."""
        between = self.lines[job + 1:max(job + 1, min(row, job + 13))]
        a_new_card = row in self._heads or self._is_a_label(row + 1)
        return a_new_card and self._is_a_name_we_cannot_read(job - 1) and any(len(line) > 90 for line in between) or self._is_a_name_we_cannot_read(job + 1) and any(len(line) <= 60 and find(fold(line), "deputy") for line in between[1:])

    def _is_of_a_first_name(self, job: int, row: int) -> bool:
        """"Ann", "Founder & CEO", and next to her "Bo Ray", "Designer", who has a title of his own. Not "Ann Lee", "Austin", "Founder & CEO", nor "Ann", "Owner", "Ann Lee is a potter"."""
        first, hers = self.lines[job - 1] if job else "", self.lines[row + 1] if row + 1 < len(self.lines) and row + 1 != job else ""
        if not hers or re.fullmatch(r"[^\W\d_a-z][\w'’-]{1,15}(?: [^\W\d_]\.?)?", first) is None or not names.listed_first(first.split()[0]) or self.person(row).startswith(first.split()[0]):
            return False
        return self._has_a_job(row + 1) or len(hers) <= 60 and bool(find(fold(hers), "beside a job", "fields", "other fields"))

    def _is_a_name_we_cannot_read(self, row: int) -> bool:
        return self._is_a_label(row) and self.lines[row][:1].isalpha() and not titles.posts(self.lines[row]) and not find(fold(self.lines[row]), "deputy", "helps", "our own people") and not _is_a_page(self.lines[row])

    def owners(self, jobs: Sequence[int]) -> dict[int, int]:
        """The line of the name for the line of each job, as far as the page tells."""
        found: dict[int, int] = {}
        left = []
        for job in jobs:
            boxed, row = self._in_a_box(job, jobs)
            smallest = next(iter(self._boxes.get(job, ())), (0, 0))
            row = row if (smallest[0] <= row < smallest[1] or self._are_near(job, row)) and not self._begins_another(job, row) else -1          # "Owner", "Physiotherapist", "Lecturer", "Ann Lee" in one box is her card
            above = self._in_the_row_above(job)
            if self.person(job):
                found[job] = job
            elif above >= 0:
                found[job] = above
            elif row >= 0:
                found[job] = row
            elif not boxed and above > -2:
                left.append(job)
        above, below = sum(row < job for job, row in found.items()), sum(row > job for job, row in found.items())
        up = {job: next((row for row in self._people_in(range(job - 1, max(-1, job - NEAR - 1), -1)) if not self._has_a_card(row, job) and not self._is_of_a_first_name(job, row)), None) for job in left}
        down = {job: next((row for row in self._people_in(range(job + 1, min(len(self.lines), job + NEAR + 1))) if self._are_near(job, row) and not self._begins_another(job, row) and not self._is_of_a_first_name(job, row)), None) for job in left}
        if above == below and left:         # the first of a row has a name above it, or the last one has one below
            voters = [job for job in left if job not in self._heads] or left           # "Management & Staff" over the crew is nobody's title
            above = sum(up[job] is not None and down[job] is None for job in voters) + (up[voters[0]] is not None)
            below = sum(down[job] is not None and up[job] is None for job in voters) + (up[voters[0]] is None)
            first_name, last_name = up[voters[0]], down[voters[-1]]
            shape = self._shape_around(voters[0])
            if re.fullmatch("#?(?:PL+){2,}", shape):
                above, below = 1, 0
            elif re.fullmatch("#(?:LP){3,}", shape):
                above, below = 0, 1
            elif first_name is not None and last_name is not None and last_name not in found and self._is_a_label(first_name - 1) and not self._is_a_label(last_name + 1):
                above, below = 0, 1         # "Your contact | Kim Fox | Managing Director | Ann Lee": a word stands above the first name and none below the last one
                if len(left) == 1 and not titles.posts(self.lines[first_name - 1]):
                    return found            # or "Contact us | Ann Lee | Managing Director | Bo Ray": nobody can tell. But "Sales Manager | Bo Ray | CEO | Ann Lee" has the jobs above
        first, second = (up, down) if above >= below else (down, up)
        for job in left:
            row = first[job]
            if row is None and (above == 0 or below == 0 or len(left) == 1) and second[job] not in found.values():
                row = second[job]
            if row is not None:
                found[job] = row
        for job in left:                    # "Owners & Staff" over the crew is no second title of the first one below
            if job in self._heads and any(other != job and row == found.get(job) for other, row in found.items()):
                del found[job]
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
