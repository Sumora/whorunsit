"""Without a model: only what cannot be misread.

A model understands a sentence. Rules do not, so they take nothing but a clear card (one name and one leading job in one box or in neighbouring lines)
and what a legal page says in its fixed words ("Geschäftsführer: Ann Lee, Bo Ray"). They find fewer people than a model does, and that is right:
nobody is better than somebody wrong.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import replace
from functools import cached_property, lru_cache

from . import names, titles
from .passages import BY_LAW, FOUNDED_BY, Passage, is_of_many, person_in
from .proof import Found, prove
from .words import WORD, Hit, find, fold, fold_with_places, listed

_PAGES = ("team", "law", "about", "home", "news")
_NEXT = re.compile(r"\s*(?:[,|/&;·•]|\b(?:und|and|et|y|e|og|och|en|i|a|ir|un|si|и|та|και)\b)\s*")
_RIGHT_BEHIND = re.compile(r"\s*(?:,|\s[-–—]|\()\s*([^,.;:()|]{3,80})")
_FURTHER = re.compile(r"\s[-–—]\s|[(:@]|\s\d")
_GOES_ON_BELOW = re.compile(r" (?:of|for|de|du|des|der|di|do|da|fur|van|av|af)$")


def clear(passages: Sequence[Passage], ours: Sequence[str], want: titles.Wanted | None = None, lines: Iterable[str] = (), in_law: Sequence[str] = ()) -> list[Found]:
    """Everybody whom the pages name beyond doubt with a job that leads the company, or with the one that was asked for. `lines`: the whole text of the website, `in_law`: the names
    of the company in its small print. Whoever only a sentence names is `told`."""
    order = {url: at for at, url in enumerate(dict.fromkeys(one.url for one in passages))}             # of two pages that say the same the one that was read first, not the one with fewer lines above
    cards = [one for one in sorted(passages, key=lambda one: (one.score[:3], order[one.url], one.at)) if one.kind in _PAGES]
    found: list[Found] = []
    words = _Words(lines)
    for passage in cards:
        for name, job, told in _named(passage, ours, in_law):
            told, one = told or passage.kind == "news", prove(passage, name, job, ours, in_law)
            if not one or not (titles.holds(one.title, want, ours) if want else one.rank) or _is_cut_off(one, ours):
                continue
            before = next((at for at, other in enumerate(found) if names.one_person(one.name, other.name)), None)            # Sarah and Simon Young are two
            says_ours, under_ours = any(len(name) > 3 and fold(name) in fold(one.title) for name in ours), bool(find(fold(passage.head), "our own people"))
            # Customers speak on a front page, so there something has to say that somebody is one of ours.
            at_home = (passage.kind != "home" or under_ours or says_ours or WORD.findall(fold(one.name))[-1] in fold(" ".join(ours))) and (says_ours or not passage.others)
            if before is not None:
                known = found[before]
                if not want and one.rank <= 3 < known.rank == 4 and one.passage.url == known.passage.url and find(fold(one.job), "only one of them"):
                    found[before] = replace(one, told=told and known.told, rank=one.rank if says_ours else 4)              # "Founders", under it her name, and then "Ann Lee is the CEO and co-founder of Acme"
                elif not told and at_home:
                    found[before] = _with_her_card(known, one, ours)
                continue
            if passage.kind == "news" and (not says_ours or _is_of_a_daughter(one.title, ours, in_law)):
                continue                        # an article speaks of anybody. On our own card "Managing Director, Acme Pumps Ltd" is our own long name
            like_the_others = passage.who and (under_ours or passage.among_others) or passage.sentence and len(passage.lines) == 2            # "Guoqing Lee", and below it "Guoqing is the founder of Acme"
            is_somebody = names.is_known(one.name) and fold(one.name).split()[0] not in _IN_THE_LAW and fold(one.name).split()[0] not in _A_DEPARTMENT         # "Partita Iva", "Compagnie de Santé": Iva and Sante are people elsewhere
            in_form = f"{fold(one.job)}:" in fold(passage.text).replace(" :", ":")             # "Daglig leder: Guoqing Lee"
            if not is_somebody and (like_the_others or in_form and passage.kind != "home"):
                is_somebody = not _is_a_company(one, ours) and not words.are_a_label(one.name) and not (passage.who and is_of_many(one.title))            # "Beta Program | Partners", "Visit Newsroom | Our Founders"
            if is_somebody and at_home:
                found.append(replace(one, told=told))
    return found


def _is_cut_off(one: Found, ours: Sequence[str]) -> bool:
    """"Director of", and in the next line "Winemaking". Not "Founder & CEO of", nor "Director of" above our own name."""
    return one.rank > titles.RUNS.index("owns") + 1 and _GOES_ON_BELOW.search(fold(one.title)) is not None and not any(own == titles.slug(line) or len(own) > 3 and own in titles.slug(line) for own in map(titles.slug, ours) for line in one.passage.lines if one.name not in line)


def _with_her_card(known: Found, card: Found, ours: Sequence[str]) -> Found:
    """Somebody who was known already, and now a card shows her as well."""
    founded_it = _is_a_founder_only(known.title, ours)
    if known.told and founded_it or card.rank < 4 and known.told and card.rank < known.rank:
        return card
    if founded_it and not _is_a_founder_only(card.title, ours):
        return replace(card, rank=min(known.rank, card.rank))          # "Ann Lee, founder of Acme" in the text, and "Ann Lee | Chief Executive"
    rank = known.rank
    if rank > len(titles.RUNS):                 # "Directrice de la publication" on the legal page, and "Fondatrice" on her card
        rank = min(rank, card.rank)
    elif known.told and _is_a_founder_only(card.title, ours) and not any(len(name) > 3 and fold(name) in fold(known.title) for name in ours):
        rank = max(rank, card.rank)             # "in the first years our CEO, Ann Lee, packed every pump herself", and today "Ann Lee | Founder" beside a managing director
    return replace(known, told=False, rank=rank)


def _is_a_company(one: Found, ours: Sequence[str]) -> bool:
    """"Publisher: Acme Foods, a limited company" has the shape of a name."""
    behind = next((line.partition(one.name)[2] for line in one.passage.lines if one.name in line), "")[:60]
    return any(titles.slug(one.name).startswith(titles.slug(name)[:5]) or titles.slug(name) in map(titles.slug, one.name.split()) for name in ours) or bool(find(fold(behind), "legal forms", "organisations"))


#: The short names of registers and taxes, which stand in capitals: "Numéro de TVA". Näf and Iva are people.
_REGISTERS = frozenset("VAT TVA IVA BTW MVA UST MWST SIRET SIREN RCS NAF APE NIP REGON KRS OIB CIF NIF CNPJ DIC HRB HRA".split())
_IN_THE_LAW = frozenset("numero numer nummer number code codice codigo registro registre register partita raison razon ragione capital kapital capitale zakladowy siege sede siedziba sidlo cislo consiliul conseil consiglio consejo tribunal tribunale "
                       "compagnie compania companhia compagnia groupement syndicat mairie clinique hopital".split())
#: "Pôle MOE" of "Directeur Pôle MOE", though Moe is a first name.
_A_DEPARTMENT = frozenset("pole service agence direction bureau departement division unite secteur groupe".split())
_SMALL = re.compile(r"(?<![\w@./#'’-])[^\W\d_]{2,}(?![\w@]|[.-]\w)")
_TURKISH = str.maketrans("İI", "iı")
_ENOUGH = 1_000_000             # letters of a website, to know which words it uses


class _Words:
    """What a website writes in small letters somewhere is an ordinary word: "improving our lives". Nobody's name is, so this tells "Improving Lives" and "Управителен Съвет" from Guoqing Zhang,
    whose first name is on no list."""

    def __init__(self, lines: Iterable[str]) -> None:
        self._lines = lines

    @cached_property
    def _text(self) -> str:
        return "\n".join(line for line in self._lines if " " in line)[:_ENOUGH]

    @cached_property
    def _small(self) -> frozenset[str]:
        return frozenset(filter(str.islower, _SMALL.findall(self._text)))

    def are_a_label(self, name: str) -> bool:
        """Whether every word of what looks like a name is an ordinary one, or one of a menu or a legal page; or it is a firm."""
        words = [word for word in name.split() if not word[0].islower()]
        strange = sum(not self._is_ordinary(word) for word in words)
        if names.is_a_firm(name) or fold(name) == "partita iva" or strange == 0 or strange == 1 and len(words) > 3:
            return True
        if words and (fold(words[0]) in _words_of_a_menu("contact", "law", "order") or fold(words[0]) in _IN_THE_LAW or fold(words[0]) in _A_DEPARTMENT or fold(words[0]) in listed("on a button")):
            return True                     # "İletişim Bilgileri", "Kontaktní Údaje": a family name may be such a word, the first name is none
        return len(words) > 1 and " ".join([*name.split()[:-1], words[-1].lower()]) in self._text           # "Lenkijos filialo"

    def _is_ordinary(self, word: str) -> bool:
        return word.lower() in self._small or word.translate(_TURKISH).lower() in self._small or word in _REGISTERS or fold(word) in _IN_THE_LAW or fold(word) in _words_of_a_menu()


@lru_cache(maxsize=4)
def _words_of_a_menu(*kinds: str) -> frozenset[str]:
    return frozenset(word for kind in kinds or ("team", "order", "about", "law", "contact", "news") for phrase in listed(f"page {kind}") for word in phrase.split() if len(word) > 4)


def _named(passage: Passage, ours: Sequence[str], in_law: Sequence[str] = ()) -> Iterator[tuple[str, str, bool]]:
    """Names and jobs, as this passage pairs them, and whether only a sentence tells it."""
    if passage.who:
        name = person_in(passage.who)
        yield from ((name, line, False) for line in passage.lines if name and titles.posts(line))
    elif passage.everybody:
        job = "".join(passage.lines[0][hit.start:hit.end] for hit in find(fold(passage.lines[0]), *titles.RUNS)[:1])
        for line in passage.lines[1:]:
            name = person_in(line)
            if name and all(word in listed("before a name") or word in listed("behind a name") for word in WORD.findall(fold(line.replace(name, " ")))):
                yield name, job, False          # not "Ann Lee, Buchhaltung", who stands under "Geschäftsführung" as well
    elif passage.kind == "law" and _OF_THE_HOST.fullmatch(fold(passage.head)):             # "Hébergeur", and below it who stands for the house where the website is kept, or our own publisher
        yield from ((name, job, False) for at, line in enumerate(passage.lines) for name, job in _by_law(passage.lines, at, line) if find(fold(job), "publisher"))
    elif passage.kind == "law":
        for at, line in enumerate(passage.lines):
            yield from ((name, job, False) for name, job in _by_law(passage.lines, at, line))
    else:
        for piece in passage.text.split("|") if passage.text.count("|") > 1 else ():    # "Acme Inc. | Reg. No. 123 | CEO Ann Lee", the footer of a Korean page
            name = person_in(piece.strip()) if len(piece) <= 60 else ""
            if name:
                yield name, piece.replace(name, " ").strip(), False
        yield from _in_a_sentence(passage, ours, in_law)


_OF_THE_HOST = re.compile(r"\W*(?:\d\W+)?(?:l')?hebergeur(?: (?:du|de ce) site(?: (?:web|internet))?)?\W*")
_IS_THE = re.compile(r"\s+(?:is|ist|est|es|é|è|jest|är|er)\s+(?:(?:the|our|an?|der|die|unsere?|le|la|el|il|o|notre|nuestr[oa])\s+)?([^.;:()|]{3,90})")
_OUR = frozenset("our unser unsere unserem unseren notre nuestro nuestra nosso nossa nostro nostra ons onze var vores nasz nasza".split())
_ENDED = re.compile(r"(?<![^\W\d_] [A-Z])\.\s?|[;:!?()|\"“”]\s?")            # "founded in 2012 by Ann B. Lee" goes on behind the B, "Ann Lee, M.D." ends
_ROW = re.compile(r"\s*(?:,\s*(?:and|und|et|y|e|og|och|en)?|and|und|et|y|e|og|och|en|&)\s*")
#: Not "the vision of our founders", who may be dead, nor "we met the founders".
_THE_FOUNDERS = re.compile(r"(?:(?<!\bof )\bour|(?:^|[.!?|:]\s*)the|\bthe(?= (?:co-?)?founders of)) ((?:co-?)?founders)\b(?: of ([^,:]{2,40}))?(?:,? [a-z ]{3,40}:)?\s*,?\s*$", re.I)
#: A page of the past: "Our founders Ann Lee and Bo Ray decide that they are fed up".
_THE_PAST = re.compile(r"histor|stor(?:y|ia)|timeline|geschichte|chroni|heritage", re.I)
#: "2015: Our CEO, Bo Ray, buys the first machine", "Until 2019 our CEO, Bo Ray, ran the works himself".
_BACK_THEN = re.compile(r"\b(?:(?<!since )(?<!seit )(?<!depuis )(?<!desde )(?<!dal )(?<!sinds )(?:19|20)\d\d|until|till|bis|then|damals|alors|entonces|allora|toen)\b[^.!?|]{0,60}$", re.I)
#: "The CEO of Acme" goes on: "'s parent company", and "the president of the Acme": "alumni association".
_OF_SOMETHING_ELSE = re.compile(r"['’]s\b| and (?:is )?now\b| (?!(?:and|or|in|since|from|with|who|where|which|at|for|on|as|und|seit|et|y|e|og|och|en|depuis|desde|dal|sinds|sedan|siden|based|now|today)\b)[a-z]")


def _in_a_sentence(passage: Passage, ours: Sequence[str], in_law: Sequence[str]) -> Iterator[tuple[str, str, bool]]:
    """What a sentence says beyond doubt, because it names the company or says "our": "Ann Lee, founder of Acme", "Ann Lee is the founder and CEO of Acme", "Acme CEO Ann Lee", "our founder and CEO, Ann Lee",
    "Acme was founded in 2019 by Ann Lee and Bo Ray". Not "our founder, Ann Lee", who may be dead for fifty years."""
    for name, job, told in _said(passage, ours, in_law):
        if find(fold(job), "only one of them") or not _another_is_the_chief(passage.whole or passage.text, name):
            yield name, job, told


def _another_is_the_chief(paragraph: str, name: str) -> bool:
    """"Ann Lee, founder of Acme, has a new post in the group. Here at Acme Bo Ray has taken over as CEO.": no rule can tell what has happened, so nobody is named."""
    return any(hit.kind == "only one of them" for hit in find(fold(paragraph), "only one of them", "former", "deputy", "helps")) and any(names.is_known(other) and not names.same(other, name) for other in names.names_in(paragraph))


_ONE_OF = re.compile(r"\s*(?:one of (?:the|our) ((?:co-?)?(?:founder|owner))s?\b)?", re.I)
_CLAUSES = re.compile(r",? and (?=(?:one of|the|our|an?)\b)|\s\|\s")


def _our_end(text: str, own: Sequence[str]) -> int:
    """Where our name ends in this text, however it is written there: "Evil Pumps" for `evilpumps`, "O'Reilly" for `oreilly`. 0 where it does not stand."""
    plain, places = fold_with_places(text)
    words, mine = list(WORD.finditer(plain)), {letters for one in own for letters in [titles.slug(one)] if len(letters) > 3}
    for at in range(len(words)):
        for size in range(1, min(5, len(words) - at) + 1):
            if "".join(word[0] for word in words[at:at + size]) in mine:
                return places[words[at + size - 1].end() - 1] + 1
    return 0


def _of_whom_it_goes_on(passage: Passage, own: Sequence[str], ours: Sequence[str], in_law: Sequence[str]) -> Iterator[tuple[str, str]]:
    """"Ann Lee", and below it "Ann is the founder of Pump Home, and one of the co-founders of Acme."."""
    name, there = person_in(passage.lines[0]), re.match(r"\S+(?: is| ist| est| es| è| é| jest| är| er)?\s+(?:(?:the|our|an?|der|die|unsere?|le|la|el|il|o)\s+)?([^.;:()]{3,160})", passage.lines[1])
    for clause in _CLAUSES.split(there[1]) if name and there else ():
        ends = _our_end(clause, own)
        of_many = _ONE_OF.match(clause)
        if not ends or _OF_SOMETHING_ELSE.match(clause, ends) or _is_of_a_daughter(clause, ours, in_law):
            continue
        if of_many and of_many[1]:
            if _begins_with_us(re.sub(r"^\W*(?:of|at) ", "", clause[of_many.end():]).split(), ours):             # not "one of the founders of Globex, and has been with Acme since 2019"
                yield name, of_many[1]
        elif titles.leads(clause[:ends], ours):
            yield name, clause[:ends]


def _said(passage: Passage, ours: Sequence[str], in_law: Sequence[str]) -> Iterator[tuple[str, str, bool]]:
    text, own = passage.text, [one for one in ours if len(one) > 3]
    if passage.sentence and len(passage.lines) == 2:
        yield from ((name, job, False) for name, job in _of_whom_it_goes_on(passage, own, ours, in_law))
    of_us = passage.kind in ("team", "about", "law") and not passage.others
    for name in _names_in(text):
        before, _, behind = text.partition(name)
        there = _RIGHT_BEHIND.match(behind)
        if there and any(fold(one) in fold(there[1]) for one in own):
            yield name, there[1], False
        there = _IS_THE.match(behind)
        ends = _our_end(there[1], own) if there else 0
        if there and ends and not _OF_SOMETHING_ELSE.match(there[1], ends) and not _is_of_a_daughter(there[1], ours, in_law) and titles.leads(there[1][:ends], ours):       # "a designer, a cook and the developer of clubs, and the founder of Acme": the clause that counts
            yield name, next((clause for clause in _CLAUSES.split(there[1][:ends]) if titles.leads(clause, ours)), there[1][:ends]), True
        if of_us and passage.sentence and not before.strip() and (passage.kind == "team" or find(fold(passage.head), "our own people")):
            title = _titles_behind(behind)
            if title:                           # "Ann Lee, Founder, President (she/her) What she does: runs the place. Where she lives: ...": one paragraph for each of the crew
                yield name, title, False
        whose, title = _title_before(before, ours)
        if title and (whose or of_us) and not _is_a_founder_only(title, ours) and not _BACK_THEN.search(before[-90:]) and not find(fold(title), "people of others"):       # nor "Acme customer and CEO Bo Ray"
            yield name, f"{whose} {title}".strip(), True
    if of_us and not _THE_PAST.search(passage.url.partition("//")[2].partition("/")[2]):
        yield from ((name, job, True) for name, job in _the_founders(text, ours))
    row = founded_by(text, (*ours, *in_law)) if of_us or passage.kind == "home" else []
    if row and not any(names.is_known(name) and name not in row for said in _ENDED.split(passage.whole or text) for name in _names_in(said)):          # "In 2020 Ann Lee took over the business", or whatever else the next sentence tells
        yield from ((name, "Founder", True) for name in row)


def _is_a_founder_only(title: str, ours: Sequence[str]) -> bool:
    return {post.rank for post in titles.posts(title, ours)} == {"founded"}


#: Where a strange word with a capital is a trade and no name: in German, where every noun has one, and behind a job, "our CEO and Storyteller Ann Lee".
_IN_GERMAN, _BEHIND_A_JOB = re.compile(r"\b(?:ist|und|von|[Uu]nser\w*|sagt|wurde)\b"), re.compile(r"(\S+) (?:and|&) $")
#: "Braumeister", "Architektin", "Landwirt". Not Tjark, Sevda or Nguyen, who are on no list of first names either.
_A_TRADE = re.compile(r"(?:er|eur|or|ekt|ist|graf|log|gog|eut|ant|zent|dent|gent|expert|mann|frau|wirt|arzt|anwalt|koch|chef|profi|coach|freund|sohn|enkel|kolleg|mitglied|schmied|nom|urg|soph|hebamme|visionar|kapitan|pilot|barista|urgestein|patron)(?:in|e)?$")


def _names_in(text: str) -> list[str]:
    """Everybody a sentence names: "Karl Brandt" of "our owner and Braumeister Karl Brandt", where every noun has a capital, and "Ann Lee" of "our CEO Ann Lee's pump". But the whole of Nguyen Van An and Kingsley Thomas Webb."""
    found: dict[str, None] = {}
    for name in names.names_in(text):
        words, there = re.sub("['’]s$", "", name).split(), _BEHIND_A_JOB.search(text.partition(name)[0])
        is_a_trade = _IN_GERMAN.search(text) and _A_TRADE.search(fold(words[0])) or there and titles.leads(there[1])
        while is_a_trade and len(words) > 2 and not names.listed_first(words[0]) and names.listed_first(words[1]):
            del words[0]
        found.setdefault(" ".join(words))
    return list(found)


def _titles_behind(behind: str) -> str:
    """"Founder, President" of ", Founder, President (she/her) What she does: ..."."""
    there = re.match(r"\s*(?:,|\s[-–—])\s*([^.;:()|]{3,90})(?=[.;:(|])", behind)
    parts, found = there[1].split(",") if there else [], []
    for part in parts:
        if not titles.posts(part) or not titles.is_nothing_else(part):
            break
        found.append(part)
    title = ",".join(found).strip()
    return title if title and 0 < titles.leads(title) <= 5 else ""


def _title_before(before: str, ours: Sequence[str]) -> tuple[str, str]:
    """"Acme" and "CEO" of "Acme CEO Ann Lee"; "" and "founder and CEO" of "our founder and CEO, Ann Lee"."""
    words = _ENDED.split(before)[-1].rstrip(" ,").split()
    for size in range(min(8, len(words) - 1), 0, -1):
        title, rest = " ".join(words[-size:]), words[:-size]
        if fold(words[-size]) in _OUR or not 0 < titles.leads(title) <= 5 or not titles.is_nothing_else(title) or is_of_many(title):           # "Acme partner Bo Ray" is one of twenty
            continue
        if fold(rest[-1]) in _OUR:
            return "", title
        for some in range(1, min(4, len(rest)) + 1):
            who = " ".join(rest[-some:])
            if titles.slug(re.sub("['’]s$", "", who)) in map(titles.slug, ours):
                return who, title
    return "", ""


def _the_founders(text: str, ours: Sequence[str]) -> Iterator[tuple[str, str]]:
    """"Our founders Ann Lee and Bo Ray", "The founders of Acme, from left to right: Ann Lee, Bo Ray"."""
    some = _names_in(text)
    there = _THE_FOUNDERS.search(text[:text.find(some[0])]) if some else None
    if there and (not there[2] or titles.slug(there[2]) in map(titles.slug, ours)):
        yield from ((name, there[1]) for name in _row(some, text))


def _row(some: Sequence[str], text: str) -> list[str]:
    """The first name and those that stand behind it with nothing but a comma or an "and" between them."""
    row, at = list(some[:1]), text.find(some[0]) + len(some[0]) if some else 0
    for name in some[1:]:
        there = _ROW.match(text, at)
        if not there or not text.startswith(name, there.end()):
            break
        row.append(name)
        at = there.end() + len(name)
    return row


#: What may stand in front of "founded in 2019 by Ann Lee" beside our name, "In 2019 our small family firm was", and the words for the house itself.
_AROUND_US = frozenset(("a an the this it was were is are has have been in on at first originally young small little family owned independent das die der wurde wurden ist im jahr in la le les l' a ete avons est en el fue es il lo e stata stato nel het is werd "
                        "zijn o foi em blev ble er ar i").split())
_WE_ALONE = frozenset("we wir nous nosotros noi wij vi".split())
_WE = _WE_ALONE | frozenset("our unser unsere notre nuestra nuestro nostra ons onze".split())
_A_HOUSE = frozenset("company firm business agency studio practice startup start-up unternehmen firma agentur betrieb societe entreprise agence maison empresa agencia estudio azienda societa bedrijf bureau foretaget bolaget selskapet virksomheden".split())
_IN_A_TOWN = frozenset("in near at en a im aus nel i fra".split())
#: Behind the names: "in 2019", ", in Leeds in 2019". Not "and has been in new hands since 2021".
_IN_THE_YEAR = re.compile(r"[^a-zà-ÿ]{0,30}?\b(?:in|im|en|nel|i|em|anno)\b(?: [A-ZÀ-Ý][^.;]{0,40}?\b(?:in|im|en|nel|i|em|anno)\b)?[^.;\d]{0,20}\b20\d\d\b")

#: "Founded in 2012 by Bo Ray, Acme is now run by his daughter", "... and sold to Globex in 2020".
_AND_THEN = re.compile(r"\b(?:now|today|since|until|sold|bought|acquired|part of|belong\w*|death|died|late|heute|seit|bis|gehort|verkauft|ubernommen|aujourd'hui|depuis|vendue?|rachetee?|appartient|deces|hoy|desde|vendid[oa]|adquirid[oa]|"
                       r"pertenece|oggi|dal|vendut[oa]|acquisit[oa]|appartiene|scompars[oa]|nu|sinds|verkocht|overgenomen|overle\w+|(?:run|led|managed) by (?:his|her|their)|owned by the (?!two|three|founder)\w+|(?:taken|took) over|merged with|(?<!-)handed|passed (?:\w+ ){0,3}to|"
                       r"cedee?|reprise? (?:en|par)|dirigee? par|fait partie|forma parte|fa parte|faz parte|maakt deel uit|actualmente|en manos de|dirigid[oa]|(?:guidat|gestit)[oa] dal\w*|overgedragen|(?:drives|ejes) af|(?:drivs|ags) av|ubergeben)\b")


def founded_by(text: str, ours: Sequence[str]) -> list[str]:
    """Who founded this company, by a sentence that speaks of nobody else and gives the year: "Acme was founded in 2019 by Ann Lee", "Founded in 2019 by Ann Lee, Acme builds pumps". Not "Kim worked at a studio founded by
    Bo Ray", and not without the year: a founder may be dead for fifty years. (`proof` takes no year before 2010.)"""
    text = re.sub(r"\([^)]{0,60}\)|(?<=\b(?:Inc|Ltd))\.|(?<=\bCorp)\.|(?<=\bCo)\.|[™®]", "", text)
    for there in FOUNDED_BY.finditer(text):
        before, behind = _ENDED.split(text[:there.start()])[-1].split(), _ENDED.split(text[there.end():])[0][:240]
        some = _names_in(behind)
        starts = behind.find(some[0]) if some else 0
        if not some or not names.is_known(some[0]) or starts > 50 or any(word[0].isupper() for word in behind[:starts].split()):
            continue
        row = _row(some, behind)
        rest = behind[behind.find(row[-1]) + len(row[-1]):]
        if _AND_THEN.search(fold(rest)):
            continue
        if (re.search(r"\b20\d\d\b", " ".join([*before, there[0]])) or _IN_THE_YEAR.match(rest)) and (_speaks_of_us(before, ours) if before else _goes_on_with_us(rest, ours)):
            return row
    return []


