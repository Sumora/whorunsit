"""The words of `words.txt`, and how they are found in a text whatever its language, capitals and accents.

    for hit in find("Mitgründerin & Geschäftsführerin"): print(hit.kind)        # founded, and, runs
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator
from functools import lru_cache
from importlib import resources
from typing import NamedTuple

WORD = re.compile(r"[^\W_]+")
_GAP = re.compile(r"[ '\".׳״-]{1,2}")           # may stand inside a phrase: co-founder, d'entreprise, V.P.


class _Plain(dict[str, str]):
    """What becomes of a letter: `É` is `e`, `ß` is `ss`, and signs that no page shows are nothing."""

    def __missing__(self, sign: str) -> str:
        apart = unicodedata.normalize("NFKD", sign)
        self[sign] = plain = "".join(one for one in apart if not unicodedata.combining(one)).lower()
        return plain


_PLAIN = _Plain({"ß": "ss", "ẞ": "ss", "æ": "ae", "Æ": "ae", "œ": "oe", "Œ": "oe", "ø": "o", "Ø": "o", "đ": "d", "Đ": "d", "ł": "l",
                 "Ł": "l", "ı": "i", "þ": "th", "Þ": "th", "ð": "d", "Ð": "d", "’": "'", "‘": "'", "´": "'", "`": "'", "–": "-", "—": "-",
                 "‐": "-", "‑": "-", "−": "-", " ": " ",
                 **dict.fromkeys("\u00b9\u00b2\u00b3\u2070\u2074\u2075\u2076\u2077\u2078\u2079", "")})
TWO_LETTERS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "ae", "Ö": "oe", "Ü": "ue", "å": "aa", "ø": "oe", "Å": "aa", "Ø": "oe"})


def fold(text: str) -> str:
    """Small letters without accents: `Geschäftsführerin` -> `geschaftsfuhrerin`. This is how texts are compared."""
    return text.lower() if text.isascii() else "".join(map(_PLAIN.__getitem__, text))


def fold_with_places(text: str) -> tuple[str, list[int]]:
    """The same, and for each letter of it the place in `text` where it came from."""
    if text.isascii():
        return text.lower(), list(range(len(text)))
    folded = [_PLAIN[sign] for sign in text]
    return "".join(folded), [place for place, letters in enumerate(folded) for _ in letters]


class Hit(NamedTuple):
    """A phrase of `words.txt` in a folded text."""
    kind: str
    start: int
    end: int
    about: str = ""         # sales, marketing ... where the kind has several


@lru_cache(maxsize=1)
def _table() -> dict[str, dict[str, list[str]]]:
    """`{"runs": {"en": ["CEO", ...]}}`"""
    table: dict[str, dict[str, list[str]]] = {}
    for line in resources.files("whorunsit").joinpath("words.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            kind = table.setdefault(line.strip("[]"), {})
        elif line and not line.startswith("#"):
            about, _, phrases = line.partition("  ")
            kind.setdefault(about, []).extend(phrase.strip() for phrase in phrases.split(","))
    return table


def _spelled(phrase: str) -> Iterator[str]:
    """`Inhaber(in)` -> Inhaber, Inhaberin; `propietari(o|a)` -> propietario, propietaria"""
    choice = re.search(r"\(([^()]*)\)", phrase)
    if not choice:
        yield phrase
        return
    for one in choice[1].split("|") if "|" in choice[1] else ("", choice[1]):
        yield from _spelled(phrase[:choice.start()] + one + phrase[choice.end():])


@lru_cache(maxsize=None)
def phrases(*kinds: str) -> dict[str, list[tuple[tuple[str, ...], str, str]]]:
    """All phrases of these kinds by their first word, the longest first. A phrase of two kinds is of the first."""
    seen: dict[tuple[str, ...], tuple[str, str]] = {}
    for kind in kinds:
        for about, listed in _table()[kind].items():
            for phrase in listed:
                for spelled in _spelled(phrase):
                    for way in (spelled, spelled.translate(TWO_LETTERS)):
                        seen.setdefault(tuple(WORD.findall(fold(way))), (kind, about))
    first: dict[str, list[tuple[tuple[str, ...], str, str]]] = {}
    for words in sorted(seen, key=len, reverse=True):
        if words:
            first.setdefault(words[0], []).append((words, *seen[words]))
    return first


def find(plain: str, *kinds: str) -> list[Hit]:
    """Where phrases of these kinds stand in a folded text, from left to right and never two in one place."""
    table, hits, until = phrases(*kinds), [], 0
    words = [(found.group(), found.start(), found.end()) for found in WORD.finditer(plain)]
    for at, (word, start, _) in enumerate(words):
        if start < until or word not in table:
            continue
        for phrase, kind, about in table[word]:
            there = words[at:at + len(phrase)]
            if len(there) == len(phrase) and all(one[0] == wanted for one, wanted in zip(there, phrase)) and all(
                    _GAP.fullmatch(plain, one[2], two[1]) for one, two in zip(there, there[1:])):
                until = there[-1][2]
                hits.append(Hit(kind, start, until, about))
                break
    return hits


@lru_cache(maxsize=None)
def listed(kind: str) -> frozenset[str]:
    """The phrases of one kind, folded, with single spaces."""
    return frozenset(" ".join(words) for some in phrases(kind).values() for words, _, _ in some)
