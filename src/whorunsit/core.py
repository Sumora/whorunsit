"""Who on these pages runs the company?

    reading.py     the few pages of a website that usually say it
    evidence.py    of these the lines around a word for a job
    ask.py         one question to a small model about those lines, and one to a sceptic about its answer, or
    rules.py       without a model only what cannot be misread
    here           nothing is believed that does not stand there letter for letter; and how sure that makes us
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Protocol

from . import ask, evidence, gone, names, passages, proof, registers, rules, titles
from .ask import Claim, Doubt
from .evidence import Excerpt
from .reading import Reading
from .registers import Officer
from .removed import registrable
from .words import WORD, find, fold

SURE, LIKELY = "sure", "likely"
CHECKED = 2                     # so many of the first model's people the sceptic is asked about, until one stands
_LEADS = ("runs", "managing", "presides", "owns")
_MD = re.compile(r"(?:^|& ?|and |, ?|/ ?)MD$")
_FOUNDED = ("founded", "founded by", "shares")


class Asks(Protocol):
    """Anything that answers a question."""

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


def from_site(website: str, company: str, reading: Reading, model: Asks) -> list[Person] | None:
    """Whoever runs the company, the surest first. None when the model gave no answer."""
    some, called = evidence.best(reading.found), reading.identity()
    if not some or _is_taken(website, company, reading):
        return []
    said = model.ask(*ask.who(website, company, called, some))
    claims = ask.picked(said, len(some)) if said is not None else None
    if claims is None:
        return None
    proven = _once(one for one in (_as_written(claim, some) for claim in claims) if one)
    ours = [titles.slug(one) for one in (company, website.partition(".")[0]) if one]
    pages = [sheet.lines for _, _, sheet in reading.sheets]
    label = registrable(reading.front).partition(".")[0]
    elsewhere = _is_a_member(company, [*called, label, *(" ".join((*one.lines, one.head)) for one in some)], [label, *(line for lines in pages for line in lines)],
                              registrable(website).partition(".")[0] != label)
    people: list[Person] = []
    for claim in _in_order(proven)[:CHECKED]:
        left = gone.has_gone(claim.name, pages, ours)
        if left and some[claim.number - 1].kind not in ("team", "order"):
            continue
        about = _about(claim, proven, some)
        said = model.ask(*ask.doubt(website, company, called, Claim(about.index(some[claim.number - 1]) + 1, claim.name, claim.job, claim.kind), about))
        doubt = ask.doubted(said) if said is not None else None
        if doubt is None:
            return None if not people else people
        level, but = _level(claim, doubt, some, ours, left, [one.name for one in proven if one.kind == "CHAIR"], elsewhere)
        if level == SURE:
            said = model.ask(*ask.last(website, company, reading.sheets[0][2].lines, claim, some))
            but = ask.mistake(said) if said is not None else None
            if but is None:
                return None if not people else people
            level = "" if but == ask.MISTAKES["TEMPLATE"] else LIKELY if but else SURE
        if level:
            spot = some[claim.number - 1]
            people.append(Person(_shown(claim.name), claim.job, level, (Proof(spot.url, _quote(spot, claim)), *(Proof(url, "") for url in spot.also[:2])), but))
        if level == SURE:
            break
    return sorted(people, key=lambda one: one.level != SURE)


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


def with_register(people: Sequence[Person], some: Sequence[Officer], company: str) -> list[Person]:
    """The register as a second witness, or the only one. One or two who run the company by law, or its registered manager, are as good as the company's word;
    a longer row, or the board alone, is only a hint."""
    chiefs = [one for one in some if one.chief]
    found: list[Person] = []
    for person in people:
        officer = next((one for one in (*chiefs, *some) if names.same(one.name, person.name)), None)
        if not officer:
            found.append(person)
            continue
        spot = Proof(officer.url, f"{officer.name} | {officer.job} | {officer.register}")
        is_sure = person.level == SURE or officer.chief and registers.is_theirs(officer, company)
        found.append(replace(person, job=person.job or officer.job, level=SURE if is_sure else LIKELY, but="" if is_sure else person.but, pages=(*person.pages, spot)))
    if not any(one.level == SURE for one in found):
        for officer in chiefs or some[:1]:
            if not any(names.same(officer.name, one.name) for one in found):
                but = ("the register speaks of another company of the same website" if not registers.is_theirs(officer, company) else
                       "one of several who stand for it in law" if len(chiefs) > 2 else "" if officer.chief else "only the board stands in the register")
                found.append(Person(officer.name, officer.job, LIKELY if but else SURE, (Proof(officer.url, f"{officer.name} | {officer.job} | {officer.register}"),), but))
    return sorted(found, key=lambda one: one.level != SURE)


def _once(claims: Iterable[Claim]) -> list[Claim]:
    found: list[Claim] = []
    for claim in claims:
        if not any(names.same(claim.name, other.name) for other in found):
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
    not write is struck out, unless it is the plain word for what the page says otherwise ("founded in 2013 by")."""
    turned = re.fullmatch(r"([^\W\d_][^,]{1,30}), ([^\W\d_][^,.]{1,20})", claim.name)
    name = names.clean(claim.name) or (" ".join(claim.name.split()) if _may_be_one(claim.name) else "")
    if turned and names.listed_first(turned[2].split()[0]):
        name = names.clean(f"{turned[2]} {turned[1]}")
    if not name:
        return None
    way, job = names.written(name), WORD.findall(fold(claim.job))
    order = (claim.number - 1, *range(len(some)))
    there = [at for at in order if way.search(_plain(some[at]))]
    for at in there:
        if _stands(job, _plain(some[at])) or _stands(job, fold(some[at].head)):
            return Claim(at + 1, name, claim.job, claim.kind)
    if there and claim.kind == "FOUNDER":
        for at in there:
            hit = next(iter(find(_plain(some[at]), "founded", "founded by", "shares")), None)
            if hit:
                return Claim(at + 1, name, "founder", claim.kind)
    return Claim(there[0] + 1, name, "", "ALONE") if there else None


