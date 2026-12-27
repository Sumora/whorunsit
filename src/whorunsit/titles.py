"""What a job title says: the posts somebody holds here today, and whether each is one for the whole company.

    posts("Founder & CEO")                  founded and runs, both for the whole company
    posts("CEO, Globex", ["Acme"])          runs, but not Acme
    posts("Former CEO"), posts("PA to the CEO"), posts("Deputy CEO")        nothing

One rule keeps the wrong people out: a title has to be understood to its last word. A word we do not know may be the name of another
company, or of the part of this one that somebody leads.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from datetime import date
from functools import lru_cache
from typing import NamedTuple

from .words import WORD, Hit, find, fold, fold_with_places, listed

#: How somebody comes to run a company, the one who decides first at the head. The last two are the top of a small firm and one of many in
#: a large one: a plain "Director", a "Partner".
RUNS = ("runs", "managing", "presides", "founded", "owns", "directs", "shares")
#: And how somebody comes to lead a part of one: CFO, senior vice president, head or vice president, manager.
OF_A_PART = ("chief of", "leads", "heads", "manager")
_RANKS = (*RUNS, "chairs", "chief", *OF_A_PART)
_HEIGHT = {"chief": 5, "runs": 5, "managing": 5, "presides": 5, "leads": 4, "heads": 3, "directs": 2, "manager": 1}
_STATES = ("former", "not yet", "deputy", "helps")
_KINDS = (*RUNS, "chairs", *OF_A_PART, *_STATES, "interim", "fields", "lands", "legal forms", "at", "and", "small words", "other fields", "parts",
          "beside a job", "organisations")


class Post(NamedTuple):
    """One post out of a title."""
    rank: str                               # one of _RANKS
    fields: frozenset[str] = frozenset()    # sales, finance ...
    whole: bool = True                      # all of it, and at this company


def slug(name: str) -> str:
    """A company's name for comparison: `Acme Robotics GmbH` -> `acmerobotics`"""
    words = WORD.findall(fold(name))
    while size := next((size for size in (4, 3, 2, 1) if len(words) > size and " ".join(words[-size:]) in listed("legal forms")), 0):
        del words[-size:]
    return "".join(words)


# What is over.

_YEAR = r"(?:19|20)\d\d"
_FROM_TO = re.compile(rf"\b({_YEAR})\s?(?:-|to|bis|until|a|al|til|till|tot|do)\s?(?:[^\W\d_]{{3,9}}\.? |\d\d?[./])?({_YEAR}|\d\d)\b")
_UNTIL = re.compile(r"\b(?:until|till|til|bis|hasta|jusqu'(?:en|a|au)|fino al?|tot|ate|do) (?:the )?(?:end of )?(\d\d?)?(?:st|nd|rd|th)?"
                    rf"[./ ]{{0,2}}(?:([^\W\d_]{{3,9}})\.?|(\d\d?)[./])? ?({_YEAR})\b")
_MONTHS = ("jan|ene|gen", "feb|fev", "mar|mrt|maa", "apr|abr|avr", "mai|may|mag|maj|mei", "jun|juin|giu", "jul|juil|lug", "aug|aou|ago",
           "sep|set", "okt|oct|out|ott", "nov", "dez|dec|dic|des")


def passed(plain: str) -> list[tuple[int, int]]:
    """Where a folded text gives an end that lies behind us: `2012-2019`, `until 31 March 2025`."""
    today, places = date.today(), []
    for years in _FROM_TO.finditer(plain):
        end = years[2] if len(years[2]) == 4 else years[1][:2] + years[2]
        if int(years[1]) <= int(end) < today.year:
            places.append(years.span())
    for until in _UNTIL.finditer(plain):
        day, word, number, year = until.groups()
        month = next((at for at, short in enumerate(_MONTHS, 1) if re.match(short, word or "")), int(number or 12))
        if (int(year), month, int(day or 31)) < (today.year, today.month, today.day):
            places.append(until.span())
    return places


# Reading.

