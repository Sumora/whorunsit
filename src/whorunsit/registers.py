"""Official company registers that anybody may read, for whoever a website does not name.

    officers(website, company, sheets)      who stands in the register of the company's country today

A company is found by the registration number its own website prints, or by its name together with its town, else not at all. Only registers whose terms allow
this are asked; the sentence that allows it stands beside each one, as read on 26 December 2026. Birth dates, addresses and shares, which some of them send
along, are dropped before anything else sees them."""
from __future__ import annotations

import base64
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote, urlencode

from .lines import Sheet
from .titles import slug
from .web import USER_AGENT, _trusted
from .words import fold

Get = Callable[[str], Any]                  # an address and what is there, read as JSON; None when there is nothing
PATIENCE = 20.0


@dataclass(frozen=True)
class Officer:
    """Somebody a register names, and as what."""
    name: str
    job: str                                # as the register writes it
    chief: bool                             # this post runs the company; else it only stands for it in law, or sits on its board
    register: str
    url: str                                # where anybody can look it up
    company: str = ""


@dataclass(frozen=True)
class _Register:
    name: str
    allows: str                             # the sentence, or the licence it names
    terms: str
    numbers: re.Pattern[str]                # how a website prints the number, with the label in front of it
    valid: Callable[[str], bool]
    ask: Callable[[str, Get], list[Officer]]
    find: Callable[[str, str, set[str], Get], str]      # website, company, towns -> number


def officers(website: str, company: str, sheets: Iterable[tuple[str, str, Sheet]], get: Get | None = None, country: str = "") -> list[Officer]:
    """Who stands in the register, those who run the company first. Nobody when the company cannot be found beyond doubt."""
    get, sheets = get or fetch, list(sheets)
    lines = [line for kind, _, sheet in sheets for line in (sheet.lines if kind != "news" else ())]
    text = "\n".join(line for line in lines if len(line) < 1500)
    ending = website.rpartition(".")[2].lower()
    for land in _lands(country, ending, text):
        its = REGISTERS[land]
        printed = [re.sub(r"\D", "", found[1]) for found in its.numbers.finditer(text)]
        numbers = list(dict.fromkeys(number for number in printed if its.valid(number)))
        if len(numbers) > 3:
            return []                       # a group that lists its companies
        number = numbers[0] if len(numbers) == 1 else ""
        if not number and company and land in (_ENDINGS.get(ending), _COUNTRIES.get(fold(country).strip())):
            number = its.find(website, company, {fold(line) for line in lines if len(line) <= 200}, get)
            number = number if not numbers or number in numbers else ""
        if number:
            return sorted(its.ask(number, get), key=lambda one: not one.chief)
    return []


def _lands(country: str, ending: str, text: str) -> list[str]:
    known = _COUNTRIES.get(fold(country).strip(), "") if country else ""
    if known or country:
        return [known] if known in REGISTERS else []
    if ending in _ENDINGS:
        return [_ENDINGS[ending]]
    return [land for land, sign in _SIGNS.items() if sign.search(text)][:1] if len(ending) > 2 or ending in ("eu", "io", "co", "ai", "me") else []


# The numbers.

def _eleven(weights: Sequence[int], number: str) -> int:
    return sum(weight * int(sign) for weight, sign in zip(weights, number)) % 11


def _is_norwegian(number: str) -> bool:
    rest = _eleven((3, 2, 7, 6, 5, 4, 3, 2), number) if len(number) == 9 else 1
    return len(number) == 9 and number[0] in "89" and (11 - rest) % 11 == int(number[8])


def _is_czech(number: str) -> bool:
    return len(number) == 8 and (11 - _eleven((8, 7, 6, 5, 4, 3, 2), number)) % 10 == int(number[7])


def _is_french(number: str) -> bool:
    if len(number) not in (9, 14):
        return False
    digits = [int(sign) for sign in number[:9]]
    return sum(digit if at % 2 == 0 else sum(divmod(2 * digit, 10)) for at, digit in enumerate(digits)) % 10 == 0