def _plain(one: Excerpt) -> str:
    """The folded words of an excerpt without the bars: a name may stand on two lines."""
    return fold(" ".join(one.lines))


def _may_be_one(name: str) -> bool:
    """`M. Akbari`, and `Johannes Kaufmann`, whose family name is a word for a job: the sceptic will look at it."""
    words = name.split()
    return bool(re.fullmatch(r"[^\W\d_]\. ?(?:[^\W\d_]\. ?)?[^\W\d_][\w'’-]+", name.strip())) or (
        2 <= len(words) <= 4 and names.listed_first(words[0]) and all(re.fullmatch(r"[^\W\d_][\w'’.-]*", word) and word[0].isupper() for word in words))


def _stands(job: Sequence[str], plain: str) -> bool:
    there = " ".join(WORD.findall(plain))
    words = " ".join(job)
    return bool(words) and (words in there or len(words) > 12 and all(f" {word}" in f" {there}" for word in job))


def _level(claim: Claim, doubt: Doubt, some: Sequence[Excerpt], ours: Sequence[str], left: bool, chairs: Sequence[str], elsewhere: bool) -> tuple[str, str]:
    """How sure, and what is against more. "" for nobody."""
    if not doubt.person or doubt.now == "PAST" or doubt.house == "OTHER" or doubt.role == "PART":
        return "", ""
    spot = some[claim.number - 1]
    hits = {hit.kind for hit in find(fold(claim.job), *_LEADS, "directs", *_FOUNDED, "chairs", "by law", "answers for the site")}
    higher = names.clean(doubt.above.partition(" - ")[0])           # "the board of directors" is nobody
    above = higher and not any(names.same(higher, one) for one in (*chairs, claim.name))
    directs = "directs" in hits and any(post.whole and not post.fields for post in titles.posts(claim.job, ours)) or bool(_MD.search(claim.job))
    alone_at_the_top = bool(find(fold(claim.job), "only one of them"))           # above a CEO there is only a chair, who does not run it
    by_law = spot.kind == "law" and "by law" in hits          # "Vertreten durch": in law that is the managing director
    against = [why for no, why in (
        (doubt.house in ("GROUP", "MEMBER"), "the page speaks of a company of the same group"),
        (elsewhere, "the website is that of the whole group"),
        (doubt.house != "THIS", "the page does not make clear which company it speaks of"),
        (doubt.now != "YES", "nothing shows that it is so today"),
        (left, "a page may say that they have left"),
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


def _shown(name: str) -> str:
    """`ANN LEE` -> Ann Lee"""
    return name.title() if name.isupper() and " " in name else name


def _quote(spot: Excerpt, claim: Claim) -> str:
    """The words around the name, 160 letters at most."""
    text = spot.text
    at = max(0, fold(text).find(WORD.findall(fold(claim.name))[0]))
    begin = max(0, at - 60)
    return (text[begin:begin + 160].partition(" ")[2] if begin else text[:160]).strip(" |")


# Without a model.

def from_rules(website: str, company: str, reading: Reading) -> list[Person]:
    """The same by rules alone: they take only a card or a legal line that cannot be misread, so they find fewer people."""
    if reading.sheets and _is_taken(website, company, reading):
        return []
    label, home = website.partition(".")[0], reading.sheets[0][2] if reading.sheets else None
    ours = [name for name in dict.fromkeys((company, home.about.get("og:site_name", "") if home else "", label)) if name]
    seen = [one for kind, url, sheet in reading.sheets for one in passages.passages(url, _FOR_RULES.get(kind, kind), sheet, ours)]
    people, torn = proof.settle(rules.clear(seen, ours), seen, ours)
    leaders = sorted((one for one in people if one.rank), key=lambda one: one.rank)
    if len(leaders) > 3 and titles.RUNS[(leaders[0].rank - 1) % len(titles.RUNS)] == "directs":
        return []                               # one or two plain directors run a small firm, a row of them runs nothing
    texts = [sheet.lines for _, _, sheet in reading.sheets]
    return [Person(_shown(one.name), one.job, LIKELY, (Proof(one.passage.url, one.words),), "found by rules alone")
            for one in leaders if not gone.has_gone(one.name, texts, ours)]


_FOR_RULES = {"order": "about", "person": "team", "contact": "about", "signed": "about"}