def _begins_with_us(words: Sequence[str], ours: Sequence[str]) -> int:
    """How many of these words are our name: 2 of "Acme Pumps was", also where the website calls itself "Acme Pumps Leeds"."""
    mine = [letters for one in ours for letters in [titles.slug(one)] if len(letters) > 2]
    for size in range(min(6, len(words)), 0, -1):
        letters = titles.slug(" ".join(words[:size]))
        if letters in mine or len(letters) >= 4 and words[0][0].isupper() and any(one.startswith(letters) for one in mine):
            return size
    return 0


def _speaks_of_us(before: Sequence[str], ours: Sequence[str]) -> bool:
    """Nothing but our name and small words: "In 2019 Acme Ltd was", "The company was". Not "Acme is part of the Globex Group", "Our sister company was"."""
    at, size = next(((at, size) for at in range(len(before)) for size in [_begins_with_us(before[at:], ours)] if size), (0, 0))
    rest = [fold(word).strip(",") for word in (*before[:at], *before[at + size:])]
    return (size > 0 or any(word in _WE or word in _A_HOUSE for word in rest)) and all(word in _AROUND_US or word in _WE or word in _A_HOUSE or re.fullmatch(r"20\d\d", word) or find(word, "legal forms") for word in rest)


def _goes_on_with_us(behind: str, ours: Sequence[str]) -> bool:
    """", Acme builds pumps", " in Leeds in 2019, we build pumps". Not ", Globex sells shoes", ", our partner Globex", nor nothing at all: that may be about one of our brands."""
    words = behind.replace(",", " ").split()
    while words and (fold(words[0]) in _IN_A_TOWN or fold(words[0]) in listed("behind a name") or words[0].isdigit()):
        in_a_town = fold(words[0]) in _IN_A_TOWN and len(words) > 1 and words[1][0].isupper()
        words = words[1 + in_a_town:]
    plain = list(map(fold, words[:2]))
    return _begins_with_us(words, ours) > 0 or plain[:1] != [] and (plain[0] in _WE_ALONE or plain[0] in {*_WE, "the", "das", "die", "la", "l'", "el", "il", "het"} and plain[-1] in _A_HOUSE and (not "".join(words[2:3])[:1].isupper() or _begins_with_us(words[2:], ours) > 0))


