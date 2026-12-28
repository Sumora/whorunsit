"""Without a model: only what cannot be misread.

A model understands a sentence. Rules do not, so they take nothing but a clear card (one name and one leading job in one box or in neighbouring lines)
and what a legal page says in its fixed words ("Geschäftsführer: Ann Lee, Bo Ray"). They find fewer people than a model does, and that is right:
nobody is better than somebody wrong.
"""
from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from functools import lru_cache

from . import names, titles
from .passages import BY_LAW, Passage, person_in
from .proof import Found, prove
from .words import WORD, find, fold, fold_with_places, listed

_PAGES = ("team", "law", "about", "home")
_NEXT = re.compile(r"\s*(?:[,|/&;]|\b(?:und|and|et|y|e|og|och|en|i|a|ir|un|si|и|та|και)\b)\s*")
_RIGHT_BEHIND = re.compile(r"\s*(?:,|\s[-–—]|\()\s*([^,.;:()|]{3,80})")
_FURTHER = re.compile(r"\s[-–—]\s|[(:@]|\s\d")


def clear(passages: Sequence[Passage], ours: Sequence[str], want: titles.Wanted | None = None) -> list[Found]:
    """Everybody whom the pages name beyond doubt with a job that leads the company, or with the one that was asked for."""
    cards = [one for one in sorted(passages, key=lambda one: one.score) if one.kind in _PAGES]
    found: list[Found] = []
    for passage in cards:
        for name, job in _named(passage, ours):
            one = prove(passage, name, job, ours)
            if not one or not (titles.holds(one.title, want, ours) if want else one.rank) or any(names.same(one.name, other.name) for other in found):
                continue
            says_ours = any(len(name) > 3 and fold(name) in fold(one.title) for name in ours)
            under_ours = bool(find(fold(passage.head), "our own people"))
            like_the_others = passage.who and (under_ours or passage.among_others)
            is_somebody = names.is_known(one.name) and not re.search(r"\bpartita iva\b", fold(one.name)) or (not _is_a_company(one, ours) and not _is_a_label(one.name) and (like_the_others or passage.kind == "law" and f"{job}:" in passage.text.replace(" :", ":")))
            # Customers speak on a front page, so there something has to say that somebody is one of ours.
            at_home = passage.kind != "home" or under_ours or says_ours or WORD.findall(fold(one.name))[-1] in fold(" ".join(ours))
            if is_somebody and at_home and (says_ours or not passage.others):
                found.append(one)
    return found


def _is_a_company(one: Found, ours: Sequence[str]) -> bool:
    """"Publisher: Acme Foods, a limited company" has the shape of a name."""
    behind = one.passage.text.partition(one.name)[2][:60]
    return any(titles.slug(one.name).startswith(titles.slug(name)[:5]) or titles.slug(name) in map(titles.slug, one.name.split()) for name in ours) or bool(find(fold(behind), "legal forms", "organisations"))


#: What legal pages write with capitals: "Numéro de TVA", "Partita Iva", "Kapitał Zakładowy".
_LABELS = re.compile(r"\b(?:numero|numer|nummer|number|code|codice|codigo|registr[eo]|register|partita|raison|razon|ragione|vat|tva|iva|btw|mva|ust|mwst|siret|siren|rcs|naf|ape|postale?|capital|kapital|siege|sede|siedziba|sidlo|cislo|szam|"
                     r"cegjegyzek|nip|regon|krs|oib|cif|nif|cnpj|telephone|telefon\w?|phone|fax|e?mail|adresse?|address|direccion|indirizzo|website|webseite|internet|datenschutz|privacy|cookies?|copyright|gesmbh|filial\w*|consiliul\w*)\b")


@lru_cache(maxsize=1)
def _words_of_a_menu() -> frozenset[str]:
    return frozenset(word for kind in ("team", "order", "about", "law", "contact", "news") for phrase in listed(f"page {kind}") for word in phrase.split() if len(word) > 4)


def _is_a_label(name: str) -> bool:
    """Two words with capitals of which neither is a first name we know: on a legal page and in a menu that is mostly no person, "Zarząd Przedsiębiorstwa", "Improving Lives"."""
    words = WORD.findall(fold(name))
    return bool(_LABELS.search(fold(name))) or not _words_of_a_menu().isdisjoint(words) or bool(re.fullmatch(r"[a-z]{4,}ing", words[0]))


def _named(passage: Passage, ours: Sequence[str]) -> Iterator[tuple[str, str]]:
    """Names and jobs, as this passage pairs them."""
    if passage.who:
        name = person_in(passage.who)
        yield from ((name, line) for line in passage.lines if name and titles.posts(line))
    elif passage.everybody:
        job = "".join(passage.lines[0][hit.start:hit.end] for hit in find(fold(passage.lines[0]), *titles.RUNS)[:1])
        yield from ((person_in(line), job) for line in passage.lines[1:] if person_in(line))
    elif passage.kind == "law":
        for at, line in enumerate(passage.lines):
            yield from _by_law(passage.lines, at, line)
    else:
        for piece in passage.text.split("|") if passage.text.count("|") > 1 else ():    # "Acme Inc. | Reg. No. 123 | CEO Ann Lee", the footer of a Korean page
            name = person_in(piece.strip()) if len(piece) <= 60 else ""
            if name:
                yield name, piece.replace(name, " ").strip()
        for name in names.names_in(passage.text):       # "Ann Lee, founder of Acme, says": a sentence that names the company itself
            job = _RIGHT_BEHIND.match(passage.text.partition(name)[2])
            if job and any(len(own) > 3 and fold(own) in fold(job[1]) for own in ours):
                yield name, job[1]


def _by_law(lines: Sequence[str], at: int, line: str) -> Iterator[tuple[str, str]]:
    """"Vertreten durch: Ann Lee und Bo Ray", "Directeur de la publication : Ann Lee", or the names in the lines below."""
    plain, places = fold_with_places(line)
    for hit in find(plain, *titles.RUNS, *BY_LAW, "others on a legal page", "chairs", "helps", "deputy"):
        if hit.kind not in (*titles.RUNS, *BY_LAW):
            continue
        job, behind = line[places[hit.start]:places[hit.end - 1] + 1], line[places[hit.end - 1] + 1:]
        here = list(_people(behind.rpartition(":")[2] if ":" in behind else behind))
        for below in lines[at + 1:at + 5] if not here else ():
            there = list(_people(below))
            if here and not there or not here and find(fold(below), "legal forms", "organisations", "by law", *titles.RUNS):
                break
            here += there
        yield from ((name, job) for name in here)


def _people(text: str) -> Iterator[str]:
    """A row of names, until something else comes: "Ann Lee, Bo Ray (CEO), Main Street 1"."""
    for piece in _NEXT.split(text[:300]):
        name = person_in(_FURTHER.split(piece)[0].strip())
        if name:
            yield name
        elif piece.strip() and not find(fold(piece), "beside a job", "behind a name", "before a name", *titles.RUNS):
            return