_CHIEF = re.compile(r"\bchief (?!executive\b|of\b)([a-z][a-z&,/ -]{0,60}?) officer\b")
_WEBSITE = re.compile(r"\b[\w-]{2,}\.(?:com|org|net|io|ai|co|app|dev|[a-z]{2})\b")
_CUT = re.compile(r"([(\[{])|[,;:|)\]}•·…→>\n]|\s-|-\s|\.\s")
_TOWN = re.compile(r"\s*(?:,|\s[-–—]|\()\s*[A-Z][\w .'-]{2,25},\s*[A-Z]{2}\b\)?")            # "CEO, Springfield, IL"
_OF_SOME_OTHER = re.compile(r"\b(?:of|at) (?:a|an|several|multiple|two|three|various)\b|"
                            r"\ban? (?:[\w-]+ ){0,4}(?:company|start-?up|firm|agency|studio|shop|brand|business)\b")


def _hits(title: str, ours: Sequence[str]) -> tuple[str, list[Hit]]:
    """The title in plain letters, and its words by kind: "ours" is our own name, "?" and "??" a word nobody knows, small or with a capital."""
    plain, places = fold_with_places(title)
    plain = re.sub(r"(?<=\b[a-z])&(?=[a-z]\b)", " ", plain)         # R&D
    known = {hit.start: hit for hit in find(plain, *_KINDS)}
    known |= {chief.start(): Hit("chief", *chief.span(), chief[1]) for chief in _CHIEF.finditer(plain)}
    known |= {site.start(): Hit("??", *site.span()) for site in _WEBSITE.finditer(plain)}
    known |= {start: Hit("former", start, end) for start, end in passed(plain)}
    hits: list[Hit] = []
    words = list(WORD.finditer(plain))
    for at, word in enumerate(words):
        start, end = word.span()
        if hits and start < hits[-1].end or word[0].isdigit() and start not in known:
            continue
        there = known.get(start)
        name = _our_name(words[at:at + 6], ours, there is not None)
        after_ours = hits and hits[-1].kind == "ours" and plain[hits[-1].end:start] == " " and title[places[start]].isupper()
        if name:
            hits.append(Hit("ours", start, name))
        elif after_ours and (not there or there.kind in ("organisations", "legal forms")):
            hits[-1] = Hit("ours", hits[-1].start, end)             # Acme is ours, and so is "Acme Robotics"
        elif there:
            hits.append(there)
        elif not re.match(r"-[\s,]", plain[end:]):                  # "Bau- und Verkaufsleiter"
            hits += _in_one_word(word[0], start) or [Hit("??" if title[places[start]].isupper() else "?", start, end)]
    return plain, hits


def _our_name(words: Sequence[re.Match[str]], ours: Sequence[str], known: bool) -> int:
    """Where our name ends that begins here, or 0. Its beginning will do from four letters on. A company called "Sales Lab" does not make
    "Sales" a name."""
    for size in range(len(words), int(known), -1):
        letters = "".join(word[0] for word in words[:size])
        if letters in ours or len(letters) >= 4 and any(one.startswith(letters) for one in ours):
            return words[size - 1].end()
    return 0


def _in_one_word(word: str, start: int) -> list[Hit]:
    """What other languages write in two words: `Vertriebsleiterin` heads sales, a `Vorstandsassistent` helps, a `Tischlermeister` has a trade."""
    end = start + len(word)
    if any(map(word.endswith, listed("ends in a helper"))):
        return [Hit("helps", start, end)]
    if head := max(filter(word.endswith, listed("ends in a head")), key=len, default=""):
        field = next(iter(find(word.removesuffix(head), "fields")), Hit("other fields", 0, 0))
        return [Hit(field.kind, start, end - len(head), field.about), Hit("heads", end - len(head), end)]
    return [Hit("beside a job", start, end)] if any(map(word.endswith, listed("ends in a trade"))) else []


