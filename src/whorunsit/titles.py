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


_OF_A_CLUB = re.compile(r"\W*(?:1\.|erster?|1st)?\s?(?:vorsitzender?|vereinsvorsitzender?)\W*")
_OF_THE_MANAGEMENT = re.compile(r"\bchair(?:man|woman|person)?(?: and ceo)?,? of (?:the )?(?:(?:board of (?:management|managing directors)|(?:management|managing|executive) board)|group executive (?:board|committee))\b|\bpresidente? du directoire\b|"
                                r"\bvoorzitter (?:van de )?(?:raad van bestuur|directie|hoofddirectie)\b")


def by_another_name(title: str, ours: Iterable[str] | None = None) -> str:
    """The rank of somebody who runs a house under a title that is that of a chair elsewhere: "1. Vorsitzende" of a German club, "Chairman of the Board of Management". "" for all others.
    `ours`: the names of the company, where "Chairman of the Executive Board of Globex AG" shall not be ours. "Chairman of the Executive Board, Strategy and Legal" is."""
    plain, places = fold_with_places(title)
    there = _OF_THE_MANAGEMENT.search(plain)
    if there and not find(plain, *_STATES):
        behind = title[places[there.end() - 1] + 1:]
        return "runs" if ours is None or leads(f"{title[:places[there.start()]]}CEO{behind}", ours) == 1 or not any(part.names_another for part in _parts(behind, tuple(map(slug, ours)))) else ""
    return "presides" if re.search(r"1\.|erste|verein", plain[:12]) and _OF_A_CLUB.fullmatch(plain) else ""


# What is over.

_YEAR = r"(?:19|20)\d\d"
_FROM_TO = re.compile(rf"\b({_YEAR})\s?(?:-|to|bis|until|a|al|til|till|tot|do)\s?(?:([^\W\d_]{{3,9}})\.? |(\d\d?)[./])?({_YEAR}|\d\d)\b")
_UNTIL = re.compile(r"\b(?:until|till|til|bis|hasta|jusqu'(?:en|a|au)|fino al?|tot|ate|do) (?:the )?(?:end of )?(\d\d?)?(?:st|nd|rd|th)?"
                    rf"[./ ]{{0,2}}(?:([^\W\d_]{{3,9}})\.?|(\d\d?)[./])? ?({_YEAR})\b")
_MONTHS = ("jan|ene|gen", "feb|fev", "mar|mrt|maa", "apr|abr|avr", "mai|may|mag|maj|mei", "jun|juin|giu", "jul|juil|lug", "aug|aou|ago",
           "sep|set", "okt|oct|out|ott", "nov", "dez|dec|dic|des")


def passed(plain: str) -> list[tuple[int, int]]:
    """Where a folded text gives an end that lies behind us: `2012-2019`, `until 31 March 2025`."""
    today, places = date.today(), []
    for years in _FROM_TO.finditer(plain):
        end = years[4] if len(years[4]) == 4 else years[1][:2] + years[4]
        month = next((at for at, short in enumerate(_MONTHS, 1) if re.match(short, years[2] or "")), int(years[3] or 12))
        if int(years[1]) <= int(end) and (int(end), month) < (today.year, today.month) and (int(end) < today.year or years[2] or years[3]):          # "2015 to May 2026" is over in June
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
#: The words of a link at the end of a line: "CEO | LinkedIn", "Owner, view profile". "CEO, LinkedIn" is the chief of that.
_A_LINK = re.compile(r"(?:\s*[|·•/]\s*(?:linked-?in|twitter|x|xing|instagram|facebook)|\s*(?:[|·•/,–—]|\s-)\s*(?:e-?mail|bio|profile?|vcard|website)|(?:\s*[|·•/,–—-])?\s+(?:linked-?in profile|(?:read|view|see|full|more) (?:more|bio(?:graphy)?|profile)))+\s*$", re.I)
#: "Principal Dentist", "Principal Solicitor": whoever has the practice. In front of any other trade it is a grade, "Principal Engineer".
_HAS_A_PRACTICE = frozenset("dentist lawyer solicitor attorney barrister architect vet veterinarian doctor physician surgeon pharmacist optometrist optician psychologist therapist accountant broker realtor surveyor notary "
                            "consultant photographer instructor trainer arquitecto arquitecta arquiteto arquiteta architecte architetto abogado abogada avocat avocate notaire".split())
_IN_THE_PROGRAMME = frozenset("engineer developer evangelist strategist analyst technician programmer operator".split())
_OF_SOME_OTHER = re.compile(r"\b(?:of|at) (?:a|an|several|multiple|two|three|various)\b|"
                            r"\ban? (?:[\w-]+ ){0,4}(?:company|start-?up|firm|agency|studio|shop|brand|business)\b")