# Norway.

_BRREG = "https://data.brreg.no/enhetsregisteret/api/enheter"


def _norway(number: str, get: Get) -> list[Officer]:
    found: dict[str, list[str]] = {}
    for group in (get(f"{_BRREG}/{number}/roller") or {}).get("rollegrupper", []):
        for role in group.get("roller", []):
            person = role.get("person") or {}
            if not role.get("avregistrert") and not person.get("erDoed") and person.get("navn"):
                name = person["navn"]
                found.setdefault(role["type"]["kode"], []).append(" ".join(name[part] for part in ("fornavn", "mellomnavn", "etternavn") if name.get(part)))
    if "INNH" in found:
        return []                           # a sole trader is a private person
    url = f"https://virksomhet.brreg.no/nb/oppslag/enheter/{number}"
    called = (get(f"{_BRREG}/{number}") or {}).get("navn", "") if found else ""
    return [Officer(name, job, code == "DAGL", "Brønnøysundregistrene", url, called)
            for code, job in (("DAGL", "Daglig leder"), ("LEDE", "Styrets leder")) for name in found.get(code, [])]


def _in_norway(website: str, company: str, _: set[str], get: Get) -> str:
    there = ((get(f"{_BRREG}?{urlencode({'hjemmeside': website, 'size': 20})}") or {}).get("_embedded") or {}).get("enheter", [])
    named = [one for one in there if _alike(one.get("navn", ""), company)] if company else []
    some = named or there
    return some[0]["organisasjonsnummer"] if len(some) == 1 else ""


# France.

_SIRENE = "https://recherche-entreprises.api.gouv.fr/search"
_RUNS_FR = re.compile(r"^(?:gerant|co-?gerant|president|presidente|president de sas|president directeur general|president-directeur general|president du conseil d'administration et "
                      r"directeur general|directeur general|president du directoire|gerant associe|associe gerant|directeur general unique)\b(?! du conseil| de(?: la)? surveillance)")


def _france(number: str, get: Get) -> list[Officer]:
    for one in (get(f"{_SIRENE}?{urlencode({'q': number[:9], 'minimal': 'true', 'include': 'dirigeants,siege', 'per_page': 1})}") or {}).get("results", []):
        if one.get("siren") != number[:9] or one.get("etat_administratif") != "A" or one.get("statut_diffusion") != "O":
            return []
        if one.get("opposition_diffusion_commerciale") is not False or str(one.get("nature_juridique", "")).startswith("1"):
            return []                       # they do not want to be written to; or a sole trader
        url = f"https://annuaire-entreprises.data.gouv.fr/entreprise/{number[:9]}"
        people = [(f"{(who.get('prenoms') or '').split(' ')[0].title()} {(who.get('nom') or '').split(' (')[0].title()}".strip(), who.get("qualite") or "")
                  for who in one.get("dirigeants") or [] if who.get("type_dirigeant") == "personne physique" and who.get("nom")]
        return [Officer(name, job, bool(_RUNS_FR.match(fold(job))), "Recherche d'entreprises (INSEE, INPI)", url, one.get("nom_raison_sociale") or "") for name, job in people]
    return []


def _in_france(_: str, company: str, texts: set[str], get: Get) -> str:
    there = (get(f"{_SIRENE}?{urlencode({'q': company, 'minimal': 'true', 'include': 'siege', 'etat_administratif': 'A', 'per_page': 10})}") or {}).get("results", [])
    return _only_one((one.get("siren", ""), one.get("nom_raison_sociale") or one.get("nom_complet") or "", (one.get("siege") or {}).get("libelle_commune") or "",
                      (one.get("siege") or {}).get("code_postal") or "") for one in there)(company, texts)


# Czechia.

_ARES = "https://ares.gov.cz/ekonomicke-subjekty-v-be/rest"