def _is_of_a_daughter(title: str, ours: Sequence[str], in_law: Sequence[str]) -> bool:
    """"CEO of Acme Energy" in the news of Acme, which nowhere calls itself Acme Energy."""
    ends = _our_end(title, [one for one in ours if len(one) > 3])
    there = re.match(r" ([^\W\d_][\w-]*)", title[ends:]) if ends else None
    return there is not None and there[1][0].isupper() and not titles.posts(there[1]) and not any(hit.start <= 1 for hit in find(fold(title[ends:]), "legal forms")) and fold(there[1]) not in {word for one in (*ours, *in_law) for word in WORD.findall(fold(one))}


def _by_law(lines: Sequence[str], at: int, line: str) -> Iterator[tuple[str, str]]:
    """"Vertreten durch: Ann Lee und Bo Ray", "Directeur de la publication : Ann Lee", or the names in the lines below."""
    plain, places = fold_with_places(line)
    for hit in find(plain, "publisher", *titles.RUNS, *BY_LAW, "others on a legal page", "chairs", "helps", "deputy"):
        if hit.kind not in ("publisher", *titles.RUNS, *BY_LAW) or _is_of_a_part(plain, hit) or hit.kind == "publisher" and re.search("redac|redakt|toimitt", plain[hit.start:hit.end]) or (
                hit.kind.startswith("answers for the site") and _FOR_A_PART.match(plain, hit.end)):
            continue                        # nor does an editor in chief run the paper
        job, behind = line[places[hit.start]:places[hit.end - 1] + 1], line[places[hit.end - 1] + 1:]
        both = titles.OF_BOTH.match(behind)
        if both and hit.kind in titles.RUNS:    # "Geschäftsführer:in: Ann Lee"
            job, behind = job + both[0], behind[both.end():]
        if hit.kind == "founded" and not re.match(r"\s*:", behind):
            continue                        # "Company founder Robert Lee" in the menu of a legal page: he has been dead for eighty years
        if _A_THING.match(fold(behind[:160])):
            continue                            # "The owner of the photographs is Tim Roe", "Titular de las fotografías: Tim Roe"
        beside = _in_front(line, places[hit.start]) if hit.kind in titles.RUNS and not re.match(r"\s*:", behind) else ""
        if beside:                              # "Ann Lee, Geschäftsführerin": whoever stands behind it or in the next line has a job of their own
            if not line[:places[hit.start]].rstrip().endswith(beside):
                yield beside, job               # without a sign between them it may be a label as well: "Adına İmtiyaz Sahibi"
            continue
        here = list(_people(behind.rpartition(":")[2] if ":" in behind else behind))
        if behind.count(":") > 1 and any(map(names.is_known, names.names_in(behind.split(":")[1]))) and not any(name in behind.split(":")[1] for name in here):
            continue                            # "Geschäftsführer: Ann Lee – Prokurist: Bo Ray": who stands behind the last sign has another job. But "Inhaber: Elektro Karl Brandt, Ansprechpartner: Karl Brandt"
        if not here and hit.kind in titles.RUNS and _goes_on(behind, hit.about):
            if not titles.passed(fold(behind[:160])):               # "... war bis 2019 Herr Karl Brandt"
                yield from ((name, job) for name in names.names_in(behind[:160])[:1] if names.is_known(name))
            continue                            # "Geschäftsführer der Acme GmbH ist Herr Peter Lee.", and whoever stands in the next line is another one
        for below in lines[at + 1:at + 5] if not here else ():
            there = list(_people(below))
            if here and not there or not here and find(fold(below), "legal forms", "organisations", "by law", *titles.RUNS):
                break
            here += there
        if hit.kind in ("publisher", "answers for the site, in English"):          # "Directeur de la publication : Paul Blanc, directeur de la communication" keeps the website, and somebody else runs the house
            here = [name for name in here if not any(":" not in part and titles.posts(part) and all(post.fields for post in titles.posts(part)) for part in re.split(r",|\(| [-–—] ", behind.partition(name)[2])[1:2])]
        yield from ((name, job) for name in here)


