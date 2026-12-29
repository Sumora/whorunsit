"""Which words on a page are the name of a person.

    clean("Dr. Ann M. Lee, PhD")            Ann M. Lee
    clean("Our Services")                   nothing
    names_in("Bo Ray and Ann Lee founded Acme in 2016.")        Bo Ray, Ann Lee
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from functools import lru_cache
from importlib import resources

from .titles import OF_A_PART, RUNS, slug
from .words import TWO_LETTERS, WORD, find, fold, fold_with_places, listed

_JOBS = (*RUNS, "chairs", *OF_A_PART, "helps", "former", "deputy", "interim")
_NOT_A_NAME = (*_JOBS, "nobody", "organisations", "legal forms", "fields", "other fields", "parts", "lands", "beside a job", "by law",
               "others on a legal page")
_PARTICLES = frozenset("de da do dos das del della di du la le van von der den ten ter bin ibn binti al el ul y e i zu zum af av san st".split())
_LITTLE = frozenset("and or to for with from my our your the und oder mit et ou pour con por per og och".split())        # "Pay My Bill"
_FOOTNOTE = re.compile("(?<=\\w)[\u00b9\u00b2\u00b3\u2070-\u2079\u2020*]+(?=\\s|$)")         # "Ann Lee\u00b9"
_NICKNAME = re.compile(r"\s[\"'‘’“”„(][^\"'‘’“”()]{1,20}[\"'‘’“”)](?=\s)")
_NAME_WORD = re.compile(r"[^\W\d_](?:[\w'’.‐-]{0,30}[^\W\d_]|\.)?\.?")
_STRETCH = re.compile(r"[^\W\d_][\w'’.‐-]*(?: [^\W\d_][\w'’.‐-]*)*")
#: Chinese, Japanese and Korean names have no space in them, or one.
_EASTERN = re.compile("[぀-ヿ㐀-鿿가-힯]{2,6}")
_SHORT_FOR = dict(pair.split() for pair in (
    "bob robert", "bobby robert", "bill william", "billy william", "dick richard", "ted edward", "ned edward", "peggy margaret", "jack john",
    "liz elizabeth", "beth elizabeth", "betty elizabeth", "tony anthony", "harry henry", "hank henry", "tina christina", "drew andrew",
    "becky rebecca", "kate catherine", "katie catherine", "katherine catherine", "sasha alexander", "bert albert", "pepe jose", "paco francisco",
    "sepp josef", "hans johannes", "joe joseph", "tom thomas", "mike michael", "jim james", "dave david", "steve stephen", "steven stephen", "nick nicholas",
    "rick richard", "andy andrew", "pete peter", "ed edward", "phil philip", "jenny jennifer", "larry lawrence", "ann annabel", "alex alexander", "max maximilian",
    "chris christopher", "dan daniel", "sam samuel", "ben benjamin", "matt matthew", "tim timothy", "jon jonathan", "rob robert", "will william", "greg gregory",
    "ken kenneth", "fred frederick", "nate nathan", "josh joshua", "don donald", "ron ronald", "vic victor", "joey joseph", "charlie charles", "jeff jeffrey"))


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
    text = re.split("[,|]", _NICKNAME.sub(" ", " ".join(_FOOTNOTE.sub("", text[:400]).split())[:120]))[0]
    words, titled = text.strip(" .:;-–—*•\"'“”").split(), False
    while words and (_is_title(words[0], "before a name") and (len(words) > 2 or len(words[0].strip(".")) > 1)
                     or titled and not words[0].istitle() and _is_title(words[0], "behind a title")):
        titled = bool(words.pop(0))
    while len(words) > 2 and _is_title(words[-1], "behind a name"):
        words.pop()
    if len(words) > 3 and words[:len(words) // 2] == words[len(words) // 2:]:
        del words[len(words) // 2:]                 # once under the picture, and once beside it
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
    if _is_first_name(first) and first not in listed("nobody"):         # Jordan Lee, Ann Baker, Bo Church, Maria Sá
        hits = [hit for hit in hits if hit.end != len(first) and not (hit.end == len(plain) and (plain[hit.start:] in listed("also family names") or hit.kind == "legal forms" and _MAY_BE_A_SURNAME.fullmatch(words[-1])))]
    return bool(hits)


#: Maria Sá, Andrea Sas and Kevin Sia are people, "Maria SA" and "Rosa Ltd" are not.
_MAY_BE_A_SURNAME = re.compile(r"(?!Ltd|Inc|Srl|Kft|Zrt|Pty|Pte|Pvt|Oyj?$|Llc|Plc|Sdn|Bhd)[^\W\d_][^\W\d_A-Z]{1,2}")
_IN_LETTERS = re.compile(r"\bges\.? ?m\.? ?b\.? ?h\b|\bm\. ?b\. ?h\b")


@lru_cache(maxsize=16384)
def is_a_firm(line: str) -> bool:
    """A name with a legal form behind it and nothing else: "Globex s.r.o.", "Thompson Lee, Inc.", "Globex GesmbH". Not "Our company", nor Maria Sá, nor "Ann Lee, CEO, Globex Ltd"."""
    if len(line) > 120:
        return False                        # and no name; a heading may have a million letters
    parts = [part for part in re.split(r"[,|(:;]|\s[-–—]\s", line) if WORD.search(part)]
    if len(parts) > 1 and not (len(parts) == 2 and " ".join(WORD.findall(fold(parts[1]))) in listed("legal forms")):
        return False
    if _IN_LETTERS.search(fold(line)):
        return True
    words, name = WORD.findall(fold(line)), slug(line)
    if len("".join(words)) == len(name) or is_known(line) and _MAY_BE_A_SURNAME.fullmatch(line.split()[-1]):
        return False
    while words and len("".join(words)) > len(name):
        words.pop()
    return any(len(word) > 2 and word not in listed("starts no name") and word not in listed("small words") for word in words)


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
    return re.compile(rf"\b{first}\b(?:[ .\"'(-]{{1,3}}[^\W\d_]+[.\"')]{{0,2}}){{0,5}}?[ .'-]{{1,2}}{last}\b|\b{last}, {first}\b")


def as_written(name: str, line: str) -> str:
    """The name in the letters of the page: `Jörg H. Müller` for "Jorg Muller", and `Ann Lee` where it says "Ann and Bo Lee". "" when it does not stand in this line: one word more
    between its first and its last one is a middle name, but "Ann Cole, CEO, Bo Lee" and "Ann Cole Bo Lee" hold no Ann Lee."""
    plain, places = fold_with_places(line)
    mine = WORD.findall(fold(name))
    for there in _all(written(name), plain):
        if len(mine) > 1 and there.group() == f"{mine[-1]}, {mine[0]}" and _is_two(line, places[there.start()], places[there.end() - 1] + 1, mine):
            continue
        more = [word for word in WORD.findall(there.group()) if word not in mine and len(word) > 1 and word not in _PARTICLES]
        own = line[places[there.start()]:places[there.end() - 1] + 1]
        if len(more) == 1 and _is_first_name(more[0]) and re.search(rf" [eyi] {re.escape(more[0])}\b", there.group()):
            continue                            # "Mario e Anna Rossi" are two
        if not more or len(more) == 1 and clean(own):
            return own
    couple = _couple(tuple(mine)).search(plain) if len(mine) > 1 else None
    if couple and (_is_first_name(couple[2]) or _is_first_name(mine[0]) and line[places[couple.start(2)]].isupper()):
        return " ".join(line[places[couple.start(at)]:places[couple.end(at) - 1] + 1] for at in (1, 3))
    return ""


@lru_cache(maxsize=512)
def _couple(mine: tuple[str, ...]) -> re.Pattern[str]:
    """"Ann and Bo Lee", "Jan en Anna de Vries", "Dr. Ann and Dr. Bo Lee", "Ann and Bo Lee-Ray": the first name, the other first name, and the family name of both."""
    family = "|".join(sorted(map(re.escape, {*mine[1:-1], *_PARTICLES}), key=len, reverse=True))
    return re.compile(rf"\b({re.escape(mine[0])})(?: [^\W\d_]+\.?)? \(?(?:and|&|\+|und|u\.|et|y|e|og|och|en|i|a) (?:(?:dr|prof|mr|mrs|ms)\.? )*([^\W\d_]+)\)?(?: [^\W\d_]+\.?)?? ((?:(?:{family})\.?[ -])*{re.escape(mine[-1])})\b")


def whole(own: str, line: str, others: Iterable[str] = ()) -> str:
    """The longer name of which this one is the beginning: `Juan Carlos López` for "Juan Carlos", where nothing else stands between two signs of this line. What follows a family name is
    a town, a degree or the text of a picture ("Ann Lee Headshot"), so it goes on only over a hyphen or behind first names. `others`: lines beside it, where the name may stand alone."""
    if any(clean(other) == own for other in others):
        return own
    for piece in re.split(r"[,|(:;/•·]|\s[-–—]\s", line):
        name = clean(piece)
        if own in piece and name.startswith(own) and _GOES_ON.fullmatch(name, len(own)):
            more = name[len(own):].split()
            if name[len(own)] == "-" or all(map(_is_first_name, own.split())) and not (len(more) > 1 and _is_first_name(more[0])) and (own.isupper() or not any(map(str.isupper, more))):
                return name
    return own


_GOES_ON = re.compile(r"(?:(?: |-)[^\W\d_][^\W\d_'’]+){1,2}")           # not "Ann Lee.png", nor "Ann Lee--3.jpg"


def _all(way: re.Pattern[str], plain: str) -> Iterator[re.Match[str]]:
    """Every place, also one that begins within another: "his father, Frank Lee, Ann Lee founded" holds "lee, ann" and "ann lee"."""
    there = way.search(plain)
    while there:
        yield there
        there = way.search(plain, there.start() + 1)


def _is_two(line: str, start: int, end: int, mine: list[str]) -> bool:
    """"Ann Lee, Bo Cole" holds no "Lee, Bo": a name is still running before the comma, or behind it."""
    before, behind = re.search(r"([^\W\d_][\w'’.-]*) $", line[max(0, start - 60):start]), re.match(r" ([^\W\d_][\w'’.-]*)", line[end:end + 60])
    if not before or fold(before[1]) in mine or find(fold(before[1]), *_JOBS, "by law", "beside a job") or _is_title(before[1], "before a name"):
        return False
    return _is_first_name(before[1]) or before[1][0].isupper() and behind is not None and behind[1][0].isupper() and fold(behind[1]) not in mine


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


def surely_same(one: str, other: str) -> bool:
    """The same, where it shall make us sure of somebody. In a family firm brother, sister and father share the last name and often the first letter, so the first
    names have to agree: Ann and Annabel do, Bob and Robert, but not Ann and Anders, nor Paul and Paula."""
    mine, theirs = _plain_words(one), _plain_words(other)
    if not same(one, other):
        return False
    if len(mine[0]) > 1 and len(theirs[0]) > 1 and (set(mine) <= set(theirs) or set(theirs) <= set(mine)):
        return True
    first, second = (_plain_words(_SHORT_FOR.get(word, word))[0] for word in (WORD.findall(fold(name))[0] for name in (one, other)))
    return first == second and len(first) > 1


def family(name: str) -> frozenset[str]:
    """Its family names: "ortega" and "gil" of Antonio Ortega Gil, "kovacs" of Kovács Péter. No first name and no "de la"."""
    words = [word for word in WORD.findall(fold(name)) if len(word) > 1 and word not in _PARTICLES]
    if len(words) > 1 and _is_first_name(words[-1]) and not _is_first_name(words[0]):
        return frozenset(words[:1])
    return frozenset(word for at, word in enumerate(words) if at and (at == len(words) - 1 or not _is_first_name(word)))


_HERS = re.compile(r"(\w{3,}?)[aiyo]? \1(?:ov|ev)a|(\w{4,}?)[iyo]? \2[aа]|(\w{2,}(?:sk|ck|n|l|r))[iy] \3a|(\w{3,})(?:as|is|us|ys) \4(?:iene|aite|yte|ute|e)|(\w{3,})s \5a|(\w{3,})(?:ии|ыи) \6ая|(\w{3,})ος \7ου")


def one_family(one: str, other: str) -> bool:
    """They share a family name, also where hers has another ending: Novák and Nováková, Kowalski and Kowalska, Петров and Петрова, Kazlauskas and Kazlauskienė, Bērziņš and Bērziņa."""
    mine, theirs = family(one), family(other)
    return bool(mine & theirs) or any(_HERS.fullmatch(f"{his} {hers}") for some, more in ((mine, theirs), (theirs, mine)) for his in some for hers in more)


def one_person(one: str, other: str) -> bool:
    """The same, among the people of one company, which may be a family's: Paul Lee and P. Lee, but not Paul and Peter Lee."""
    return surely_same(one, other) or same(one, other) and any(len(_plain_words(name)[0]) == 1 for name in (one, other))


def spellings(name: str) -> list[tuple[str, str]]:
    """First and last name as an address on the web may write them: `jorg muller`, `joerg mueller`."""
    ways = [WORD.findall(fold(name)), WORD.findall(fold(name.translate(TWO_LETTERS)))]
    return list(dict.fromkeys((words[0], words[-1]) for words in ways if len(words) > 1 and len(words[0]) > 1 and len(words[-1]) > 1))


def _plain_words(name: str) -> list[str]:
    """Without middle initials, and `Mueller` as `Müller`."""
    words = [re.sub("(?<=[aou])e", "", word) for word in WORD.findall(fold(name))]
    return [word for at, word in enumerate(words) if len(word) > 1 or at == 0]