def _czechia(number: str, get: Get) -> list[Officer]:
    records = (get(f"{_ARES}/ekonomicke-subjekty-vr/{number}") or {}).get("zaznamy", [])
    found, called = [], next((one["hodnota"] for one in (records[0].get("obchodniJmeno") or []) if not one.get("datumVymazu")), "") if records else ""
    for organ in (records[0].get("statutarniOrgany") or []) if records else []:
        if organ.get("datumVymazu") or organ.get("typOrganu") == "PROKURA":
            continue
        for member in organ.get("clenoveOrganu") or []:
            person, post = member.get("fyzickaOsoba") or {}, ((member.get("clenstvi") or {}).get("funkce") or {}).get("nazev") or ""
            if not member.get("datumVymazu") and person.get("prijmeni"):
                is_director = "jednatel" in fold(organ.get("nazevOrganu") or "") or "jednatel" in fold(member.get("nazevAngazma") or "") or "jednatel" in fold(post)
                job = "Jednatel" if is_director else (post or organ.get("nazevOrganu") or "")
                found.append(Officer(f"{person.get('jmeno', '').title()} {person['prijmeni'].title()}", job, is_director, "ARES", f"https://ares.gov.cz/ekonomicke-subjekty?ico={number}", called))
    return found


def _in_czechia(_: str, company: str, texts: set[str], get: Get) -> str:
    there = (get(f"{_ARES}/ekonomicke-subjekty/vyhledat#{json.dumps({'obchodniJmeno': company, 'start': 0, 'pocet': 10}, ensure_ascii=False)}") or {}).get("ekonomickeSubjekty", [])
    return _only_one((one.get("ico", ""), one.get("obchodniJmeno", ""), (one.get("sidlo") or {}).get("nazevObce") or "", str((one.get("sidlo") or {}).get("psc") or ""))
                     for one in there)(company, texts)


# Slovakia.

_RPO = "https://api.statistics.sk/rpo/v1"


def _slovakia(number: str, get: Get) -> list[Officer]:
    there = (get(f"{_RPO}/search?identifier={number}") or {}).get("results", [])
    if len(there) != 1 or there[0].get("termination"):
        return []
    called = next((one["value"] for one in there[0].get("fullNames", []) if not one.get("validTo")), "")
    entity, today, found = get(f"{_RPO}/entity/{there[0]['id']}") or {}, time.strftime("%Y-%m-%d"), []
    for one in entity.get("statutoryBodies", []):
        person, job = one.get("personName") or {}, (one.get("stakeholderType") or {}).get("value") or ""
        if person.get("familyNames") and (one.get("validTo") or "9999") >= today:
            name = " ".join([*person.get("givenNames", []), *person["familyNames"]])
            found.append(Officer(name, job, "konatel" in fold(job), "Register právnických osôb", f"https://rpo.statistics.sk/rpo/#search?identifier={number}", called))
    return list({one.name: one for one in found}.values())


# Latvia.

_LV = "https://data.gov.lv/dati/lv/api/3/action/datastore_search?resource_id=e665114a-73c2-4375-9470-55874b4cfa6b"


def _latvia(number: str, get: Get) -> list[Officer]:
    wanted = quote(json.dumps({"at_legal_entity_registration_number": int(number)}))
    rows = ((get(f"{_LV}&limit=20&filters={wanted}") or {}).get("result") or {}).get("records", [])
    board = [row for row in rows if row.get("entity_type") == "NATURAL_PERSON" and row.get("governing_body") == "EXECUTIVE_BOARD"]
    found = []
    for row in board:
        last, _, first = (row.get("name") or "").partition(" ")
        job = "Valdes priekšsēdētājs" if row.get("position") == "CHAIR_OF_BOARD" else "Valdes loceklis"
        found.append(Officer(f"{first} {last}".strip(), job, row.get("position") == "CHAIR_OF_BOARD" or len(board) == 1, "Uzņēmumu reģistrs", f"https://info.ur.gov.lv/#/data-search?q={number}"))
    return found