#: "Verantwortlich für Anzeigen", "für den Vertrieb"; not "für den Inhalt", "für diese Website", "für die Datenverarbeitung", "für den Verein".
_FOR_A_PART = re.compile(r"\s+(?:fur|for|pour)\s+(?:(?:den|die|das|the|la|le|les|l')\s*)?(?:gesamten?\s+)?(?!\w*(?:verein|club|klub|agentur|buro|studio|erei\b|schule|shop|haus|verlag|betrieb))(?:anzeigen|werbung|werbe|inserat|vertrieb|verkauf|herstellung|marketing|druck|satz\b|layout|gestaltung|grafik|design|technik|programmierung|umsetzung|foto|bild|abonn|"
                         r"leserservice|media|sport|lokal|politik|wirtschaft|kultur|feuilleton|regional|advertis|ads\b|sales|distribution|production|printing|publicite|diffusion|vente)")
_A_TASK = frozenset("product task process project data system service risk account budget asset story application content feature backlog ticket issue solution platform value category copyright photo image trademark control "
                    "policy document page rights right logo design artwork epic journey problem incident change record records release requirement requirements programme program plan device vehicle pet dog cat horse beneficial patent template form procedure file campaign".split())
_A_CRAFT = frozenset("art photo picture casting music fashion editorial creative technical visual film".split())