def _hits(title: str, ours: Sequence[str]) -> tuple[str, list[Hit]]:
    """The title in plain letters, and its words by kind: "ours" is our own name, "?" and "??" a word nobody knows, small or with a capital."""
    plain, places = fold_with_places(title)
    plain = re.sub(r"(?<=\b[a-z])&(?=[a-z]\b)", " ", plain)         # R&D
    known = {hit.start: hit for hit in find(plain, *_KINDS)}
    known |= {chief.start(): Hit("chief", *chief.span(), chief[1]) for chief in _CHIEF.finditer(plain)}
    known |= {site.start(): Hit("ours" if site[0].partition(".")[0] in ours else "??", *site.span()) for site in _WEBSITE.finditer(plain)}           # "CEO, Acme.dev" at acme.dev
    known |= {start: Hit("former", start, end) for start, end in passed(plain)}
    houses = {there.start(1): Hit("??", *there.span(1)) for there in re.finditer(r"(?<!\S)@\s?([^\W_][\w&.'’-]*)", plain)}             # "Founder @ Segment"
    hits: list[Hit] = []
    words = list(WORD.finditer(plain))
    for at, word in enumerate(words):
        start, end = word.span()
        if hits and start < hits[-1].end or word[0].isdigit() and start not in known:
            continue
        if hits and hits[-1].kind == "ours" and word[0] == "s" and plain[hits[-1].end:start] == "'":
            hits[-1] = Hit("ours", hits[-1].start, end)                 # "Acme's CEO and co-founder"
            continue
        there = houses.get(start, known.get(start))
        name = _our_name(words[at:at + 6], ours, start in known)
        after_ours = hits and hits[-1].kind == "ours" and plain[hits[-1].end:start] == " " and title[places[start]].isupper()
        if name:
            hits.append(Hit("ours", start, name))
        elif after_ours and (not there or there.kind in ("organisations", "legal forms")):
            hits[-1] = Hit("ours", hits[-1].start, end)             # Acme is ours, and so is "Acme Robotics"
        elif there:
            hits.append(there)
        elif not re.match(r"-[\s,]", plain[end:]):                  # "Bau- und Verkaufsleiter"
            hits += _in_one_word(word[0], start) or [Hit("??" if title[places[start]].isupper() else "?", start, end)]
    return plain, [Hit("small words", hit.start, hit.end) if _is_a_grade(plain, hits, at) else hit for at, hit in enumerate(hits)]


def _is_a_grade(plain: str, hits: Sequence[Hit], at: int) -> bool:
    """"Principal Engineer" and "Ingénieur principal" are one of many, and a "Partner Manager" looks after the partners."""
    word = plain[hits[at].start:hits[at].end].rpartition(" ")[2]
    if word not in ("principal", "partner"):
        return False
    beside = [one for one, between in ((hits[at - 1] if at else None, lambda one: plain[one.end:hits[at].start]), (hits[at + 1] if at + 1 < len(hits) else None, lambda one: plain[hits[at].end:one.start])) if one and between(one) == " "]
    if word == "principal":
        return any(one.kind == "beside a job" and plain[one.start:one.end] not in _HAS_A_PRACTICE for one in beside)
    return any(one.start > hits[at].start and (one.kind in ("manager", "heads") or plain[one.start:one.end] in _IN_THE_PROGRAMME) for one in beside)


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
        elif state and not part.has("?", "??", "organisations", "ours", "beside a job") and (state != "helps" or part.tie == "bracket"):        # "CEO, former teacher" has not left
            for before in reversed(parts[:at]):     # "Founder & CEO (until 2021)", "CEO, retired"
                before.gone = True
                if before.ranked and not (before.tie == "and" and state == "former"):
                    break


def _bare(title: str) -> str:
    """The title without what is written for a click: "CEO | LinkedIn"."""
    return _A_LINK.sub("", title) or title


_A_STOP = re.compile(r"(?<=[^\W\d_]{3})[.!] (?=[A-Z])")


def _first_sentence(title: str) -> str:
    """"CEO of Acme" of "CEO of Acme. Builds the machines and studies who buys them.": what the card goes on to say is no part of the title. "Exec. Director", "CEO, Globex Inc. Leeds" and "Owner. Globex Foods." stay whole."""
    for stop in _A_STOP.finditer(title):
        head, tail = title[:stop.start()], title[stop.end():].split()
        small = sum(word[0].islower() for word in tail)
        if len(tail) >= 4 and 2 * small >= len(tail) and find(fold(head), *RUNS, "chairs", *OF_A_PART):
            return head
    return title


def posts(title: str, ours: Iterable[str] = ()) -> list[Post]:
    """What somebody with this title holds today. `ours`: the names of the company."""
    return list(_posts(" ".join(title.split())[:400], tuple(slug(name) for name in ours)))