class _Part:
    """What stands between two commas of a title."""

    def __init__(self, tie: str) -> None:
        self.tie = tie                      # how it hangs on the part before: "", "and", "cut", "bracket"
        self.hits: list[Hit] = []
        self.gone = False                   # not theirs, not any more, not yet

    def has(self, *kinds: str) -> int:
        return sum(hit.kind in kinds for hit in self.hits)

    @property
    def first(self) -> str:
        return next((hit.kind for hit in self.hits if hit.kind != "small words"), "")

    @property
    def ranked(self) -> bool:
        return self.has(*_RANKS) > 0

    @property
    def state(self) -> str:
        """`former` in "former CEO", but nothing in "Director of Student Affairs": that is what they lead."""
        for at, hit in enumerate(self.hits):
            if hit.kind in _STATES and not (self.hits[at - 1].kind == "small words" and any(one.kind in _RANKS for one in self.hits[:at])):
                return hit.kind
        return ""

    @property
    def fields(self) -> set[str]:
        found = set()
        for hit in self.hits:
            if hit.kind == "chief":         # "chief people and culture officer"
                found |= {one.about or one.kind for one in find(hit.about, "fields", "other fields")} or {hit.about}
            elif hit.kind in ("fields", "chief of", "other fields"):
                found.add(hit.about if hit.kind != "other fields" else "other")
        return found

    @property
    def names_another(self) -> bool:
        """It may name another company: "at Globex", "Globex Foods"."""
        return self.has("??", "organisations") > 0 or self.has("at", "legal forms") > 0 and not self.has("ours")


def _parts(title: str, ours: Sequence[str]) -> list[_Part]:
    plain, hits = _hits(title, ours)
    parts, tie, end = [_Part("")], "", 0
    for hit in hits:
        between = plain[end:hit.start]
        if parts[-1].has(*_STATES, "interim"):
            between = between.lstrip(".")           # "Dy. CEO"
        cut = _CUT.search(between)
        tie = "bracket" if cut and cut[1] else "cut" if cut else tie or ("and" if re.search("[&+/]", between) else "")
        end = hit.end
        if hit.kind == "and":
            tie = tie or "and"
            continue
        if tie:
            parts.append(_Part(tie))
        parts[-1].hits.append(hit)
        tie = ""
    return [part for part in parts if part.hits]


# Judging.

def _strike(parts: list[_Part]) -> None:
    """Mark the parts that are not theirs today."""
    for at, part in enumerate(parts):
        state = part.state
        if state and part.ranked:
            part.gone = True
            for after in parts[at + 1:]:            # "Former founder & CEO" is over altogether, and so is "PA to the CEO, COO & Founder"
                if not after.ranked or after.state or after.tie != "and" and (state != "helps" or after.has(*RUNS, "chief of") < len(after.hits)):
                    break
                after.gone = True
        elif state and not part.has("?", "??", "organisations", "ours") and (state != "helps" or part.tie == "bracket"):
            for before in reversed(parts[:at]):     # "Founder & CEO (until 2021)", "CEO, retired"
                before.gone = True
                if before.ranked and not (before.tie == "and" and state == "former"):
                    break


def posts(title: str, ours: Iterable[str] = ()) -> list[Post]:
    """What somebody with this title holds today. `ours`: the names of the company."""
    return list(_posts(" ".join(title.split())[:400], tuple(slug(name) for name in ours)))


@lru_cache(maxsize=8192)
def _posts(title: str, ours: tuple[str, ...]) -> tuple[Post, ...]:
    parts = _parts(_TOWN.sub("", title), ours)
    _strike(parts)
    found: list[Post] = []
    waiting: set[str] = set()               # "Sales and Marketing Director": a field comes before the rank
    elsewhere = bool(_OF_SOME_OTHER.search(fold(title)))
    for part in parts:
        if part.gone or not part.ranked and (part.state or part.first == "beside a job" or part.has("?") >= 2 and not part.has("at", "organisations")):
            continue                        # "former Globex engineer", "speaker at Globex", "built the first machine by hand": that takes nothing away
        limited = part.has("lands", "parts", "?") > 0
        if part.ranked:
            found += _posts_of(part, part.fields | waiting, limited or part.names_another)
            of_theirs = part.has("at", "organisations", "legal forms") or not part.has("chairs", "directs", *OF_A_PART[1:])
            elsewhere |= part.names_another and bool(of_theirs) and not part.has("chairs")
            waiting = set()
        elif part.names_another:
            elsewhere = True
        elif limited:
            found = [post._replace(whole=post.whole and post.rank == "founded") for post in found]
        elif part.fields and found and not (part.tie == "and" and found[-1].rank in RUNS):
            found[-1] = found[-1]._replace(fields=found[-1].fields | part.fields, whole=found[-1].whole and found[-1].rank not in RUNS[:3])
        else:
            waiting = part.fields
    of_many = any(post.rank in ("directs", *OF_A_PART[1:]) for post in found)       # a bank has hundreds of managing directors
    return tuple(post._replace(whole=post.whole and not elsewhere and not (of_many and post.rank in RUNS[1:3])) for post in found)


