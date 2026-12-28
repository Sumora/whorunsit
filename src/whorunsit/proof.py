"""Nothing is believed that does not stand there. Name and job have to be on the page letter for letter and belong together, and it has
to be a job at this company, today.

`against` says what speaks against a claim, `prove` gives the person, `settle` decides between several who are called the chief.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property

from . import names, titles
from .passages import BY_LAW, Passage, is_of_others, person_in
from .words import WORD, find, fold, fold_with_places, listed

QUOTED = 160            # letters of the page that go into a proof

_LONG_AGO = re.compile(r"\b(?:1[89]\d\d|200\d)\b")
_MADE_IT = re.compile(r"\b(?:site|website|web-?design|design(?:ed)?|built|made|written|words|photos?|photography|illustrations?|branding|interview(?:ed)?) by:?\s*$|"
                      r"\b(?:web-?design|webagentur|umsetzung|realisi\w+|realisation|conception|gestaltung|programmierung|konzept|developp\w+|sviluppo|desarrollo|"
                      r"powered by|fotos?|photos?|bildnachweis\w*|credits?)\b[^|]{0,40}$")
_TIE = re.compile(r"\s*(,|\(|@|\b(?:of|at|bei|chez|hos|presso|bij|ved)\b|\s[-–—·•]|)\s*(?:(?:the|der|la)\s+)?")
_NO_COMPANY = frozenset("monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november "
                        "december i he she we they in on at the with for from and who our his her mr mrs ms dr prof".split())


@dataclass(frozen=True)
class Found:
    """Somebody the page names with a job here."""
    name: str
    job: str
    passage: Passage
    title: str = ""         # the whole title of which `job` may be a part
    rank: int = 0           # 1 for a chief executive ... as titles.leads has it; 0 for somebody who does not run the company
    words: str = ""         # what stands there


def prove(passage: Passage, name: str, job: str, ours: Sequence[str]) -> Found | None:
    """The person, when the passage really says it. `ours`: the names of the company."""
    claim = _Claim(passage, name, job, ours)
    if claim.against:
        return None
    job = titles.alone(claim.job)
    return Found(claim.person, job, passage, claim.title, claim.rank, quote(passage, claim.name, job))


def against(passage: Passage, name: str, job: str, ours: Sequence[str]) -> str:
    """What speaks against this claim. "" when the passage says it."""
    return _Claim(passage, name, job, ours).against


class _Claim:
    """This passage says that this person has this job."""

    def __init__(self, passage: Passage, name: str, job: str, ours: Sequence[str]) -> None:
        self.passage, self.ours, self.person = passage, ours, names.clean(name)
        self.text = " ".join(passage.text.split())
        self.plain, self._places = fold_with_places(self.text)
        self.name = self._as_written(" ".join(name.split()))
        self.said = fold(self.name)
        self.job = self._in_their_words(" ".join(job.split()))
        self.wanted = fold(self.job)

    @cached_property
    def against(self) -> str:
        if not self.person:
            return "no name of a person"
        if self.said not in self.plain:
            return "the name does not stand there"
        if not self.wanted or len(self.job) > 120 or not (self.wanted in self.plain or self.by_a_verb):
            return "the job does not stand there"
        if not _is_a_job(self.job):
            return "no job"
        if self.passage.who and WORD.findall(fold(self.person))[-1] not in WORD.findall(fold(self.passage.who)):
            return "the job of somebody else"       # the last name decides: a picture says "Ann Lee", the card "Annabel (Ann) M. Lee"
        if is_of_others(self.passage.head):
            return "stands under people of others"
        if self.by_a_verb:
            return "long ago" if _LONG_AGO.search(self.plain) else ""
        return self._apart() or self._not_here_today()

    # What stands there.

    def _as_written(self, name: str) -> str:
        """`Kenneth H. Lee` where the page has `Kenneth (Ken) H. Lee`."""
        words = name.split()
        if fold(name) in self.plain or len(words) < 2:
            return name
        there = re.search(rf"\b{re.escape(words[0])}\b.{{1,30}}?\b{re.escape(words[-1])}", self.text)
        return there[0] if there and names.clean(there[0]) == names.clean(name) else name

    def _in_their_words(self, job: str) -> str:
        """The job in the words of the page. A model likes to say "Inhaber" where the page has "Verantwortlich:"."""
        job = re.sub(re.escape(self.name), " ", job, flags=re.I).strip(" ,;:|-") or job
        job = next((part.strip() for part in job.split(" | ") if _is_a_job(part)), job)
        if self.passage.who and not _is_a_job(job) and job and fold(job) in self.plain.replace(self.said, " "):          # "Dipl.-Ing." stands before "Geschäftsführer"
            return next((line for line in self.passage.lines if line != self.passage.who and _is_a_job(line)), job)
        if self.passage.kind == "law" and fold(job) not in self.plain:
            end = self.plain.find(self.said)
            before = [hit for hit in find(self.plain[:max(0, end)], *BY_LAW, *titles.RUNS) if end - hit.end <= 150]
            return self._words(before[-1].start, before[-1].end) if before else job
        return job

    def _words(self, start: int, end: int) -> str:
        """The page's own letters between two places of the folded text."""
        start, end = max(0, start), min(len(self._places), end)
        return self.text[self._places[start]:self._places[end - 1] + 1] if start < end else ""

    @cached_property
    def by_a_verb(self) -> bool:
        """"The salon was founded by Ann Lee in 2016" calls her its founder."""
        return (self.wanted not in self.plain and any(post.rank == "founded" for post in titles.posts(self.job))
                and any(len(self.plain[hit.end:at].split()) <= 3 for at in _all(self.plain, self.said) for hit in find(self.plain[max(0, at - 120):at], "founded by")[-1:]))

    @cached_property
    def _nearest(self) -> tuple[int, int, int]:
        """Letters between name and job where they stand closest, and the places of both."""
        return min((max(at - job - len(self.wanted), job - at - len(self.said), 0), at, job)
                   for at in _all(self.plain, self.said) for job in _all(self.plain, self.wanted))

    # Do they belong together?

    def _apart(self) -> str:
        gap, at, job = self._nearest
        law, ends = self.passage.kind == "law", job + len(self.wanted)
        between = self._words(min(at + len(self.said), ends), max(at, job))
        in_a_row = job < at and not any(word[0].islower() and fold(word) not in listed("and") for word in between.split())      # "Geschäftsführer: Ann Lee, Bo Ray"
        in_a_list = job < at and (self.passage.everybody and job < len(self.passage.lines[0]) or re.match(r"\s?:", self.plain[ends:]) is not None)
        if in_a_list and any(titles.posts(part) and not names.names_in(part) for part in between.split(" | ")):
            return "the job of somebody else"
        if gap > (300 if in_a_list else 160 if in_a_row or law else 70):
            return "too far apart"
        if not (in_a_row or in_a_list or law) and any(names.is_known(one) and not names.same(one, self.person) for one in names.names_in(between)):
            return "somebody else stands between"
        if law and find(f"{self.wanted} {fold(between)}", "others on a legal page"):
            return "another kind of job"
        return "who made the page" if _MADE_IT.search(self.plain[max(0, at - 60):at]) else ""

    # Is it here, and today?

    @cached_property
    def title(self) -> str:
        """On a card the whole line the job stands in, without the name: a "CEO" may be part of "CEO, Globex". In a sentence what stands
        right before the job as well: "former CEO"."""
        if not self.passage.who:
            _, at, job = self._nearest if self.wanted in self.plain else (0, 0, 0)
            before = re.split(r"[,.;:!?|(]\s?|”|\"", self.plain[at + len(self.said) if at < job else 0:job])[-1]
            return " ".join([*before.split()[-3:], self.job]) if find(before, "former", "not yet", "deputy", "helps") else self.job
        line = next((line for line in self.passage.lines if self.wanted in fold(line)), self.job)
        before, there, behind = line.partition(self.name)
        if there:
            line = behind if self.wanted in fold(behind) else f"{before} | {behind}"
        for other in filter(names.is_known, names.names_in(line)):          # "Ann Lee CEO Bo Ray CTO"
            line = line.partition(other)[0]
        return line.strip(" ,;:|-–—")

    @cached_property
    def _by_law(self) -> frozenset[str]:
        """The words by which a legal page names who stands for the company. They are no title that could be one somewhere else."""
        return frozenset(hit.kind for hit in find(self.wanted, *BY_LAW)) if self.passage.kind == "law" else frozenset()

    def _not_here_today(self) -> str:
        if self._by_law:
            return ""
        posts = titles.posts(self.title, self.ours)
        if not posts:
            return "not today"
        if self.passage.who:
            after = self.passage.lines[self.passage.lines.index(self.passage.who) + 1:]
            under = next((below for above, below in zip(after, after[1:]) if self.wanted in fold(above)), "")
            if not titles.posts(under) and find(fold(under), "organisations", "legal forms") and _is_a_name(under) and self._is_another(under):
                return "at another company"         # "CEO", and under it "Globex Power Group"
        elif self._names_another():
            return "at another company"
        runs = [post for post in posts if post.rank in titles.RUNS]
        a_company = self.passage.kind != "law" or find(fold(self.title), "organisations", "legal forms", "at")
        if runs and a_company and not any(post.whole for post in posts):
            return "not the whole company, or another one"
        _, at, job = self._nearest
        around = self.plain[max(0, min(at, job) - 60):max(at + len(self.said), job + len(self.wanted)) + 60]
        return "long ago" if all(post.rank == "founded" for post in posts) and _LONG_AGO.search(around) else ""

    def _names_another(self) -> bool:
        """What stands right behind the job, or right before it, names another organisation: "CEO Globex", "Founder at Globex", "Globex CEO Dana Cole"."""
        _, _, job = self._nearest
        ends = job + len(self.wanted)
        behind = re.split(r"\s\|\s|[.!?;:](?:\s|$)|[“”\"]", self._words(ends, ends + 90))[0]
        tie = _TIE.match(behind)
        who = _capitals(behind[tie.end():].split()) if tie else ""
        if who and self._is_another(who):
            # "Ann Lee CEO Bo Ray CTO" is a row of people, and behind the second one stands his own job.
            return bool(tie and tie[1]) or not find(fold(behind.partition(who)[2])[:20], *titles.RUNS, *titles.OF_A_PART)
        before = re.split(r"[^\w\s&.'’-]|[.!?]\s", self._words(job - 60, job))[-1].split()
        who = " ".join(reversed(_capitals(before[:0:-1]).split()))          # the first word of a sentence has a capital anyway
        return bool(who) and self._is_another(re.sub("['’]s$", "", who))

    def _is_another(self, who: str) -> bool:
        words, mine = WORD.findall(fold(who)), [titles.slug(one) for one in self.ours]
        if not words or words[0] in _NO_COMPANY or words[0] in WORD.findall(self.said) or names.is_known(names.clean(who)):
            return False
        letters = titles.slug(who)
        if any(letters == one or min(len(letters), len(one)) >= 4 and (letters.startswith(one[:5]) or one.startswith(letters)) for one in mine):
            return False
        if set(words) & {word for one in self.ours for word in WORD.findall(fold(one)) if len(word) > 3}:
            return False
        return bool(find(fold(who), "organisations", "legal forms")) or not find(fold(who), "lands", "fields", *titles.RUNS, *titles.OF_A_PART, "beside a job")

    @cached_property
    def rank(self) -> int:
        """How surely they run the company, as `titles.leads` has it."""
        if self.by_a_verb:
            return titles.RUNS.index("founded") + 1
        rank = titles.leads(self.title, self.ours)
        if rank or self.passage.kind != "law":
            return rank
        said = next((hit.kind for hit in find(self.wanted, *BY_LAW, *titles.RUNS)), "")
        if said in titles.RUNS:
            return titles.RUNS.index(said) + 1          # "Geschäftsführung/Juristische Person"
        return 2 if said in BY_LAW[:2] and not re.search("publi|redac|utgivare", self.wanted) else len(titles.RUNS) + 1