def _is_of_a_part(plain: str, hit: Hit) -> bool:
    """"Product Owner" owns nothing, and "Art Director" and "Directeur technique" direct a part. But "Hotel Owner" and "Sole Director"."""
    if hit.kind not in ("owns", "directs"):
        return False
    before, behind = re.search(r"(?:^|[\s(])([^\W\d_]+)[ -]$", plain[:hit.start]), re.match(r" (?:(?:de|des|der|du|d|della|dei|del|of|for)\b['’ ])?(?:la |les |l['’])?(?=\w)", plain[hit.end:])
    if before and hit.about == "en" and (before[1] in _A_TASK or plain[:hit.start].endswith("intellectual property ") if hit.kind == "owns" else before[1] in _A_CRAFT or bool(find(before[1], "fields", "other fields"))):
        return True                         # but "Registered owner", "Salon owner", "Statutory director"
    return bool(behind and hit.kind == "directs" and any(one.start == 0 for one in find(plain[hit.end + behind.end():][:60], "fields", "other fields")))


_IN_HER_CAPACITY = frozenset("as her his their capacity function als ihrer seiner eigenschaft funktion en qualite sa in qualita sua calidad su como qualidade sua hoedanigheid egenskap av".split())


def _in_front(line: str, end: int) -> str:
    """The person whose name begins a line, where nothing but titles, degrees and small words stand between it and this place: "Ann Lee, LL.M. (Chair and CEO", "Ann Lee, en qualité de gérante"."""
    name = names.clean(re.split(r"[,;:|(]|\s[-–—]\s", line[:end])[0])
    if not names.is_known(name) or name not in line[:end]:
        return ""
    plain = fold(line[line.index(name) + len(name):end])
    for hit in reversed(find(plain, *titles.RUNS, "chairs", *titles.OF_A_PART, "beside a job", "behind a name", "and")):
        plain = plain[:hit.start] + plain[hit.end:]
    return name if all(word in listed("small words") or word in _IN_HER_CAPACITY for word in WORD.findall(plain)) else ""


