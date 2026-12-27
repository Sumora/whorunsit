"""Which words on a page are the name of a person.

    clean("Dr. Ann M. Lee, PhD")            Ann M. Lee
    clean("Our Services")                   nothing
    names_in("Bo Ray and Ann Lee founded Acme in 2016.")        Bo Ray, Ann Lee
"""
from __future__ import annotations

import re
from functools import lru_cache
from importlib import resources

from .titles import OF_A_PART, RUNS
from .words import WORD, find, fold, listed

_JOBS = (*RUNS, "chairs", *OF_A_PART, "helps", "former", "deputy", "interim")
_NOT_A_NAME = (*_JOBS, "nobody", "organisations", "legal forms", "fields", "other fields", "parts", "lands", "beside a job", "by law",
               "others on a legal page")
_PARTICLES = frozenset("de da do dos das del della di du la le van von der den ten ter bin ibn binti al el ul y e i zu zum af av san st".split())
_LITTLE = frozenset("and or to for with from my our your the und oder mit et ou pour con por per og och".split())        # "Pay My Bill"
_NICKNAME = re.compile(r"\s[\"'‘’“”„(][^\"'‘’“”()]{1,20}[\"'‘’“”)](?=\s)")
_NAME_WORD = re.compile(r"[^\W\d_](?:[\w'’.‐-]{0,30}[^\W\d_]|\.)?\.?")
_STRETCH = re.compile(r"[^\W\d_][\w'’.‐-]*(?: [^\W\d_][\w'’.‐-]*)*")
#: Chinese, Japanese and Korean names have no space in them, or one.
_EASTERN = re.compile("[぀-ヿ㐀-鿿가-힯]{2,6}")
_SHORT_FOR = dict(pair.split() for pair in (
    "bob robert", "bobby robert", "bill william", "billy william", "dick richard", "ted edward", "ned edward", "peggy margaret", "jack john",
    "liz elizabeth", "beth elizabeth", "betty elizabeth", "tony anthony", "harry henry", "hank henry", "tina christina", "drew andrew",
    "becky rebecca", "kate catherine", "katie catherine", "katherine catherine", "sasha alexander", "bert albert", "pepe jose", "paco francisco",
    "sepp josef", "hans johannes"))


@lru_cache(maxsize=1)
def _first_names() -> frozenset[str]:
    lines = resources.files("whorunsit").joinpath("first_names.txt").read_text(encoding="utf-8").splitlines()
    return frozenset(name for line in lines if line[0] != "#" for name in line.split())


def _is_first_name(word: str) -> bool:
    plain = fold(word).strip(".")
    return not _first_names().isdisjoint((plain, plain.partition("-")[0]))


def listed_first(word: str) -> bool:
    """A first name we know."""
    return _is_first_name(word)


def is_known(name: str) -> bool:
    """One of the words is a first name we know. A family name may stand in front, as in Hungary and Japan."""
    return any(map(_is_first_name, name.split()))


@lru_cache(maxsize=16384)
def clean(text: str) -> str:
    """The person whose name this is and nothing else, without titles and degrees. "" when it is nobody's name."""
    text = re.split("[,|]", _NICKNAME.sub(" ", " ".join(text.split())[:120]))[0]
    words, titled = text.strip(" .:;-–—*•\"'“”").split(), False
    while words and (_is_title(words[0], "before a name") and (len(words) > 2 or len(words[0].strip(".")) > 1)
                     or titled and not words[0].istitle() and _is_title(words[0], "behind a title")):
        titled = bool(words.pop(0))
    while len(words) > 2 and _is_title(words[-1], "behind a name"):
        words.pop()
    if len(words) == 1 and _EASTERN.fullmatch(words[0]):
        return "" if find(words[0], *_NOT_A_NAME) else words[0]
    small = [fold(word) for word in words if word[0].islower()]
    if not 2 <= len(words) - len(small) <= 6 or words[0][0].islower() or not _PARTICLES.issuperset(small) or not all(map(_NAME_WORD.fullmatch, words)):
        return ""
    return "" if _means_something(words) else " ".join(words)