def _is_a_name(line: str) -> bool:
    """"Globex Power Group" and "Bank of Globex", but not "Builds the software and the agent behind it"."""
    return all(not word[0].islower() or word in ("of", "and", "the", "for", "de", "der", "des", "du", "del", "di", "und", "et", "y", "e", "og", "och") for word in line.split())


def _capitals(words: Sequence[str]) -> str:
    """The words with capitals at the beginning of a row: "Globex Foods" of "Globex Foods says"."""
    row = []
    for word in words[:6]:
        if not (word[0].isupper() or word[0].isdigit() or row and word in ("&", "of", "and", "the")):
            break
        row.append(word.strip(" ,.()'’"))
        if word[-1] in ",.)":
            break
    return " ".join(row)


def _is_a_job(text: str) -> bool:
    return bool(titles.posts(text) or find(fold(text), *BY_LAW))


def _all(text: str, part: str) -> list[int]:
    out, at = [], text.find(part)
    while part and at >= 0 and len(out) < 8:
        out.append(at)
        at = text.find(part, at + 1)
    return out


# The words of the proof.

_ADDRESS = re.compile(r"[^\s,;|()]{1,64}(?:@|\s?[(\[{](?:at|ät|a|arroba|chiocciola)[)\]}]\s?| ?-(?:at|ät)- ?| @ (?=[\w-]+\.\w))[^\s,;|()]{1,64}(?:\s?[(\[{](?:dot|punkt|punto|point)[)\]}]\s?\w{2,20}){0,3}|"
                      r"\b\w[\w.-]{0,40} at [\w-]{1,40} dot \w{2,20}\b", re.I)