# The United Kingdom, with a key of your own (free).

_CH = "https://api.company-information.service.gov.uk"


def _britain(number: str, get: Get) -> list[Officer]:
    number = number.zfill(8)
    called = (get(f"{_CH}/company/{number}") or {}).get("company_name", "")
    rows = (get(f"{_CH}/company/{number}/officers?items_per_page=50") or {}).get("items", [])
    found = []
    for row in rows:
        if row.get("officer_role") == "director" and not row.get("resigned_on"):
            last, _, first = (row.get("name") or "").partition(", ")
            found.append(Officer(f"{first} {last.title()}".strip(), "Director", False, "Companies House", f"https://find-and-update.company-information.service.gov.uk/company/{number}/officers", called))
    return [Officer(one.name, one.job, True, one.register, one.url, called) for one in found] if len(found) <= 2 else found


def _in_britain(_: str, company: str, texts: set[str], get: Get) -> str:
    there = (get(f"{_CH}/search/companies?{urlencode({'q': company, 'items_per_page': 10})}") or {}).get("items", [])
    return _only_one((one.get("company_number", ""), one.get("title", ""), (one.get("address") or {}).get("locality") or "", (one.get("address") or {}).get("postal_code") or "")
                     for one in there if one.get("company_status") == "active")(company, texts)


# Name and town.

def _alike(one: str, other: str) -> bool:
    return bool(slug(one)) and slug(one) == slug(other)


def _only_one(rows: Iterator[tuple[str, str, str, str]]) -> Callable[[str, set[str]], str]:
    """The number of the only company with this name whose town, or whose postal code, stands on the website."""
    some = list(rows)

    def choose(company: str, texts: set[str]) -> str:
        whole = " ".join(texts)
        fits = [number for number, name, town, code in some if number and _alike(name, company)
                and (len(town) > 2 and re.search(rf"\b{re.escape(fold(town))}\b", whole) or len(code) > 3 and fold(code).replace(" ", "") in whole.replace(" ", ""))]
        return fits[0] if len(fits) == 1 else ""
    return choose


def is_theirs(officer: Officer, company: str) -> bool:
    """Whether the register speaks of the company that was asked for, not of the one that keeps the website."""
    mine, its = slug(company), slug(officer.company)
    return not mine or not its or mine in its or its in mine


def _nobody(*_: Any) -> str:
    return ""