def _is_title(word: str, kind: str) -> bool:
    """`Dr.`, `Dipl.-Ing.` and `Dott.ssa`"""
    parts = [part for part in re.split(r"[.\-()/]+", fold(word)) if part]
    return "".join(parts) in listed(kind) or len(parts) > 1 and parts[0] in listed(kind) and set(parts[1:]) <= listed(kind) | listed("behind a title")


def _means_something(words: list[str]) -> bool:
    """Words with capitals that are no name: "Unsere Leistungen", "Learn More", "Managing Director", "New York"."""
    first, plain = fold(words[0]).strip("."), fold(" ".join(words))
    if first in listed("starts no name") or words[0] == "AI" or not _LITTLE.isdisjoint(map(fold, words[1:])):
        return True
    hits = find(plain, *_NOT_A_NAME)
    if _is_first_name(first) and first not in listed("nobody"):         # Jordan Lee, Ann Baker, Bo Church
        hits = [hit for hit in hits if hit.end != len(first) and not (hit.end == len(plain) and plain[hit.start:] in listed("also family names"))]
    return bool(hits)


def names_in(text: str) -> list[str]:
    """Everybody a sentence names: runs of words with capitals. "Acme Robotics" has the shape of a name too; `is_known` tells them apart."""
    found: list[str] = []
    for stretch in _STRETCH.findall(_NICKNAME.sub("", text[:4000])):
        run: list[str] = []
        for word in [*stretch.split(" "), "."]:         # the dot closes the last run
            goes_on = (word[0].isupper() or run and fold(word) in _PARTICLES) and not find(fold(word), *_JOBS)
            if goes_on:
                run.append(word)
            if run and (not goes_on or word.endswith(".") and len(word) > 4):           # a sentence ends here
                found += _somebody_of(run)
                run = []
    return found


def _somebody_of(run: list[str]) -> list[str]:
    """"Meet Ann Lee" -> Ann Lee"""
    while run and run[-1][0].islower():
        run.pop()
    some = [clean(" ".join(run[at:])) for at in range(len(run)) if at == 0 or _is_first_name(run[at])]
    return [name for name in some if name][:1]


def written(name: str) -> re.Pattern[str]:
    """Every way a folded text may write this name: Ann Lee, Ann Marie Lee, Ann "Annie" Lee, Lee, Ann."""
    words = [re.escape(word) for word in WORD.findall(fold(name))]
    if len(words) < 2:
        return re.compile(rf"\b{words[0]}\b" if words else r"(?!)")
    first, last = words[0], words[-1]
    return re.compile(rf"\b{first}\b(?:[ .\"'(-]{{1,3}}[^\W\d_]+[.\"')]{{0,2}}){{0,3}}[ .-]{{1,2}}{last}\b|\b{last}, {first}\b")


def same(one: str, other: str) -> bool:
    """Two ways to write one name at one company: Ann Lee and Ann M. Lee, Bob Ray and Robert Ray. Who shares the last name and the first
    letter is taken for the same person."""
    mine, theirs = _plain_words(one), _plain_words(other)
    if not mine or not theirs:
        return False
    if min(len(mine), len(theirs)) > 1 and (set(mine) <= set(theirs) or set(theirs) <= set(mine)):
        return True
    first, second = _SHORT_FOR.get(mine[0], mine[0]), _SHORT_FOR.get(theirs[0], theirs[0])
    return mine[-1] == theirs[-1] and first[0] == second[0] and (len(mine[-1]) > 2 or first == second)


def _plain_words(name: str) -> list[str]:
    """Without middle initials, and `Mueller` as `Müller`."""
    words = [re.sub("(?<=[aou])e", "", word) for word in WORD.findall(fold(name))]
    return [word for at, word in enumerate(words) if len(word) > 1 or at == 0]