_NUMBER = re.compile(r"(?:\b(?:tel|telefon|phone|mobile?|mobil|fax|handy|cell|[tmf])\b\.?\s?:?\s{0,3})?(?:\+|\(|\b)\(?\d(?:[\s()/.\-–]{0,3}\d){6,16}\b", re.I)
_BORN = re.compile(r"\(?\b(?:born|geboren|geb\.|née? le|nacid[oa]|nat[oa] il|ur\.)[^,;|)]{0,40}\)?|\*\s?(?:\d{1,2}\.\s?\d{1,2}\.\s?)?(?:19|20)\d\d\b|\((?:19[3-9]\d|200\d)\)", re.I)
_YEARS = re.compile(r"\s*(?:19|20)\d\d\D{1,3}(?:19|20)\d\d\s*")


def without_contacts(text: str) -> str:
    """The text without e-mail addresses, phone numbers and birthdays. Years stay: `2012 - 2019`."""
    text = _BORN.sub(" ", _ADDRESS.sub(" ", text))
    text = _NUMBER.sub(lambda number: number[0] if _YEARS.fullmatch(number[0].lstrip("(")) else " ", text)
    return re.sub(r"([,;])(?:\s*[,;])+", r"\1", re.sub(r"\s+([,;)]|\.(?!\.))", r"\1", " ".join(text.split()))).strip(" ,;:|-–—/")