REGISTERS: dict[str, _Register] = {
    "no": _Register("Brønnøysundregistrene", "Datasettene følger Norsk lisens for åpne data (NLOD). Det er ikke nødvendig å registrere seg for å ta datasettet i bruk.",
                    "https://www.brreg.no/bruke-data-fra-bronnoysundregistrene/datasett-og-api/",
                    re.compile(r"(?i)(?:org(?:anisasjons)?\.?\s?-?(?:nr|nummer|no)?\.?|foretaksregisteret|\bNO)\s{0,3}:?\s{0,3}(?:NO\s?)?(\d{3}[\s.]?\d{3}[\s.]?\d{3})(?!\d)"),
                    _is_norwegian, _norway, _in_norway),
    "fr": _Register("Recherche d'entreprises", "Licence Ouverte 2.0; companies that object to canvassing are marked, and we leave them out",
                    "https://recherche-entreprises.api.gouv.fr/docs/",
                    re.compile(r"(?i)(?:siren|siret|r\.?c\.?s\.?|immatricul\w+|num[ée]ro)[^\d\n]{0,60}(\d{3}[\s. ]?\d{3}[\s. ]?\d{3}(?:[\s. ]?\d{3}[\s. ]?\d{2})?)(?!\d)"),
                    _is_french, _france, _in_france),
    "cz": _Register("ARES", "Služby může využívat každý, pokud bude respektovat podmínky provozu.", "https://ares.gov.cz/stranky/vyvojar-info",
                    re.compile(r"(?i)\bi[čc]o?\b\s{0,3}:?\s{0,3}(?:CZ)?(\d{3}\s?\d{2}\s?\d{3})(?!\d)"), _is_czech, _czechia, _in_czechia),
    "sk": _Register("Register právnických osôb", "CC BY 4.0", "https://api.statistics.sk/rpo/v1", re.compile(r"(?i)\bi[čc]o\b\s{0,3}:?\s{0,3}(\d{2,3}\s?\d{3}\s?\d{2,3})(?!\d)"),
                    _is_czech, _slovakia, _nobody),
    "lv": _Register("Uzņēmumu reģistrs", "CC0 1.0", "https://data.gov.lv/dati/lv/dataset/officers",
                    re.compile(r"(?i)(?:re[ģg]\.?[^\d\n]{0,25}|\bLV\s?)(4\d{10})(?!\d)"), lambda number: len(number) == 11, _latvia, _nobody),
    "gb": _Register("Companies House", "free of charge and with no restriction on re-use; needs your own free key in COMPANIES_HOUSE_KEY",
                    "https://developer.company-information.service.gov.uk/",
                    re.compile(r"(?i)(?:compan(?:y|ies)[^\d\n]{0,50}|regist(?:ered|ration)[^\d\n]{0,60})\b((?:0\d|1[0-7])\d{6}|[1-9]\d{6})(?!\d)"),
                    lambda number: len(number) in (7, 8), _britain, _in_britain),
}
_ENDINGS = {"no": "no", "fr": "fr", "cz": "cz", "sk": "sk", "lv": "lv", "uk": "gb"}
_COUNTRIES = {"norway": "no", "nor": "no", "norge": "no", "no": "no", "france": "fr", "fra": "fr", "fr": "fr", "czechia": "cz", "czech republic": "cz", "cze": "cz", "cz": "cz",
              "slovakia": "sk", "svk": "sk", "sk": "sk", "latvia": "lv", "lva": "lv", "lv": "lv", "united kingdom": "gb", "gbr": "gb", "gb": "gb", "uk": "gb", "england": "gb",
              "scotland": "gb", "wales": "gb"}
_SIGNS = {"no": re.compile(r"(?i)\borg(?:anisasjons)?\.?\s?(?:nr|nummer)\b"), "fr": re.compile(r"(?i)\bsire[nt]\b|\br\.?c\.?s\.? "), "gb": re.compile(r"(?i)registered in (?:england|scotland|wales)"),
          "cz": re.compile(r"(?i)\bičo?:?\s?\d{3}\s?\d{2}\s?\d{3}\b.{0,200}\bCZ\d{8}|krajsk\w+ soud|městsk\w+ soud")}


# Reading them.

_LOCK, _LAST = threading.Lock(), {}         # when each register was asked last
_PAUSE = {"data.brreg.no": 10.0}            # its robots.txt asks for that; the others name no such number, so a second


def fetch(address: str) -> Any:
    """What a register answers, as JSON. None when it gives nothing. An address with a # is a question whose body stands behind it."""
    url, _, body = address.partition("#")
    host = url.split("/")[2]
    key = os.environ.get("COMPANIES_HOUSE_KEY", "").strip()
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"} | ({"Content-Type": "application/json"} if body else {})
    if host == "api.company-information.service.gov.uk":
        if not key:
            return None
        headers["Authorization"] = "Basic " + base64.b64encode(f"{key}:".encode()).decode()
    with _LOCK:
        turn = max(time.monotonic(), _LAST.get(host, 0.0) + _PAUSE.get(host, 1.0))
        _LAST[host] = turn
    time.sleep(max(0.0, turn - time.monotonic()))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body.encode() if body else None, headers), timeout=PATIENCE, context=_trusted()) as answer:
            return json.loads(answer.read(5_000_000))
    except (OSError, ValueError, urllib.error.URLError):
        return None
