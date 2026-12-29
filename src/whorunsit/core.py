"""Who on these pages runs the company?

    reading.py     the few pages of a website that usually say it
    evidence.py    of these the lines around a word for a job
    ask.py         one question to a small model about those lines, and one to a sceptic about its answer, or
    rules.py       without a model only what cannot be misread
    here           nothing is believed that does not stand there letter for letter; and how sure that makes us
"""
from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Protocol, TypeVar
from urllib.parse import unquote

from . import ask, evidence, gone, names, passages, proof, registers, rules, titles
from .ask import Claim, Doubt
from .evidence import Excerpt
from .lines import Sheet
from .reading import Reading
from .registers import Officer
from .removed import registrable
from .words import TWO_LETTERS, WORD, find, fold, fold_with_places, listed

T = TypeVar("T")
SURE, LIKELY = "sure", "likely"
UNREADABLE = "the model's answer could not be read"
OF_ANOTHER = "the register speaks of another company"
BY_RULES = "found by rules alone"       # so begins the `but` of every answer in which no model had a part
MOST_LEADERS = 20               # nobody reads a longer list of those who may run a company, and each of them is looked for on every page
CHECKED = 2                     # so many of the first model's people the sceptic is asked about, until one stands
_LEADS = ("runs", "managing", "presides", "owns")
_MD = re.compile(r"(?:^|& ?|and |, ?|/ ?)MD$")
_FOUNDED = ("founded", "founded by", "shares")


class Asks(Protocol):
    """Anything that answers a question, and notes in plain sentences why it did not."""

    @property
    def troubles(self) -> list[str]: ...

    def ask(self, system: str, user: str) -> str | None: ...


@dataclass(frozen=True)
class Proof:
    """A page, and the words on it that say so."""
    url: str
    words: str


@dataclass(frozen=True)
class Person:
    """Somebody who runs the company, by what its pages say."""
    name: str
    job: str                            # as the page writes it
    level: str                          # sure, likely
    pages: tuple[Proof, ...]            # one at least
    but: str = ""                       # what keeps a likely one from being a sure one
    profile: str = ""                   # their address on LinkedIn, where the page links it. It is shown, and never opened


def from_site(website: str, company: str, reading: Reading, model: Asks, is_hidden: Callable[[str], bool] = lambda _: False) -> list[Person] | None:
    """Whoever runs the company, the surest first. None when the model gave no answer. `is_hidden`: whether a text names somebody who asked not to be named."""
    some, called = evidence.best(reading.found), reading.identity()
    if not some or _is_taken(website, company, reading):
        return []
    claims = _heard(model, ask.who(website, company, called, some), lambda said: ask.picked(said, len(some)))
    if claims is None:
        return None
    proven = _once(one for one in (_as_written(claim, some) for claim in claims) if one)
    ours = [titles.slug(one) for one in (company, website.partition(".")[0]) if one]
    pages = [sheet.lines for _, _, sheet in reading.sheets]
    label = registrable(reading.front).partition(".")[0]
    elsewhere = _leads_away(website, reading) if not company else "the website is that of the whole group" if _is_a_member(
        company, [*called, label, *(" ".join((*one.lines, one.head)) for one in some)], [label, *(line for lines in pages for line in lines)],
        registrable(website).partition(".")[0] != label) else ""
    people: list[Person] = []
    for claim in _in_order(proven)[:CHECKED]:
        spot, left = some[claim.number - 1], gone.has_gone(claim.name, pages, ours)
        if left and spot.kind not in ("team", "order"):
            continue
        about = _about(claim, proven, some)
        doubt = _heard(model, ask.doubt(website, company, called, Claim(about.index(spot) + 1, claim.name, claim.job, claim.kind), about), lambda said: ask.doubted(said, claim.name))  # noqa: B023
        if doubt is None:
            return people or None
        level, but = _level(claim, doubt, some, ours, left, [one.name for one in proven if one.kind == "CHAIR"], elsewhere, _is_anothers(claim, spot, reading, ours), _more(claim, spot, [*ours, *_words_of(_own_names(reading, called))], website))
        if level == SURE:
            against = _heard(model, ask.last(website, company, reading.sheets[0][2].lines, claim, some), ask.mistake)
            if against is None:
                return people or None
            level, but = "" if against == ask.MISTAKES["TEMPLATE"] else LIKELY if against else SURE, against
        if level:
            there = _where(claim.name, spot.lines)
            people.append(Person(_shown(claim.name, there[1] if there else ""), _job_there(claim.job, spot.lines), level, (Proof(spot.url, _quote(spot, claim, is_hidden)), *(Proof(url, "") for url in spot.also[:2])), but,
                                 next((profile(claim.name, sheet) for _, url, sheet in reading.sheets if url == spot.url), "")))
        if level == SURE:
            break
    return sorted(people, key=lambda one: one.level != SURE)


def _heard(model: Asks, question: tuple[str, str], read: Callable[[str], T | None]) -> T | None:
    """The answer as `read` understands it. None when there is none, and when nobody can read it; then whoever pays for the model has to learn of it."""
    said = model.ask(*question)
    understood = read(said) if said is not None else None
    if said is not None and understood is None:
        model.troubles.append(UNREADABLE)
    return understood


def _leads_away(website: str, reading: Reading) -> str:
    """"acme.com leads to globex.com": the address opens the website of somebody else, on which nothing is called Acme."""
    typed, there = registrable(website), registrable(reading.front)
    label = titles.slug(typed.partition(".")[0])
    if typed == there or label in titles.slug(reading.front.partition("//")[2]) or titles.slug(there.partition(".")[0]) in label:
        return ""
    for _, _, sheet in reading.sheets:
        words = [word for line in sheet.lines for word in WORD.findall(fold(line[:10_000]))]
        if label in "".join(words) if len(label) > 4 else label in words:
            return ""
    return f"{typed} leads to {there}"


def _is_a_member(company: str, texts: Sequence[str], pages: Sequence[str], moved: bool = False) -> bool:
    """"Acme Polska" on a website that calls itself Acme and says nothing of Poland, or a website that never says "Acme" at all: the names on it are those of the
    group, or of whoever has bought the company. `moved`: the address leads to another one, so a small word of the name that stands there by chance is not enough."""
    there = " ".join(map(fold, texts))
    if any(fold(company)[hit.start:hit.end] not in there for hit in find(fold(company), "lands")):
        return True
    plain = fold(company)
    for hit in reversed(find(plain, "legal forms", "lands", "small words")):
        plain = plain[:hit.start] + " " + plain[hit.end:]
    own = [word for word in WORD.findall(plain) if len(word) > 2]
    whole = "".join(WORD.findall(" ".join(map(fold, pages))))
    if moved and own and max(own, key=len) not in whole:
        return True
    return bool(own) and not any(word in whole for word in own) and titles.slug(company) not in whole


def _is_taken(website: str, company: str, reading: Reading) -> bool:
    """An address that its company gave up and a gambling page has bought: old pages below may still name the old people."""
    front = fold(" ".join(reading.sheets[0][2].lines))
    if len({front[hit.start:hit.end] for hit in find(front, "gambling")}) < 4:
        return False
    whole = "".join(WORD.findall(front))
    return not any(max(WORD.findall(fold(name)), key=len, default="-") in whole for name in (company, registrable(website).partition(".")[0]) if name)