#: What a line may go on to say that is nobody's business: a life outside of the company.
_PRIVATE = re.compile(r"\b(?:married|widow(?:er|ed)?|divorced|single|mother|father|mum|mom|dad|husband|wife|children|kids|church|parish|ill(?:ness)?|cancer|disabled|gay|lesbian|jewish|muslim|christian|catholic|"
                      r"verheiratet|verwitwet|witwer?|geschieden|ledig|mutter|vater|kinder|kirche|krank\w*|mariee?|veuve?|divorcee?|mere|pere|enfants|casad[oa]|viud[oa]|vedov[oa]|sposat[oa]|madre|padre|hijos|figli|krebs|pregnant|schwanger|buddhist|hindu)\b")
_BEFORE_IT = re.compile(r"[,;|(•·/:+&]|\s[-–—]\s|[.!?]\s|\b(?:and|und|et|y|e|og|och|en|with|mit|avec|con|has|hat|is|ist)\b")


def _spot(plain: str, what: str) -> int:
    """Where this stands as words of its own: "VD" in "Avdelning 3: Ann Lee, VD". Or in another word, or -1."""
    there = re.search(rf"(?<![^\W_]){re.escape(what)}(?![^\W_])", plain)
    return there.start() if there else plain.find(what)


def without_private(line: str, whats: Sequence[str]) -> str:
    """The line up to where it leaves the job: "Inhaberin: Ann Lee, Rosenweg 12" ends with her name. `whats`, folded, are the name and the job, and stay in any case."""
    plain, places = fold_with_places(line)
    last = max((_spot(plain, what) + len(what) for what in whats if what and what in plain), default=0)
    tail = plain[last:]
    there = _private_in(tail)
    ends = max((sign.start() for sign in _BEFORE_IT.finditer(tail[:there.start()])), default=0) if there else 0
    if there and last + ends:
        line = line[:places[last + ends]].rstrip()
    spots = sorted((at, at + len(what)) for what in whats if what for at in [_spot(plain, what)] if at >= 0)
    if len(spots) == 2 and spots[0][1] < spots[1][0] and _private_in(plain[spots[0][1]:spots[1][0]]):             # "Ann Lee, Rosenweg 12, 12345 Musterstadt, Inhaberin"
        line = f"{line[:places[spots[0][1] - 1] + 1]} ... {line[places[spots[1][0]]:]}"
    if spots and whats[0] and plain[spots[0][0]:].startswith(whats[0]) and _private_in(plain[:spots[0][0]]):
        line = f"... {line[places[spots[0][0]]:]}"
    return line


_ALSO_NAMES = re.compile(r"\b(?:marie|christian|gay)\b")          # "Geschäftsführer: Marie Cole, Ann Lee"


