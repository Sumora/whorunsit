"""People who asked not to be named.

`removed.txt` lists them, not by name but by a fingerprint of name and company. Before a name is shown, `is_removed` asks
that list. It rather leaves out somebody of nearly the same name than name somebody who asked not to be.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Iterable
from functools import lru_cache
from importlib import resources
from itertools import chain, combinations, product
from urllib.parse import urlsplit

from .web import network_name

#: Words around a name that are no part of it. They are left out only where two others remain, so that nobody loses a name.
_TITLES = re.compile("dr|prof(essor)?|mrs?|ms|miss|mx|sir|dame|lord|lady|herr|frau|dipl|ing|mag|drs|ir|mgr|bc|mudr|judr|dott|avv|arch|lic|"
                     "ph|phd|dphil|mba|msc|bsc|sc|llm|llb|cpa|cfa|cma|acca|esq|jr|sr|ii|iii|iv")
_PLAIN = str.maketrans({"ß": "ss", "æ": "ae", "œ": "oe", "ø": "o", "đ": "d", "ł": "l", "ı": "i", "þ": "th", "ð": "d"})
_TWO_LETTERS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ø": "oe", "å": "aa"})
#: Chinese, Japanese and Korean names are written with a space or without one.
_EASTERN = re.compile("[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+")
#: Nobody can register `co.uk`, so with `acme.co.uk` three words count.
_SHARED = re.compile("ac|com?|edu|gob?|gou?v|gv|id|ltd|me|mil|net?|nom|org?|plc|sch")


def fingerprint(name: str, domain: str) -> str:
    """The line of `removed.txt` for one person at one company: the first 32 characters of the SHA-256 of
    `whorunsit|ann lee|acme.com`. The name stands there in plain small letters, its words sorted, without titles and
    initials. This rule must never change: the lines that are in the file could no longer be found."""
    return _print(map(_plain, _words(name)), registrable(domain))


def is_removed(name: str, domain: str) -> bool:
    """Did this person ask not to be named at this company? When `Ann Lee` has asked, `Ann Marie Lee, MA` is recognised
    too, and `Joerg Mueller` when `Jörg Müller` has."""
    asked, company, words = _fingerprints(), registrable(domain), _words(name)[:6]
    for some in chain.from_iterable(combinations(words, n) for n in range(1, len(words) + 1)) if asked else ():
        if len(some) == 1 < len(words) and not _EASTERN.match(some[0]):
            continue                    # "Ann" alone is not yet Ann Lee
        if any(_print(spelled, company) in asked for spelled in product(*map(_spellings, some))):
            return True
    return False


def registrable(website: str) -> str:
    """The domain a company has registered: `https://www.acme.co.uk/team` -> `acme.co.uk`."""
    try:
        host = network_name(urlsplit(website if "//" in website else f"//{website}").hostname or "")
    except ValueError:
        return ""
    labels = host.removeprefix("www.").split(".")
    three = len(labels) > 2 and len(labels[-1]) == 2 and _SHARED.fullmatch(labels[-2])
    return ".".join(labels[-3 if three else -2:])


@lru_cache(maxsize=1)
def _fingerprints() -> frozenset[str]:
    lines = resources.files("whorunsit").joinpath("removed.txt").read_text(encoding="utf-8").splitlines()
    return frozenset(line.strip() for line in lines if line.strip() and not line.startswith("#"))


def _print(words: Iterable[str], company: str) -> str:
    return hashlib.sha256(f"whorunsit|{' '.join(sorted(words))}|{company}".encode()).hexdigest()[:32]


def _words(name: str) -> list[str]:
    """`Dr. Ann M. LÉE` -> `["ann", "lée"]`. A word is a run of letters and the signs on them, in any alphabet."""
    small = re.sub("['\u2019\u2018`\u00b4]", "", unicodedata.normalize("NFKC", name).lower())
    eastern = "".join(_EASTERN.findall(small))
    words = "".join(sign if unicodedata.category(sign)[0] in "LM" else " " for sign in _EASTERN.sub(" ", small)).split()
    full = [word for word in words if len(word) > 1]
    for fewer in (full, [word for word in full if not _TITLES.fullmatch(word)]):
        if len(fewer) > 1:
            words = fewer
    return [*words, eastern] if eastern else words


def _plain(word: str) -> str:
    """`lée` -> `lee`"""
    return "".join(sign for sign in unicodedata.normalize("NFKD", word.translate(_PLAIN)) if not unicodedata.combining(sign))


def _spellings(word: str) -> set[str]:
    """`müller` -> `muller`, `mueller`; and `mueller` -> `mueller`, `muller`"""
    return {_plain(word), _plain(word.translate(_TWO_LETTERS)), re.sub("(?<=[aou])e", "", _plain(word))}