#: In the letters of the page: "è" and "é" are "is" in Italian and Portuguese, "e" is "and". "Son" is French for "his", and "on" is English.
_IS = {"": re.compile(r"\b(?:ist|sind|war|waren|is|are|was|were|est|sont|était|es|era|è|é|sono|são|zijn|jest|je|byl|är|er)\b", re.I)}
_IS |= {"es": re.compile(_IS[""].pattern.replace("es|", "es|son|"), re.I), "sv": re.compile(_IS[""].pattern.replace("es|", "es|on|"), re.I)}
#: "of the photographs", "der Bildrechte", right behind the word for an owner. Not "of Wright & Sons", "der Albrecht GmbH", "der Acme Bildungswerk GmbH".
_A_THING = re.compile(r"[\W_]*(?:[^\W\d_]{1,3}\W+|(?:the|all|any|der|des|die|den|aller|alle|dieser|these|this|les|las|los|dei|degli|delle|della|dello|dell|toutes?|tous|todas?|todos|tutt[ei]|het|sole|exclusive)\W+){0,4}"
                      r"(?:copyrights?|intellectual property|urheberrecht\w*|photos|photograph(?:s|ies)|fotos|fotograf(?:ie|ien|ias)|bilder[n]?|bildrecht\w*|bildmaterial\w*|images|imagenes|imagens|immagini|pictures|aufnahmen|"
                      r"beelden|beeldrecht\w*|zdjec|markenrecht\w*|trademarks|rechten?|nutzungsrecht\w*|rights|droits|derechos|diritti|illustrationen|illustrations|texten?|texts|textes)\b")