def _posts_of(part: _Part, fields: set[str], less: bool) -> list[Post]:
    """The posts one part names: "Group CEO", "Gründerin Geschäftsführerin", "VP Sales EMEA"."""
    apart = {hit.about or hit.kind for hit in part.hits if hit.kind in ("fields", "other fields")}
    out = []
    for hit in part.hits:
        if hit.kind in RUNS[:5]:            # a founder stays one, and "Geschäftsführer Vertrieb" is one of those who run it
            out.append(Post(hit.kind, frozenset(fields), not less and (not apart or hit.kind == "founded" or hit.kind + hit.about == "runsde")))
        elif hit.kind in _RANKS:
            out.append(Post(hit.kind.removesuffix(" of"), frozenset(fields), not less and len(apart) <= 1))
    return out


# Questions.

def is_nothing_else(text: str) -> bool:
    """A title, and no sentence around it: "CEO of Acme", but not "CEO of Acme, said on Monday"."""
    return not any(hit.kind == "?" for hit in _hits(text, ())[1])


def alone(title: str) -> str:
    """The job without what else a page writes behind it: "CEO and proud father of three" is "CEO"."""
    title = " ".join(title.split())
    parts = _parts(title, ())
    last = max((at for at, part in enumerate(parts) if part.ranked), default=len(parts) - 1)
    while last + 1 < len(parts) and (parts[last + 1].fields or parts[last + 1].has("lands")):
        last += 1                           # "Director, Marketing", "Head of Sales, EMEA"
    if last + 1 < len(parts):
        title = title[:fold_with_places(title)[1][parts[last].hits[-1].end - 1] + 1]
    return title.strip(" ,;:|-–—")


def leads(title: str, ours: Iterable[str] = ()) -> int:
    """How surely somebody with this title runs the company: 1 for a chief executive, then managing director, president, founder, owner,
    director, partner. 0: not at all."""
    return min((RUNS.index(post.rank) + 1 for post in posts(title, ours) if post.rank in RUNS and post.whole
                and not (post.fields and post.rank in RUNS[5:])), default=0)


class Wanted(NamedTuple):
    """A job that somebody asks for: "head of sales", "CFO", "Leiter Personal"."""
    text: str
    fields: frozenset[str]          # empty, when it is none we know
    height: int                     # as high at least
    top: str = ""                   # "runs", "founded" or "owns", when it is one for the whole company


def wanted(role: str) -> Wanted:
    asked = posts(role) or posts(f"head of {role}")
    fields = frozenset().union(*(post.fields for post in asked)) - {"other"}
    top = next((post.rank for post in asked if post.rank in RUNS[:5] and not post.fields), "")
    return Wanted(role, fields, min([2, *(_HEIGHT.get(post.rank, 2) for post in asked)]), "runs" if top in RUNS[:3] else top)


def holds(title: str, want: Wanted, ours: Iterable[str] = ()) -> int:
    """How high somebody with this title stands in the part of the company that is asked for: 5 a chief, 4 a senior vice president, 3 a head or
    vice president, 2 a director. 0: they do not lead it, or only a piece of it."""
    if want.top:
        tier = leads(title, ours)
        return 9 - tier if tier and (want.top == "runs" or any(post.rank == want.top for post in posts(title, ours))) else 0
    if not want.fields:                     # a job we do not know, "head of beekeeping": its own words have to stand in the title
        own = {word for word in WORD.findall(fold(want.text)) if not find(word, *RUNS, *OF_A_PART, "small words", "and", "at")}
        if not own or not own <= set(WORD.findall(fold(title))):
            return 0
        title = " ".join(word for word in title.split() if fold(word).strip(",.") not in own)
    heights = [_HEIGHT.get(post.rank, 0) for post in posts(title, ours) if post.whole and (not want.fields or want.fields & post.fields)]
    return max((height for height in heights if height >= want.height), default=0)