@lru_cache(maxsize=8192)
def _posts(title: str, ours: tuple[str, ...]) -> tuple[Post, ...]:
    parts = _parts(_TOWN.sub("", _bare(_first_sentence(title))), ours)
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
            elsewhere |= part.names_another and bool(of_theirs) and (not part.has("chairs") or part.tie == "and" and part.has("at") > 0)          # "Founder & Chair at Globex"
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
    return not any(hit.kind == "?" for hit in _hits(_bare(text), ())[1])


def alone(title: str) -> str:
    """The job without what else a page writes behind it: "CEO and proud father of three" is "CEO"."""
    title = _bare(" ".join(title.split()))
    parts = _parts(title, ())
    last = max((at for at, part in enumerate(parts) if part.ranked), default=len(parts) - 1)
    while last + 1 < len(parts) and (parts[last + 1].fields or parts[last + 1].has("lands", "interim")):
        last += 1                           # "Director, Marketing", "Head of Sales, EMEA", "CEO (Interim)"
    if last + 1 < len(parts):
        end = fold_with_places(title)[1][parts[last].hits[-1].end - 1] + 1
        both = OF_BOTH.match(title, end)               # "Geschäftsführer:in"
        title = title[:both.end() if both else end]
        title += ")" * (title.count("(") - title.count(")"))
    return title.strip(" ,;:|-–—#")


OF_BOTH = re.compile(r"[:*_·‧/](?:-?in(?:nen)?|ice|e)\b(?=\W|$)")


def leads(title: str, ours: Iterable[str] = ()) -> int:
    """How surely somebody with this title runs the company: 1 for a chief executive, then managing director, president, founder, owner,
    director, partner. 0: not at all."""
    return min((RUNS.index(post.rank) + 1 for post in posts(title, ours) if post.rank in RUNS and post.whole
                and not (post.fields and post.rank in RUNS[5:])), default=0)


_A_TEAM = re.compile(r"\b(?:management|leadership|executive|senior|founding|core|whole|our|the|your) team\b")
_NOT_HERS = re.compile(r"\b(?:for|not) (?:the |our |an? )?$|\b(?!(?:one|two|three|some|all|group|team|circle|board|chair\w*|member) of)[a-z]+ of (?:the|our) $")          # "Speechwriter for the CEO", "Wife of the owner"
_THE_HOUSE = re.compile(r"\b(?:the|our|der|des|du|del|della|dello|dell|la|l|het|do|da)\W+$")                 # "Inhaber der Praxis", "propriétaire de l'hôtel": the house this website speaks of
_A_HOUSE = re.compile(r"restaurant|clinic|practice|store|shop|agence")
_A_CLUB = re.compile(r"\b(?:association|foundation|council|union|society|club|federation|chamber|committee|verband|verein|stiftung|kammer|beirat|betriebsrat)\b")
_A_LIFE = re.compile(r"\b(?:certified|licen[sc]ed?|registered|chartered|qualified|accredited|veteran|father|mother|mom|mum|dad|generation|class of|graduate|alumn\w+|award|winner|author|based|born|est|skype|whatsapp|twitter|phone|"
                     r"mobile|tel|room)\b")
_IN_A_STATE = re.compile(r"\s*(?:,|\s[-–—]|\()\s*[A-Z][\w .'-]{2,25}?(?:,\s*|\s)([A-Z][\w.]+(?: [A-Z]\w+)?)\)?$")
_STATE = re.compile("A[LKZR]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY]")
_THE_BOARD = re.compile(r"\s+of (?:the )?(?:(?:management|executive|managing) (?:board|committee)|board(?: of (?:management|directors))?)\b")
_OF = re.compile(r"[\s'\"-]*(?:of|at|der|des|von|bei|de|du|del|della|di|do|da|van|av|for|i)")