def _goes_on(behind: str, about: str = "") -> bool:
    """Behind the job the line says more than titles, small words and the name of a company: it is a sentence. Not "Geschäftsführer (einzelvertretungsberechtigt und von § 181 BGB befreit):"."""
    plain = fold(behind[:200])
    if not _IS.get({"fi": "sv"}.get(about, about), _IS[""]).search(behind[:200]) or re.search(r":\s*$", behind):
        return False
    for hit in reversed(find(plain, *titles.RUNS, *BY_LAW, "chairs", "and", "at", "small words", "articles", "legal forms", "organisations")):
        plain = plain[:hit.start] + " " + plain[hit.end:]
    return len(WORD.findall(plain)) >= 3


_A_STREET = re.compile(r"(?:.*(?:str|strasse|weg|gasse|platz|allee|damm|ufer|steig|chaussee|stieg|pfad|straat|laan|gatan|vagen|vegen|vej|gade|utca)|street|road|avenue|lane|drive|square|rue|via|viale|piazza|calle|avenida|plaza|rua|ulica|ul|ring|markt|hof|am|an|im|auf|zum|zur|in)\.?")


_A_NUMBER = re.compile(r"\s[1-9]\d{0,2}(?:\s?[a-zA-Z]|[a-z]{2,3})?(?![\w/])(?!\s\d{2,3}\b)")            # of a house, and no telephone