def _private_in(plain: str) -> re.Match[str] | None:
    """The first word of a private life in a folded text, or the first number that is no year."""
    plain = _ALSO_NAMES.sub(lambda name: "x" * len(name[0]), plain)
    return min(filter(None, (_PRIVATE.search(plain), re.search(r"(?<!\d)(?<!§)(?<!§ )(?!(?:19|20)\d\d(?!\d))\d", plain))), key=lambda one: one.start(), default=None)


def quote(passage: Passage, name: str, job: str) -> str:
    """At most about 160 letters of the page that hold name and job. Lines are parted by " / ", as in a printed quotation."""
    lines, whats = [" ".join(line.split()) for line in passage.lines], (fold(" ".join(name.split())), fold(" ".join(job.split())))
    rows = [next((row for row, line in enumerate(lines) if what in fold(line)), -1) for what in whats]
    if -1 in rows:
        rows = [max(rows)] * 2
    room = QUOTED // len(set(rows))
    parts = [window(without_private(lines[row], whats), [what for what, there in zip(whats, rows) if there == row], room) for row in sorted(set(rows))]
    return without_contacts((" / " if abs(rows[0] - rows[1]) <= 1 else " / ... / ").join(parts))


def window(line: str, whats: Sequence[str], room: int) -> str:
    """As much of a long line as there is room for, around these words and cut at whole ones."""
    if len(line) <= room:
        return line
    plain, places = fold_with_places(line)
    spots = [(places[at], places[at + len(what) - 1] + 1) for what in whats for at in [plain.find(what)] if at >= 0] or [(0, 0)]
    first, last = min(spot[0] for spot in spots), max(spot[1] for spot in spots)
    more = max(0, room - (last - first)) // 2
    begin = line.find(" ", first - more, first) + 1 if first > more else 0
    end = line.rfind(" ", last, last + more) if last + more < len(line) else len(line)
    begin, end = begin or (first if first > more else 0), end if end >= 0 else last
    return ("... " if begin else "") + line[begin:end].strip() + (" ..." if end < len(line) else "")


# Several chiefs.

def settle(people: Sequence[Found], passages: Sequence[Passage], ours: Sequence[str]) -> tuple[list[Found], list[Found]]:
    """A company has one chief executive, but the website of a group shows those of its daughters as well, and an old page the one before. The one whose
    card names this very company is ours, or the only one whose title names nothing else. Where that tells nothing nobody can tell: then they are the second value, in
    the order of the pages, and the first one holds only people of lower rank, none of whom is the chief."""
    chiefs: list[tuple[int, Found]] = []
    mine = [letters for one in ours for letters in [titles.slug(one)] if len(letters) >= 3]
    for passage in passages:
        name = person_in(passage.who) if passage.who else ""
        one = next((prove(passage, name, line, ours) for line in passage.lines if name and is_the_chief(line)), None)
        if one and one.rank and not any(names.same(name, other.name) for _, other in chiefs):
            beside = [titles.slug(part) for part in passage.lines if part != passage.who]
            chiefs.append((3 if set(beside) & set(mine) else 2 if any(own in part for own in mine for part in beside) else 0 if on_a_board(passage) else 1, one))
    chiefs += [(1, one) for one in people if one.rank and is_the_chief(one.job) and not any(names.same(one.name, other.name) for _, other in chiefs)]
    if len(chiefs) < 2:
        return list(people), []
    best = [one for rank, one in chiefs if rank == max(rank for rank, _ in chiefs)]
    rest = [one for one in people if not is_the_chief(one.job)]
    return ([*best, *rest], []) if len(best) == 1 else (rest, best)


#: Under such a heading people stand with the job they have elsewhere: "Andrea Lee, President and CEO", and that is another company's.
_A_BOARD = re.compile(r"\b(?:board of directors|supervisory board|advisory board|board members|(?:our|the) board|aufsichtsrat|verwaltungsrat|beirat|conseil d.administration|conseil de surveillance|consejo de administracion|"
                      r"consiglio di amministrazione|raad van (?:commissarissen|toezicht)|styret|styrelsen?|bestyrelsen?|rada nadzorcza|dozorci rada)\b|^\W*board\W*$")


def on_a_board(passage: Passage) -> bool:
    return bool(_A_BOARD.search(fold(passage.head)))


def is_the_chief(title: str) -> bool:
    """A post of which a company has one: "CEO", "daglig leder". Managing directors may be many, and co-chiefs two."""
    return any(hit.kind == "only one of them" for hit in find(fold(title), "only one of them", "former", "deputy", "helps", "heads")) and not re.search(r"\bco[- ]", fold(title))