def with_register(people: Sequence[Person], some: Sequence[Officer], company: str, called: Sequence[str] = ()) -> list[Person]:
    """The register as a second witness, or the only one. One or two who run the company by law, or its registered manager, are as good as the company's word;
    a longer row, or the board alone, is only a hint. `called`: what the website calls itself, where nobody has said the company's name: the only number on it may be
    that of the web agency, or of the house where it is hosted."""
    chiefs, theirs = [one for one in some if one.chief], [company] if company else called
    found: list[Person] = []
    for person in people:
        officer = next((one for one in (*chiefs, *some) if names.surely_same(one.name, person.name)), None)
        if not officer:
            found.append(person)
            continue
        spot = Proof(officer.url, f"{officer.name} | {officer.job} | {officer.register}")
        is_sure = person.level == SURE or officer.chief and registers.is_theirs(officer, theirs)
        found.append(replace(person, job=person.job or officer.job, level=SURE if is_sure else LIKELY, but="" if is_sure else person.but, pages=(*person.pages, spot)))
    if not any(one.level == SURE for one in found):
        for officer in chiefs or _of_the_board(some):
            if people and not registers.is_theirs(officer, theirs):
                continue                        # the number of the house where the website is kept, or of whoever made it: beside somebody of ours its chiefs are only in the way
            if not any(names.surely_same(officer.name, one.name) for one in found):
                but = ((OF_ANOTHER if not company else "the register speaks of another company of the same website") if not registers.is_theirs(officer, theirs) else
                       "one of several who stand for it in law" if len(chiefs) > 2 else "" if officer.chief else "only the board stands in the register")
                found.append(Person(officer.name, officer.job, LIKELY if but else SURE, (Proof(officer.url, f"{officer.name} | {officer.job} | {officer.register}"),), but))
    return sorted(found, key=lambda one: one.level != SURE)


def _of_the_board(some: Sequence[Officer]) -> list[Officer]:
    """Where no manager stands in the register: the chair of the board, or its only member. Any other one is one of eight."""
    chairs = [one for one in some if (find(fold(one.job), "chairs", *titles.RUNS) or fold(one.job).startswith("predsed")) and not find(fold(one.job), "deputy")]
    return chairs[:1] or list(some if len(some) == 1 else ())


def called(website: str, reading: Reading) -> list[str]:
    """What the company may be called when nobody has said its name: as its website is, and as that calls itself. An address that leads to somebody else's says nothing of them."""
    label = registrable(website).partition(".")[0]
    return [label] if _leads_away(website, reading) else [label, registrable(reading.front).partition(".")[0], reading.called(), *registers.own_lines(reading.sheets)]


def _own_names(reading: Reading, called: Sequence[str]) -> list[str]:
    """The names at the head of those lines. "CEO of Globex Ltd" and "Our customers: Globex Ltd" have a legal form as well, and Globex is not ours."""
    heads = [registers.its_name(line, len(line)) for line in called]
    return [reading.called(), *(name for name in heads if name and not find(fold(name), *titles.RUNS, "chairs"))]


def _words_of(called: Sequence[str]) -> list[str]:
    """What the website calls itself, word by word: "CEO of Nordic Pumps" on a website with "© 2026 Nordic Pumps AS" below."""
    found: dict[str, None] = {}
    for line in called:
        words = [word for word in WORD.findall(fold(line)) if not word.isdecimal()]
        found |= dict.fromkeys([word for word in words if len(word) > 3] + ["".join(words[at:at + size]) for size in (2, 3) for at in range(len(words) - size + 1)])
    return list(found)


def _once(claims: Iterable[Claim]) -> list[Claim]:
    found: list[Claim] = []
    for claim in claims:
        if not any(names.one_person(claim.name, other.name) for other in found):
            found.append(claim)
    return found


def _in_order(claims: Sequence[Claim]) -> list[Claim]:
    order = {"TOP": 0, "FOUNDER": 1, "ALONE": 1, "LAW": 2, "CHAIR": 3}
    return sorted(claims, key=lambda claim: order[claim.kind])


def _about(claim: Claim, others: Sequence[Claim], some: Sequence[Excerpt]) -> list[Excerpt]:
    """What the sceptic reads: the excerpt itself, and all that name this person or another one who may stand above."""
    written = [names.written(one.name) for one in (claim, *others)]
    chosen = {claim.number - 1}
    size = len(some[claim.number - 1].text)
    for at, one in enumerate(some):
        plain = fold(one.text)
        if at not in chosen and (one.weight >= 3 or any(way.search(_plain(one)) for way in written)) and size + len(plain) <= 2600:
            chosen.add(at)
            size += len(plain)
    return [some[at] for at in sorted(chosen)]


def _as_written(claim: Claim, some: Sequence[Excerpt]) -> Claim | None:
    """The claim, when its name and its job stand in an excerpt together. A wrong number is forgiven, a word that is not there never: a job the page does
    not write is struck out, unless it is the plain word for what the page says otherwise ("founded in 2013 by"). And whom the page gives a smaller job is nobody here."""
    turned = re.fullmatch(r"([^\W\d_][^,]{1,30}), ([^\W\d_][^,.]{1,20})", claim.name)
    name = _a_name(claim.name)
    if turned and names.listed_first(turned[2].split()[0]):
        name = names.clean(f"{turned[2]} {turned[1]}")
    name = name or next((own for one in some for there in [_where(claim.name, one.lines)] if there for own in [_a_name(there[1])] if own), "")     # "ann lee", says a small model
    order = (claim.number - 1, *range(len(some)))
    there = {at: where for at in order if name and 0 <= at < len(some) for where in [_where(name, some[at].lines)] if where}
    if not there:
        return None
    way, is_less = _way(claim.job), False
    for at, (row, own) in there.items():
        lines = some[at].lines
        if way.search(_plain(some[at])) or way.search(fold(some[at].head)):
            rows = sorted((abs(row - other), other) for other, line in enumerate(lines) if way.search(fold(line)))
            if rows and all(_is_less(claim.job, way, name, lines[other]) for other in _hers(way, name, row, lines) or [other for far, other in rows if far == rows[0][0]]):
                is_less = True
                continue
            return Claim(at + 1, names.whole(_in_one(name, own), lines[row], lines), claim.job, claim.kind)
    if is_less:
        return None
    if claim.kind == "FOUNDER":
        for at in there:
            if find(_plain(some[at]), *_FOUNDED):
                return Claim(at + 1, name, "founder", claim.kind)
    return Claim(next(iter(there)) + 1, name, "", "ALONE")


def _a_name(text: str) -> str:
    return names.clean(text) or (" ".join(text.split()) if _may_be_one(text) else "")


def _in_one(name: str, own: str) -> str:
    """The name as the model gave it, or as the page has it where one of them has a word more."""
    return name if set(WORD.findall(fold(name))) == set(WORD.findall(fold(own))) else names.clean(own) or name


def _where(name: str, lines: Sequence[str]) -> tuple[int, str] | None:
    """The line that holds this name, and how it is written there. A name may go over two lines; two people in two lines are no name."""
    for at, line in enumerate(lines):
        own = names.as_written(name, line)
        if own:
            return at, own
    for at, (line, under) in enumerate(zip(lines, lines[1:])):
        own = names.as_written(name, f"{line} {under}")
        if own and (not (names.clean(line) and names.clean(under)) or set(WORD.findall(fold(f"{names.clean(line)} {names.clean(under)}"))) <= set(WORD.findall(fold(name)))):
            return at, own
    return None