_ALSO_A_FAMILY = frozenset("damm ring hof platz steig weg ufer stieg pfad lane street plaza laan square".split())
_ENDS_A_STREET = re.compile(r"\s\d{1,3}\s?[a-zA-Z]?(?:\s*$|\s(?:[A-Z]{1,2}-?\s?)?\d{4,5}\b)")


def _without_a_street(text: str, behind: str) -> str:
    """"Ann Lee Rosenweg" of "Ann Lee Rosenweg 12, 12345 Musterstadt": where only a space stands between them, her street became a part of her name. But Karl Heinz Damm and Mary Ann Lane are called so,
    where another street comes behind it, or something else than the end of an address. `behind`: from the number on."""
    words = text.split()
    streets = [at for at, word in enumerate(words) if at >= 2 and _A_STREET.fullmatch(fold(word))]
    if streets and fold(words[streets[0]]) in _ALSO_A_FAMILY and all(word[0].islower() or names.listed_first(word) for word in words[1:streets[0]]) and (len(streets) > 1 or not _ENDS_A_STREET.match(behind)):
        del streets[0]
    at = streets[0] if streets else 0
    at -= at > 2 and fold(words[at - 1]).endswith("er") and fold(words[at]).startswith("str")               # "Elgendorfer Str."
    return " ".join(words[:at]) if at else text


def _people(text: str) -> Iterator[str]:
    """A row of names, until something else comes: "Ann Lee, Bo Ray (CEO), Main Street 1"."""
    for piece in _NEXT.split(text[:300]):
        further = _FURTHER.search(piece)
        own = piece[:further.start()].strip() if further else piece.strip()
        name = person_in(_without_a_street(own, piece[further.start():]) if further and _A_NUMBER.match(piece, further.start()) else own)          # "Karl Heinz Damm" and "Jan van der Laan" are people
        behind = re.search(r":\s*(\S.*)", piece)
        if name and not (behind and not names.is_known(name) and not titles.posts(behind[1])):
            yield name
        elif name or piece.strip() and not find(fold(piece), "beside a job", "behind a name", "before a name", *titles.RUNS):
            return                              # "Numéro de TVA : FR 12" is the name of a number