def smaller(title: str, job: re.Pattern[str], ours: Iterable[str] = (), home: bool = False, guess: bool = True) -> str:
    """The words that make a title less than the job in it: "President, North America", "Regional President", "CEO of Globex". "" where no word that we know does:
    "CEO Management Team" and "Owner: BSEE" are the chief. `home`: the website has the address of a land, so a land in the title is its own. `guess`: a name behind a comma is that of another
    company, "CEO, Globex"."""
    if len(title) > 200:
        return ""                                               # that is no title
    title = _TOWN.sub("", title)
    town = _IN_A_STATE.search(title)                            # "President, Springfield, Illinois", "Owner, Portland Maine"
    if town and (_STATE.fullmatch(town[1]) or any(hit.about == "us" and hit.end - hit.start == len(fold(town[1])) for hit in find(fold(town[1]), "lands"))):
        title = title[:town.start()]
    places = fold_with_places(title)[1]
    plain, hits = _hits(title, tuple(slug(name) for name in ours))
    found = job.search(plain)
    if not found or len(places) != len(plain):
        return ""
    if _NOT_HERS.search(plain[:found.start()]):                 # "Speechwriter for the CEO"
        return title[:places[found.end() - 1] + 1]
    own = [hit for hit in hits if hit.start < found.end() and hit.end > found.start()]
    owns = any(hit.kind in ("founded", "owns") for hit in own)
    one_of_them = any(hit.kind + hit.about == "runsde" for hit in own)              # "Geschäftsführer Vertrieb" is one of those who run it

    def limits(hit: Hit, in_front: bool) -> bool:
        if hit.kind == "lands":
            return not home or hit.about in ("eu", "xx")
        if hit.kind == "parts":                                 # whoever owns the store runs it
            return not owns or plain.startswith("franchise", hit.start)
        is_field = hit.kind in ("fields", "other fields") or plain.startswith("process", hit.start)
        return is_field and not one_of_them and (in_front or not owns)              # a "Product Owner" owns nothing, "Owner, Sales" does

    front = next((hit for hit in reversed(hits) if hit.end <= found.start()), None)
    if front and limits(front, True) and re.fullmatch(r"[\s-]{1,3}", plain[front.end:found.start()]):
        return title[places[front.start]:places[found.end() - 1] + 1]
    board = _THE_BOARD.match(plain, found.end())                # "President of the Management Board" is the chief of half of Europe's companies
    end, is_ours, of = board.end() if board else found.end(), False, False
    behind = [hit for hit in hits if hit.start >= end]
    for at, hit in enumerate(behind):
        between, after = plain[end:hit.start], behind[at + 1] if at + 1 < len(behind) else None
        of = of or between.rstrip().endswith("@")               # "CEO @ Globex"
        if hit.kind in ("?", "and") and _OF.fullmatch(plain[end:hit.end]) and re.fullmatch(r"\s", between):
            of, end = True, hit.end                             # "Amministratore di Globex", "Daglig leder i Globex AS"
            continue
        if re.search(r"[;|/&+•·\n]|\.\s", between) or hit.kind in ("and", "?", "beside a job", *_RANKS, *_STATES) or _A_TEAM.search(plain[end:hit.end]):
            break
        if after and after.kind in ("beside a job", *_RANKS) and not _CUT.search(plain[hit.end:after.start]):
            break                                               # "CEO, Sales Director", "CEO, Keynote Speaker": another post begins
        if of and _A_HOUSE.fullmatch(plain, hit.start, hit.end) and not re.match(r"\s+(?:de|d|of|in|a|en|van|i|at|for)\b", plain[hit.end:]) and _THE_HOUSE.search(plain[found.end():hit.start]):
            break                                               # "Gérant du restaurant", "CEO of the practice"
        if limits(hit, False) and (guess or hit.kind in ("lands", "parts") or not re.search(r"[,(:-]", between)):          # "Managing Director - sales and marketing", says the page itself: that is what the chief does as well
            return title[places[found.start()]:places[hit.end - 1] + 1]
        if hit.kind in ("??", "organisations", "legal forms") and not is_ours:
            phrase = _CUT.split(plain[hit.start:])[0]
            if not of and (_A_LIFE.search(phrase) or any(one.kind in ("beside a job", *_RANKS) for one in behind[at:] if one.start < hit.start + len(phrase))):
                break                                           # "CEO, Gas Safe Engineer", "CEO, Navy Veteran": what else they are
            last = hit
            for more in behind[at + 1:]:
                if plain[last.end:more.start] != " " or more.kind not in ("??", "organisations", "legal forms"):
                    break
                last = more
            its = title[places[hit.start]:places[last.end - 1] + 1]
            next_one = behind[behind.index(last) + 1] if last is not behind[-1] else None
            is_of_many = next_one is not None and next_one.kind == "parts" and plain[last.end:next_one.start] == " "            # "Managing Director of the Boston clinic"
            if of and last is hit and not is_of_many and _THE_HOUSE.search(plain[found.end():hit.start]) and not _A_CLUB.search(plain[hit.start:hit.end]):
                break
            is_house = guess and bool(re.search(r"[,(:-]", between)) and any(one.about == "en" for one in own) and not (len(its) <= 5 and its.isupper())
            whole = title[places[found.start()]:places[last.end - 1] + 1]
            return whole + ")" * (whole.count("(") - whole.count(")")) if of or is_house else ""           # "CEO, Globex", but not "CEO, MBA"
        is_ours = is_ours or hit.kind == "ours"
        of = hit.kind == "at" or bool(_OF.fullmatch(plain[end:hit.end])) or of and hit.kind == "small words"
        end = hit.end
    return ""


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