def _way(job: str) -> re.Pattern[str]:
    """How a folded text may write this job: in one piece, and with other endings, `Managing Directors: Ann Lee, Bo Ray`."""
    words = [re.escape(word) for word in WORD.findall(fold(job))[:20]]
    if _EASTERN.search(job):                    # no spaces, so no word begins or ends
        return re.compile(r"[\W_]{0,3}".join(words))
    return re.compile(r"(?<![^\W_])" + r"\w{0,3}[\W_]{1,6}".join(words) + r"\w{0,3}(?![^\W_])" if words else r"(?!)")


_INC = re.compile(r"^(?!.*\b(?:is|was|has|became|ist|wurde|est|es|er|ar|jest|je)\b).*\b(?:inc|ltd|corp|co|[a-z]\.? ?[a-z])\.\W*$")            # the dot of "CEO, Globex Inc." ends no sentence
_EASTERN = re.compile("[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
_CUT = re.compile(r"[,;:!?|()\[\]{}•·–—/&+\"“”]|\s-\s|\.\s|\b(?:and|und|et|y|e|og|och|en)\b")


def _is_less(job: str, way: re.Pattern[str], name: str, line: str) -> bool:
    """Whether this line gives somebody less than the job that was cut out of it: "Vice President" is no president, "Assistant to the CEO" and "Former CEO" run nothing."""
    wanted = {post.rank for post in titles.posts(job)} & set(titles.RUNS)
    if not wanted:
        return False
    for one in (names.as_written(name, line), *filter(names.is_known, names.names_in(line))):
        line = line.replace(one, " | ") if one else line
    line = re.sub(r"\bpå\b", "hos", line, flags=re.I)               # "VD på Acme" is no PA
    return all(_runs_nothing(way, part, wanted) for part in [part for part in line.split(" | ") if way.search(fold(part))] or [line])


def _runs_nothing(way: re.Pattern[str], title: str, wanted: set[str]) -> bool:
    if len(title) <= 90:
        runs = wanted if titles.passed(fold(title)) else set(titles.RUNS)            # "Founder, CEO 2012-2019": she is the founder today, and no CEO
        return not any({post.rank for post in titles.posts(piece.strip(" ,;:-–—"))} & runs for piece in _pieces(way, title))
    plain = fold(title)
    hit = way.search(plain)
    before = _CUT.split(plain[:hit.start()])[-1] if hit else ""
    return bool(find(" ".join(before.split()[-3:]), "deputy", "helps", "former", "not yet"))


def _pieces(way: re.Pattern[str], title: str) -> list[str]:
    """The title; or, where it speaks of a deputy, its parts with this job: "Vice Chairman and CEO" is the CEO. "Former founder & CEO" is over altogether."""
    plain, states = fold(title), {hit.kind for hit in find(fold(title), "former", "not yet", "deputy", "helps")}
    over, job = titles.passed(plain), way.search(plain)
    if over and job and not states and not re.fullmatch(r"[\W_]*(?:from |von |de )?", plain[job.end():max(job.end(), over[0][0])]):
        return [title[:over[0][0]].rpartition(",")[0] or title]        # "CEO, studied in Essen (1990-1995)" is no "CEO, 2012-2019"
    helper = next((hit for hit in find(plain, "helps")), None)
    if states == {"helps"} and helper and job and job.end() <= helper.start:         # "CEO (Assistant: Bo Ray)"
        first = re.split(r"\s*[(|]", title.lstrip(" (|"))[0]
        return [first if way.search(fold(first)) else title]         # but "(Owner & Office Manager)" is one title in brackets
    if states != {"deputy"}:
        return [title]
    return [piece for piece in re.split(r"[,&/;|()]|\s[-–—]\s|\b(?:and|und|et|y|e|og|och|en)\b", title) if way.search(fold(piece))] or [title]


def _hers(way: re.Pattern[str], name: str, row: int, lines: Sequence[str]) -> list[int]:
    """The lines with this job between which and the name nobody else stands."""
    return [at for at, line in enumerate(lines) if way.search(fold(line)) and not any(_somebody_else(one, name) for one in lines[min(row, at) + 1:max(row, at)])]


def _is_anothers(claim: Claim, spot: Excerpt, reading: Reading, ours: Sequence[str]) -> bool:
    """By the boxes of the page, or by the way its other cards are built, the job stands on the card of somebody else: "Ann Lee | Office Manager | Bo Ray | CEO"."""
    way, sheet = _way(claim.job), next((sheet for _, url, sheet in reading.sheets if url == spot.url), None)
    if not claim.job or not sheet:
        return False
    said = [_whose(claim.name, way, line) for line in spot.lines]
    boxes = [box for box in ([line[:400] for line in sheet.lines[slice(*box)]] for at in _rows_of(way, sheet, spot) for box in [_smallest(sheet, at)] if box) if sum(_somebody_else(line, "") for line in box) < 2]
    if "hers" in said or "another's" not in said and any(_where(claim.name, box) and not any(_somebody_else(line, claim.name) for line in box if not names.as_written(claim.name, line)) for box in boxes):
        return False                        # one box around both and nobody else, also where nobody can read the name: "Ann & Bo Lee | Owners"
    own = next((line for line in spot.lines if names.as_written(claim.name, line)), "")
    here = spot.lines.index(own) if own else 0
    beside = any(0 <= at < len(said) and not said[at] and way.search(fold(spot.lines[at])) for at in (here - 1, here + 1)) if own else False         # the job in a line of its own, right below her name or above it
    if "another's" in said and (WORD.search(fold(own.replace(names.as_written(claim.name, own), " "))) or not beside and (
            here and "another's" not in said[here - 1:here] and not _somebody_else(spot.lines[here - 1], "") or said.index("another's") > here)):
        return True                         # "Geschäftsführer: Bo Ray", and in a line of its own "Datenschutzbeauftragte: Ann Lee", or a line with another word above her name; or on her card "Ann works with our CEO Bo Ray"
    people = [at for at, line in enumerate(spot.lines) if _somebody_else(line, "") or names.as_written(claim.name, line)]
    if not boxes and people and people[0] > 0 and people[-1] == len(spot.lines) - 1 and _is_a_job(spot.lines[people[0] - 1]):            # jobs above names: "Office Manager | Ann Lee | CEO | Bo Ray"
        heads = [at for at, line in enumerate(spot.lines[:-1]) if way.search(fold(line)) and at + 1 in people]
        below = [spot.lines[row] for at in heads for row in range(at + 1, next((row for row in range(at + 1, len(spot.lines)) if row not in people), len(spot.lines)))]
        if below:
            return not any(names.as_written(claim.name, line) for line in below)
    owners = [passages.person_in(card.who) for card in passages.passages(spot.url, _FOR_RULES.get(spot.kind, spot.kind), sheet, ours)
              if card.who and any(way.search(fold(line)) for line in card.lines)]
    return any(map(_is_somebody, owners)) and not any(names.one_person(one, claim.name) for one in owners)


def _is_a_job(line: str) -> bool:
    return len(line) <= 90 and (bool(titles.posts(line)) or bool(find(fold(line), "helps", "deputy", "beside a job", "former", "fields")))


def _more(claim: Claim, spot: Excerpt, ours: Sequence[str], website: str) -> str:
    """The title of the page, where a word in it makes the job smaller that the model has cut out of it: "President, North America", "CEO of Globex"."""
    way, there = _way(claim.job), _where(claim.name, spot.lines)
    if not claim.job or not there or _EASTERN.search(claim.job):
        return ""
    row, own = there
    is_cut, plain = bool(titles.leads(claim.job, ours)), fold(claim.job)
    jobs = [way] if is_cut else [_way(plain[hit.start:hit.end]) for hit in find(plain, *titles.RUNS[:5])]           # the title as the page has it, "Regional President": what is the president in it?
    found = []
    for at in _hers(way, claim.name, row, spot.lines):
        for title in spot.lines[at].replace(own, " | ").split("|"):
            if way.search(fold(title)):
                if len(title) > 90 or title.rstrip()[-1:] in (".", "!", "?") and not _INC.search(fold(title)) or any(_somebody_else(one, claim.name) for one in names.names_in(title)):
                    return ""               # a sentence is no title
                less = [titles.smaller(proof.without_her_sign(title.strip(), claim.name, False), job, ours, not _is_global(website), is_cut) for job in jobs]
                found.append(less[0] if less and all(less) else "")
    return min(found, key=bool, default="")         # said whole in one place is enough


def _rows_of(way: re.Pattern[str], sheet: Sheet, spot: Excerpt) -> list[int]:
    return [at for at in range(spot.at, min(spot.at + len(spot.lines) + 3, len(sheet.lines))) if way.search(fold(sheet.lines[at]))]


def _smallest(sheet: Sheet, at: int) -> tuple[int, int] | None:
    """The smallest box of the page around this line."""
    return min((box for box in sheet.boxes if box[0] <= at < box[1]), key=lambda box: box[1] - box[0], default=None)


def _somebody_else(line: str, name: str) -> bool:
    one = passages.person_in(line)
    return _is_somebody(one) and not names.one_person(one, name)


_NO_NAME = re.compile("[役員課店]|取締|代表|社長|会長|會長|部長|室長|经理|經理|主任|总监|總監|董事|監査|監事|会社|公司|部门|部門|대표|이사|부장|팀장|사장|회장")


def _is_somebody(name: str) -> bool:
    """Surely a person: with a first name that we know, or the few signs of a Chinese, Japanese or Korean name without a word for a job in them."""
    return bool(name) and (names.is_known(name) or bool(_EASTERN.search(name)) and not _NO_NAME.search(name))


#: What stands between a name and its own job: "Ann Lee, CEO", "Ann Lee (CEO)", "Ann Lee, who is our CEO"; and between a job and the name behind it: "CEO: Ann Lee", "CEO – Ann Lee".
_TIED = re.compile(r"[\s,(:–—|-]*(?:(?:our|the|unser|unsere|notre|el|la|le|der|die)\s+)*|(?:,? who)?\s+(?:is|has been|ist|est|es|jest|je|är|er)\s+(?:(?:our|the|an?|unser|unsere|notre|el|la|le|der|die|now|today|also)\s+)*", re.I)
_IN_FRONT = re.compile(r"\s*[:,–—-]?\s*")
_AND = "|".join(sorted(map(re.escape, listed("and")), key=len, reverse=True))
_IN_A_ROW = re.compile(rf"(?:[\s,&/:]|\b(?:{_AND})\b\.?)*", re.I)
#: What may stand around the second of two names in front of one job: "Ann Lee & Bo Ray – Owners", "Ann Lee and her husband Bo Lee are the owners".
_KIN = re.compile(r"\b(?:our|the|unsere?|notre|nos|are|sind|sont|son|sono|zijn|er|ar|her|his|ihr|ihre[mn]?|seine?[mnr]?|sa|ses|su|sus|la|il|sua|suo|zijn|haar|husband|wife|sister|brother|daughter|father|mother|partner|"
                   r"mann|ehemann|frau|ehefrau|schwester|bruder|tochter|sohn|mari|femme|epouse|fille|fils|frere|soeur|marido|mujer|esposa|esposo|hij[ao]|herman[ao]|marito|moglie|figli[ao]|fratello|sorella|man|vrouw|dochter|zoon|broer|zus)\b")
_IN_A_LIST = re.compile(rf"\s*:(?:[\s,;&/|·•+–—-]|\([^()]{{0,40}}\)|\b(?:{_AND})\b\.?)*", re.I)      # "Geschäftsführer: Bo Ray (Essen) · Ann Lee"


def _whose(name: str, way: re.Pattern[str], line: str) -> str:
    """Whose the job in this line is: "hers", "another's", or "" where the line does not tell."""
    own, plain = names.as_written(name, line), fold(line)
    if len(plain) != len(line):
        return "hers" if own and way.search(plain) and not any(_somebody_else(one, name) for one in names.names_in(line)) else ""
    others = [one for one in names.names_in(line) if names.is_known(one) and not names.one_person(one, name)]
    begins, said = line.find(own) if own else -1, set()
    if own and begins < 0:                      # "Ann and Bo Lee, Owners"
        return "hers" if way.search(plain) else ""
    for job in way.finditer(plain):
        if begins >= 0:
            between = line[begins + len(own):job.start()] if begins < job.start() else line[job.end():begins]
            there = [one for one in others if one in between]
            rest = between
            for one in there:
                rest = rest.replace(one, " ")
            rest = fold(rest)
            is_tied = _TIED.fullmatch(between) or _are_titles(between) and not any(re.fullmatch(r"\s*:?\s*", line[job.end():line.find(one)]) for one in others if line.find(one) >= job.end()) if begins < job.start() else re.fullmatch(
                r"\s*:?\s*", between)
            before = any(re.fullmatch(r"\s*", line[line.find(one) + len(one):job.start()]) for one in others if line.find(one) < job.start())        # "Bo Ray CEO Ann Lee CFO"
            of_many = not find(job.group(), "only one of them")
            is_row = there and begins > job.start() and (_IN_A_LIST.fullmatch(rest) or _IN_A_ROW.fullmatch(_KIN.sub(" ", rest)) and of_many) or there and begins < job.start() and (
                _IN_A_ROW.fullmatch(re.sub(r"\b(?:our|the|unsere?|notre|nos|are|sind|sont)\b", " ", rest)) or of_many and _IN_A_ROW.fullmatch(_KIN.sub(" ", re.sub(r"[\s(|–—-]+$", " ", rest))))
            if not others or (is_tied or is_row) and not (begins > job.start() and (is_row or before) and _has_a_title(line[begins + len(own):], others)):
                said.add("hers")
                continue
        for one in others:
            at = line.find(one)
            between = line[at + len(one):job.start()] if at < job.start() else line[job.end():at]
            if (_TIED if at < job.start() else _IN_FRONT if own else re.compile(r"\s*:?\s*")).fullmatch(between) or own and at < job.start() and _are_titles(between):          # "Owner, Martin Electric" below her name is a company
                said.add("another's")
    return "hers" if "hers" in said else "another's" if said else ""


def _are_titles(between: str) -> bool:
    """What stands between a name and the last of its jobs: "Ann Lee, Founder & CEO", "Ann Lee is the founder and CEO". Not "Ann Lee and our CEO"."""
    plain = fold(between)
    if re.match(rf"\W*(?:{_AND})\b", plain) or not find(plain, *titles.RUNS, *titles.OF_A_PART, "chairs", "beside a job"):
        return False
    for hit in reversed(find(plain, *titles.RUNS, *titles.OF_A_PART, "chairs", "beside a job", "fields", "other fields", "and", "small words")):
        plain = f"{plain[:hit.start]} {plain[hit.end:]}"
    return not re.search(r"[.;]", plain) and not WORD.search(re.sub(r"\b(?:is|has been|ist|est|es|jest|je|ar|er|who)\b", " ", plain))


def _has_a_title(behind: str, others: Sequence[str]) -> bool:
    """A job of their own right behind a name: "Ann Lee (CFO)", "Ann Lee, responsable commerciale". Not "Ann Lee, CFO Bo Ray"."""
    there = re.match(r"\s*(?:[,(–—-]\s*)?([^,;|()]{2,60})", behind)
    title = there[1] if there else ""
    return not any(one in title for one in others) and bool(find(fold(title), *titles.RUNS, "chief of", "leads", "heads", "manager", "helps", "fields"))


def _plain(one: Excerpt) -> str:
    """The folded words of an excerpt without the bars: a name may stand on two lines."""
    return fold(" ".join(one.lines))


def _may_be_one(name: str) -> bool:
    """`M. Akbari`, and `Johannes Kaufmann`, whose family name is a word for a job: the sceptic will look at it."""
    words = name.split()
    return bool(re.fullmatch(r"[^\W\d_]\. ?(?:[^\W\d_]\. ?)?[^\W\d_][\w'’-]+", name.strip())) or (
        2 <= len(words) <= 4 and names.listed_first(words[0]) and all(re.fullmatch(r"[^\W\d_][\w'’.-]*", word) and word[0].isupper() for word in words))


def _level(claim: Claim, doubt: Doubt, some: Sequence[Excerpt], ours: Sequence[str], left: bool, chairs: Sequence[str], elsewhere: str, anothers: bool, more: str = "") -> tuple[str, str]:
    """How sure, and what is against more. "" for nobody."""
    if not doubt.person or doubt.now == "PAST" or doubt.house == "OTHER" or doubt.role == "PART":
        return "", ""
    spot = some[claim.number - 1]
    hits = {hit.kind for hit in find(fold(claim.job), *_LEADS, "directs", *_FOUNDED, "chairs", "by law", "answers for the site")}
    higher = names.clean(doubt.above.partition(" - ")[0])           # "the board of directors" is nobody
    above = higher and not any(names.one_person(higher, one) for one in (*chairs, claim.name))
    directs = "directs" in hits and any(post.whole and not post.fields for post in titles.posts(claim.job, ours)) or bool(_MD.search(claim.job))
    alone_at_the_top = bool(find(fold(claim.job), "only one of them"))           # above a CEO there is only a chair, who does not run it
    by_law = spot.kind == "law" and "by law" in hits          # "Vertreten durch": in law that is the managing director
    against = [why for no, why in (
        (doubt.house in ("GROUP", "MEMBER"), "the page speaks of a company of the same group"),
        (elsewhere, elsewhere),
        (doubt.house != "THIS", "the page does not make clear which company it speaks of"),
        (doubt.now != "YES", "nothing shows that it is so today"),
        (left, "a page may say that they have left"),
        (anothers, "the page may give this job to somebody else"),
        (more, f"the page says more: {more}"),
        (doubt.role == "FOUNDER", "a founder, and no page says who runs it now"),
        (doubt.role == "CHAIR" or claim.kind == "CHAIR", "chairs the board"),
        (not by_law and (doubt.role in ("LAW", "NONE") or claim.kind == "LAW"), "named, but not as the one in charge"),
        (above and not alone_at_the_top, "somebody else may stand above"),
        (not (by_law or directs or hits & set(_LEADS)), "no word for the top job is written"),
        (spot.kind == "news" and not spot.day and not spot.also, "only an article without a date says so"),
        (doubt.sure < 85, "the wording leaves a doubt"),
    ) if no]
    if not against:
        return SURE, ""
    return (LIKELY, against[0]) if doubt.sure >= 50 or _is_in_the_name(claim.name, ours) and doubt.role in ("LAW", "NONE", "FOUNDER", "TOP") else ("", "")


def _is_in_the_name(name: str, ours: Sequence[str]) -> bool:
    """Ann Lefevre at Lefevre Immobilier."""
    last = titles.slug(name.split()[-1])
    return len(last) >= 4 and any(last in one for one in ours)


def _shown(name: str, own: str = "") -> str:
    """The name in the letters of the page, `Jörg Müller` for "Jorg Muller". Where a page writes names in capitals only, or in small letters, as the model wrote it, or `ANN LEE` as Ann Lee."""
    there, letters = names.clean(own), re.sub(r"[\W\d_]", "", own)
    if there and WORD.findall(fold(there)) == WORD.findall(fold(name)):
        if 3 * sum(map(str.isupper, letters)) <= 2 * len(letters):
            name = there
        elif sum(map(str.isascii, there)) < sum(map(str.isascii, name)):
            name = there.title()                    # `JÖRG MÜLLER`, and the model wrote "Jorg Muller"
    return name.title() if (name.isupper() or name.islower()) and " " in name else name


_PROFILE = re.compile(r"https?://(?:[a-z]{2,3}\.)?linkedin\.com/in/([^/?#\s\"'<>]{3,150})", re.I)


def profile(name: str, sheet: Sheet) -> str:
    """The address on LinkedIn that this page links for this person: the only one there whose own words are their first and their last name. It is never opened."""
    words, found, others = names.spellings(name), [], 0
    for said, address, at in sheet.links:
        there = _PROFILE.match(address.strip())
        if there and there[1].lower() not in map(str.lower, found):
            its = [part for part in WORD.findall(fold(unquote(there[1]))) if not part.isdecimal()]
            if any({first, last} <= set(its) or len(first + last) > 4 and first + last in its for first, last in words):
                if _is_a_colleagues(name, its, (at,) if said else (at - 1, at), sheet):         # a picture has no line of its own
                    others += 1
                else:
                    found.append(there[1])
                if len(found) > 1 or others > 20:
                    return ""
    return f"https://www.linkedin.com/in/{found[0]}" if found else ""


def _is_a_colleagues(name: str, its: Sequence[str], rows: Sequence[int], sheet: Sheet) -> bool:
    """María García is not `jose-maria-garcia`: he stands in the box with this link, or somewhere on the page, or the address has a first name more than she has. `rows`: the lines beside the link."""
    mine = {word for way in (name, name.translate(TWO_LETTERS)) for word in WORD.findall(fold(way))}
    beside = [one for row in rows if 0 <= row < len(sheet.lines) for box in [_smallest(sheet, row)] if box for line in sheet.lines[slice(*box)] for one in [passages.person_in(line)] if one]
    hers = [one for one in beside if names.one_person(one, name) and not _has_a_first_name_more(WORD.findall(fold(one)), mine)]
    if hers and not (_has_a_first_name_more(its, mine) and any(_is_somebody(one) and set(its) <= set(WORD.findall(fold(one))) for one in beside if one not in hers)):
        return False
    if any(map(_is_somebody, beside)) or _has_a_first_name_more(its, mine):
        return True
    return not mine.issuperset(its) and any(map(set(its).issubset, _short_lines(tuple(sheet.lines))))


@lru_cache(maxsize=4)
def _short_lines(lines: tuple[str, ...]) -> list[frozenset[str]]:
    """The words of the lines that may be a name. Read once for a page, not once for every link on it."""
    return [frozenset(WORD.findall(fold(line))) for line in lines if len(line) <= 60]


def _has_a_first_name_more(words: Iterable[str], mine: set[str]) -> bool:
    return any(len(word) > 1 and word not in mine and names.listed_first(word) for word in words)


def _job_there(job: str, lines: Sequence[str]) -> str:
    """The job in the letters of the page, `CEO` where a model has written "ceo"."""
    for line in lines:
        plain, places = fold_with_places(line)
        there = re.search(rf"(?<![^\W_]){re.escape(fold(job))}(?![^\W_])", plain) if job else None
        if there:
            return line[places[there.start()]:places[there.end() - 1] + 1]
    return job


def _quote(spot: Excerpt, claim: Claim, is_hidden: Callable[[str], bool]) -> str:
    """The line with the name and the one with the job, 160 letters at most, and nothing of what stands around them: on a legal page that is where somebody lives. No words at all where they speak
    of somebody who asked not to be named."""
    there, way = _where(claim.name, spot.lines), _way(claim.job)
    if not there:
        return ""
    row, own = there
    rows = {row} if names.as_written(claim.name, spot.lines[row]) else {row, row + 1}
    jobs = _hers(way, claim.name, row, spot.lines) or [at for at, line in enumerate(spot.lines) if way.search(fold(line))]
    if jobs:
        rows.add(min(jobs, key=lambda at: abs(at - row)))
    lines = [spot.lines[at] for at in sorted(rows)]
    gap = max(rows) - min(rows) >= len(rows)
    if not jobs and way.search(fold(spot.head)):
        lines.insert(0, spot.head)
    if any(map(is_hidden, lines)):
        return ""
    found = way.search(fold(" | ".join(lines)))
    whats = [fold(own), found.group() if found else ""]
    return (" | ... | " if gap else " | ").join(proof.window(proof.without_private(line, whats), [what for what in whats if what], proof.QUOTED // len(lines)) for line in lines).strip(" |")


# Without a model.

def from_rules(website: str, company: str, reading: Reading, is_hidden: Callable[[str], bool] = lambda _: False) -> list[Person]:
    """The same by rules alone: they take only a card or a legal line that cannot be misread, so they find fewer people."""
    if reading.sheets and _is_taken(website, company, reading):
        return []
    label, home = website.partition(".")[0], reading.sheets[0][2] if reading.sheets else None
    ours = [name for name in dict.fromkeys((company, home.about.get("og:site_name", "") if home else "", label)) if name]
    seen = [one for kind, url, sheet in reading.sheets if kind != "news" or url in reading.new for one in _cut(reading, url, kind, sheet, ours)]          # an article without a date may be ten years old
    in_law = [name for name in (reading.called(), *registers.own_lines(reading.sheets)) if name]
    clear = rules.clear(seen, ours, lines=[line for _, _, sheet in reading.sheets for line in sheet.lines], in_law=in_law)
    crowd = Counter(one.passage.url for one in clear if _A_CEO.search(fold(one.title)))
    clear = [one for one in clear if crowd[one.passage.url] < 4]
    # "Responsable de la publication : Paul Blanc", and on his card "Responsable marketing".
    clear = [one for one in clear if one.rank <= len(titles.RUNS) or not any(card.who and names.surely_same(passages.person_in(card.who), one.name) and any(post.fields for line in card.lines for post in titles.posts(line)) for card in seen)]
    # A sentence speaks where no card and no legal page does: "Acme was founded in 2012 by Bo Ray" is history, and "Ann Lee, Executive Director" is there today.
    clear = [one for one in clear if not one.told] or clear
    stated = _for_machines(reading, ours)
    founders = [one.name for one in stated if fold(one.job) == "founder" or any(post.rank == "founded" for post in titles.posts(one.job))]
    clear = [one for one in clear if one.passage.kind == "team" or not founders or not _is_a_founder_only(one) or any(names.same(one.name, other) for other in founders)
             or bool(find(fold(one.passage.head), "our own people"))]            # the co-founder who stands on our front page, and is none of our founders, is a customer
    people, torn = proof.settle(clear, [one for one in seen if one.kind != "news"], ours, in_law)
    named = [one for one in people if one.rank]
    if not torn and all(one.told for one in named):             # nor does a list for machines, which may still have the founder who died
        people += [one for one in stated if not any(names.same(one.name, other.name) for other in people)]
    leaders = _in_line([one for one in people if one.rank], seen, {url: sheet for _, url, sheet in reading.sheets})
    chiefs = {one.passage.url for one in leaders if (proof.is_the_chief(one.job) or "co-ceo" in fold(one.job)) and proof.is_at_home(one)}
    if chiefs:
        leaders = [one for one in leaders if not proof.is_a_guest(one)]                 # beside our CEO "Dana Cole, Co-Founder" under "Board of Directors" has founded another company
        leaders = [one for one in leaders if one.passage.url in chiefs or fold(one.title).strip(" :") not in listed("owns")]             # and "Owner: Bo Ray" on another page looks after a task
    pages, in_office = {url: sheet for _, url, sheet in reading.sheets}, [one for one in leaders if fold(one.title) == "executive director"]
    if in_office and not any(_is_on_the_board(one, pages) for one in in_office):             # she runs the house, and the president of its board does not
        leaders = [one for one in leaders if fold(one.title).strip(" :") not in ("president", "director", "founder", "co-founder") or not _is_on_the_board(one, pages)]
    grades = [one for one in leaders if _A_GRADE.search(fold(one.title))]
    if len(grades) > 1:                         # one "Principal Consultant" has the firm, and two of them work for it
        leaders = [one for one in leaders if one not in grades]
    if len(leaders) > 3 and titles.RUNS[(leaders[0].rank - 1) % len(titles.RUNS)] == "directs":
        return []                               # one or two plain directors run a small firm, a row of them runs nothing
    texts, leaders = [sheet.lines for _, _, sheet in reading.sheets], leaders[:MOST_LEADERS]
    if torn:                                    # the third in rank is not the answer where two are called the chief; the first of them on the page may be
        leaders = [one for one in torn if names.is_known(one.name) or any(names.same(one.name, other.name) for other in clear)]
    lands = {url: (sheet, _lands_of(sheet)) for url, sheet in ((url, sheet) for _, url, sheet in reading.sheets) if _is_global(website) and any(one.passage.url == url for one in leaders)}
    leaders = [one for one in leaders if one.passage.url not in lands or not _is_of_one_land(one, *lands[one.passage.url], titles.slug(f"{company} {website}"))]
    left = {one.name for one in leaders if gone.has_gone(one.name, texts, ours)}
    stay = [one for one in leaders if one.name not in left]
    if stay and not proof.is_the_chief(stay[0].job) and any(proof.is_the_chief(one.job) and (one.rank < 4 or stay[0].rank > len(titles.RUNS)) for one in leaders if one.name in left):
        return []                               # and neither is whoever comes after a chief who has left
    but = "several are called the chief" if torn else _leads_away(website, reading) if not company else ""
    if stay and all({post.rank for post in titles.posts(one.title)} & set(titles.RUNS) == {"founded"} for one in stay):
        if not any(one.passage.kind == "team" or find(fold(one.passage.head), "our own people") or not _is_a_founder_only(one) for one in stay) and _is_old(reading, all(one.told or one.passage.kind == "data" for one in stay)):
            return []                           # a house from 1943, and nobody shows its founder among the crew
        but = but or "a founder, which does not say who runs it now"           # the rules cannot know what all pages say
    if stay and stay[0].passage.kind == "news":
        but = but or "only their news says so"  # and somebody else may have come since: no list of words finds every way to say it
    sheets = {url: sheet for _, url, sheet in reading.sheets}
    return [Person(_shown(one.name), _of_one(one.job), LIKELY, (Proof(one.passage.url, "" if any(map(is_hidden, one.passage.lines)) else one.words),), BY_RULES + (f"; {but}" if but else ""), profile(one.name, sheets[one.passage.url])) for one in stay]


def _is_a_founder_only(one: proof.Found) -> bool:
    return {post.rank for post in titles.posts(one.title)} == {"founded"}           # "Vertreten durch" holds no post at all, and whoever stands behind it is no founder


#: "Est. 1978", "Family owned since 1965", "Fondée à Lyon en 1974".
_FROM_THE_START = re.compile(r"\b(?:founded|established|estd?|started|since|seit|gegrundet|fondee?|depuis|fundad[ao]|desde|fondat[ao]|dal|opgericht|sinds|grundat|sedan|grundlagt|grunnlagt|siden|zalozon[ay]|od|zalozeno)\b[^|]{0,40}?\b1[89]\d\d\b")
_ITS_DATE = re.compile(r'"foundingDate"\s*:\s*"?1[89]\d\d')
#: "A family firm in the third generation". Not "our third generation of pumps".
_FOR_GENERATIONS = re.compile(r"famil.{0,60}\b(?:second|third|fourth|fifth|[2-6](?:nd|rd|th|\.|e|eme)|zweite|dritte|vierte|deuxieme|troisieme|quatrieme|segunda|tercera|cuarta|seconda|terza|quarta|tweede|derde|vierde|andra|tredje|fjarde)[rnms]?[ -]gener")


#: A short line that is "Since 1987" and nothing else, or has a year in which she can hardly have begun: "Family owned since 1965".
_OF_THE_HOUSE = re.compile(rf"{_FROM_THE_START.pattern}\W*$|.*\b1(?:8\d|9[0-7])\d\b")


def _is_old(reading: Reading, by_any_line: bool) -> bool:
    """The website gives a year before 2000 as its beginning, or speaks of generations. Where the founder stands on a card only a short sign counts, "Est. 1978", and no line about somebody:
    "Ann has designed gardens since 1998, and she opened Acme in 2012", "Photographer since 1996"."""
    longest = 300 if by_any_line else 45
    return any(any(map(_ITS_DATE.search, sheet.data)) or any((by_any_line or _OF_THE_HOUSE.match(line)) and _FROM_THE_START.search(line) or _FOR_GENERATIONS.search(line) for line in map(fold, sheet.lines) if 6 <= len(line) <= longest and re.search(r"1[89]\d\d|gener", line))
               for kind, _, sheet in reading.sheets if kind != "news")


def _cut(reading: Reading, url: str, kind: str, sheet: Sheet, ours: Sequence[str]) -> list[passages.Passage]:
    """The passages of a page. They are cut once, though the rules are asked after every page."""
    if url not in reading.cut:
        reading.cut[url] = passages.passages(url, _FOR_RULES.get(kind, kind), sheet, ours)
    return reading.cut[url]


def _for_machines(reading: Reading, ours: Sequence[str]) -> list[proof.Found]:
    """The founders and the chiefs whom the pages name in schema.org, where a search engine reads them."""
    mine, home = [letters for one in (*ours, reading.called()[:200]) for letters in [titles.slug(one)] if len(letters) > 2], registrable(reading.front)

    def is_ours(name: str, url: str) -> bool:
        letters, words = titles.slug(name), WORD.findall(fold(name))
        begins = {"".join(words[:size]) for size in range(1, 6)}               # "Acme Pumps Ltd" is Acme, "Novartis" is not nova.com
        return any(letters == one or min(len(letters), len(one)) >= 4 and (one in begins or one.startswith(letters)) for one in mine) or bool(url) and not name and registrable(url) == home

    found: list[proof.Found] = []
    for _, url, sheet in reading.sheets:
        for name, job in evidence.stated(sheet, is_ours)[:200]:
            rank, before = titles.leads(job, ours), next((one for one in found if names.same(name, one.name)), None)
            if not names.is_known(name) and any(titles.slug(name).startswith(one) for one in mine):
                continue                        # "Acme Pumps": the plugin asked for the founder, and somebody has typed the company
            if rank and (not before or rank < before.rank):         # "Founder" on the front page, and "Founder & CEO" on that of the crew
                found = [one for one in found if one is not before]
                found.append(proof.Found(name, titles.alone(job), passages.Passage(url, "data", (f"{name} | {job}",), who=name), job, rank, f"{name} / {job}"))
    return found


#: Beside the founder these run a part of it with him, or work for him: "Juniorchef", "General Manager", "Co-Owner", "Delägare"; and "Seniorchefin" is his wife.
_NO_HEIR = re.compile(r"junior|senior|manager|\bgm\b|betriebsleit|bedrijfsleid|bedriftsled|driftsled|styrer|mudur|yonetici|\bco[- ]|\bcopro|\bmit(?:inhaber|eigentumer)|\bmede|\bmedindeh|\bdelagare|\bcontitol|\bwspol|\bspolu|\btarstul|\bsuvlas|\bsolast|\bспів")


def _rows(sheet: Sheet, one: proof.Found) -> tuple[range, int, int]:
    """The smallest box that holds the name and the job, and the first and the last line of both."""
    near = range(max(0, one.passage.at - 4), min(len(sheet.lines), one.passage.at + 5))
    rows = [one.passage.at, *(at for at in near if sheet.lines[at] in one.passage.lines)] if one.passage.who else [one.passage.at]
    first, last = min(rows), max(rows)
    box = min((box for box in sheet.boxes if box[0] <= first and last < box[1]), key=lambda box: box[1] - box[0], default=(first, last + 1))
    return range(box[0], min(box[1], len(sheet.lines))), first, last


def _firm_in(title: str) -> str:
    """"acme service gmbh" of "Geschäftsführerin Acme Service GmbH", folded. "" where no legal form stands."""
    plain = fold(title)
    ends = [hit.end for hit in find(plain, "legal forms")][:1]
    starts = [hit.end for hit in find(plain, *titles.RUNS, "at") if ends and hit.end < ends[0]][-1:] or [0]
    return plain[starts[0]:ends[0]].strip(" ,;:|-–—") if ends else ""


def _praises(sheet: Sheet, one: proof.Found) -> bool:
    """Above his name stands a sentence: "Working with them changed our business.", "Highly recommended!". Right below the title of the one before it is about that one."""
    card, first, _ = _rows(sheet, one)
    start = card.start if len(card) > 2 else 0
    for at in range(first - 1, max(start, first - 4) - 1, -1):
        line = sheet.lines[at]
        if len(line) <= 60 and (passages.person_in(line) or titles.posts(line)) or any(at == head for head, _ in sheet.heads):
            return False
        if len(line) >= 26 or re.search(r"\w[.!]$", line):
            return at == start or not titles.posts(sheet.lines[at - 1])
    return False


_A_BUTTON = re.compile(r"(?:read|view|see|learn|find|get|book|call|contact|more|mehr|weiter|profil|kontakt|termin|lire|voir|en savoir|contacter|leer|ver|mas|leggi|scopri|contatta|lees|meer|las mer|les mer|czytaj|wiecej|e-?mail|linked-?in|instagram|facebook|bio)\b")


def _has_a_shop(sheet: Sheet, one: proof.Found) -> bool:
    """Below his job stands a name: "Bella Pizza", "Dallas"."""
    card, _, last = _rows(sheet, one)
    below = sheet.lines[last + 1] if last + 1 in card else ""
    return 2 < len(below) <= 40 and below[0].isupper() and not re.search(r"\d|@|[.!?:]$", below) and not _A_BUTTON.match(fold(below)) and not titles.posts(below) and not passages.person_in(below) and not find(fold(below), "fields", "other fields", "beside a job", "tells of somebody", "small words")


_A_GRADE = re.compile(r"\bprincipal (?:consultant|photographer|instructor|trainer)\b")
#: Four of them on one page are speakers, customers or guests.
_A_CEO = re.compile(r"\b(?:ceo|chief executive|director general|directeur general|pdg)\b")


def _is_on_the_board(one: proof.Found, pages: Mapping[str, Sheet]) -> bool:
    """The last heading above that is no title and no name is that of a board."""
    above = (text for at, text in reversed(pages[one.passage.url].heads) if at <= one.passage.at)
    return next((passages.is_a_board(text) for text in above if passages.is_a_board(text) or not titles.posts(text) and not passages.person_in(text)), False)


def _in_line(leaders: Sequence[proof.Found], seen: Sequence[passages.Passage], sheets: Mapping[str, Sheet]) -> list[proof.Found]:
    """The surest first. Beside an owner or a director of the same family, whoever only founded the company is the father; an owner with another name may be a customer ("Owner", "Bella Pizza"),
    somebody with a licence for Dallas, or a partner. Where the legal page names somebody, a managing director whom it does not name is one of another company, "Our partners: ... Geschäftsführer:
    Bo Ray", or a partner in a daughter; but whoever is "Geschäftsführer" on our own team page is ours: the imprint may be old, or that of the web agency. Of eight with one title on the team page
    those come first whom the legal page names as well. And a practice manager runs the practice where no dentist says so."""
    ranks = {kind: at for at, kind in enumerate(titles.RUNS, 1)}
    by_law = [fold(one.text) for one in seen if one.kind == "law"]
    has_others = any(one.passage.kind == "law" and one.rank <= ranks["managing"] for one in leaders)
    law = [fold(line) for url in dict.fromkeys(one.url for one in seen if one.kind == "law") for line in sheets[url].lines if len(line) <= 200] if has_others else []

    def is_of_one_crew(one: proof.Found, other: proof.Found) -> bool:
        """Side by side under "Our team", the only owner, with no shop of his own and no praise in his card: then he is no customer and has no licence for Dallas, but has bought it."""
        head, is_the_only_one = fold(one.passage.head), sum(third.rank == ranks["owns"] for third in leaders) == 1
        return (one.passage.url, one.passage.head) == (other.passage.url, other.passage.head) and (head in listed("page team") or bool(find(head, "our own people"))) and is_the_only_one and not (
            _praises(sheets[other.passage.url], other) or _has_a_shop(sheets[other.passage.url], other) and not _has_a_shop(sheets[one.passage.url], one))

    def is_of_ours(one: proof.Found) -> bool:
        """And no customer below the crew, nor "Geschäftsführerin Acme Service GmbH", who runs a sister of ours: the legal page does not know that company."""
        its = [text for text in (_firm_in(one.title), _firm_in(one.passage.head)) if text]
        return (one.passage.kind == "team" or bool(find(fold(one.passage.head), "our own people"))) and all(any(text in line for line in law) for text in its) and not _praises(sheets[one.passage.url], one)

    named = {one.name for one in leaders if one.rank <= ranks["managing"] and any(names.written(one.name).search(text) for text in by_law)}
    named_here = {one.rank for one in leaders if one.name in named and is_of_ours(one)}

    def place(one: proof.Found) -> float:
        if fold(one.job) == "practice manager":
            return len(titles.RUNS) + 1
        if one.rank == ranks["founded"] and all(post.rank == "founded" for post in titles.posts(one.title)):
            heirs = [other.rank for other in leaders if other.rank in (ranks["owns"], ranks["directs"]) and not _NO_HEIR.search(fold(other.title))
                     and (names.one_family(one.name, other.name) or other.rank == ranks["owns"] and is_of_one_crew(one, other))]
            return max(heirs, default=one.rank) + .5 * bool(heirs)
        if one.rank > ranks["managing"] or proof.is_the_chief(one.job) or one.name in named:             # "our CEO, Ann Lee" in the text, and "Founder" on her card: before the other founders, behind today's chief
            return one.rank - .5 * (one.rank == ranks["founded"] and proof.is_the_chief(one.job))
        if has_others and not (is_of_ours(one) and (one.rank == ranks["runs"] or "managing director" in fold(one.job))):
            return ranks["managing"] + .5
        return one.rank + .25 * (one.rank in named_here)

    return sorted(leaders, key=place)


def _is_global(website: str) -> bool:
    """The address of a land means its own company."""
    return len(website.rpartition(".")[2]) > 2 or website.endswith((".eu", ".io", ".co", ".ai", ".me"))


def _lands_of(sheet: Sheet) -> dict[int, set[str]]:
    """The lines with the legal form of a company, and the lands each of them names."""
    return {at: {fold(line)[hit.start:hit.end] for hit in find(fold(line), "lands")} for at, line in enumerate(sheet.lines)
            if len(line) <= 110 and (find(fold(line), "legal forms") or "m.b.h" in fold(line).replace(" ", ""))}


def _is_of_one_land(one: proof.Found, sheet: Sheet, legal: dict[int, set[str]], ours: str) -> bool:
    """"Acme Österreich GmbH", and below it "Geschäftsführer: Ann Lee": on a page with the companies of three lands she runs that of hers."""
    if one.passage.who and ":" not in one.passage.who.partition(one.name)[0] or len(set().union(*legal.values())) < 3:             # "Ann Lee: CEO" in a list is the card of a person, "Geschäftsführer: Ann Lee" is a legal line
        return False
    here = next((at for at in range(one.passage.at, min(one.passage.at + 14, len(sheet.lines))) if names.as_written(one.name, sheet.lines[at])), one.passage.at)
    above = next((legal[at] for at in range(here - 1, max(-1, here - 17), -1) if at in legal), set())
    return bool(above) and not any(titles.slug(land) in ours for land in above)


_WHOSE = re.compile(r"^(?:(?:is|ist|est|es|è|é|jest|är|er)\s+)?(?:our|the|an?|unsere?|der|die|notre|nuestr[oa]|noss[oa]|(?:il |la )?nostr[oa]|onze|vår|vores|nasz[a]?)\s+(?=\S)", re.I)


def _of_one(job: str) -> str:
    """"Our founders", and under it their names: each of them is a Founder. And "our Managing Director" is one."""
    job = re.sub(r"(?<=[^\W\d_]{4})\.$", "", _WHOSE.sub("", job))
    for ending in ("s", "es"):                  # "Fundadores"; not "Founder & Partner Emeritus"
        one = job.removesuffix(ending)
        last = one.split()[-1:]
        if one != job and last and any(hit.end == len(fold(last[0])) for hit in find(fold(last[0]), *titles.RUNS)):
            return one[:1].upper() + one[1:]
    return job


_FOR_RULES = {"order": "about", "person": "team", "contact": "about", "signed": "about"}
