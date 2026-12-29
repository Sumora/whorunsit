"""Which pages of a website say who leads the company, the most telling first: the team, the legal page, the organisation, "about us", contact, and
where none of these names anybody, their own news.

A website is looked through the way a person does it: from the front page to whatever sounds best, and from there on. What a page links is known only once it is
read, so the next one is chosen after each. Where the front page shows hardly a link, because only a script builds its menu, the site map helps."""
from __future__ import annotations

import re
from urllib.parse import unquote, urljoin, urlsplit

from .lines import Sheet
from .names import listed_first
from .removed import registrable
from .titles import slug
from .words import WORD, find, fold, listed

CORE = 6                        # so many pages are read in any case, when they sound right
MOST_PAGES = 12                 # and so many at most, the front page included, while nobody has been named

_SOUNDS = {"team": 100, "law": 92, "order": 78, "about": 74, "contact": 62, "person": 46, "signed": 34, "news": 24, "article": 12}
_ONCE_MORE = {"team": 14, "law": 60, "order": 12, "about": 16, "contact": 22, "person": 14, "signed": 6, "news": 6, "article": 5}       # what a kind loses with every page of it
_INSIDE = {     # what tells the kind of a page in a longer address: "our-leadership-team", "impressum-agb", but not "team-building"
    "team": re.compile(r"\b(?:leadership|vorstand|equipe|equipo|squadra|zespol|csapat|ansprechpartner|gesch(?:a|ae)ftsf(?:u|ue)hrung|gesch(?:a|ae)ftsleitung|unternehmensf(?:u|ue)hrung|who we are|our people|"
                       r"(?<!for )team(?! (?:building|plan|pricing|chat|inbox|management)\b)|ledelse|ledning|medewerkers|ansatte|medarbejdere|medarbetare|henkilokunta|organigram\w*|zarzad|vedeni|mitarbeiter|founders?|owners?)\b"),
    "law": re.compile(r"\b(?:impressum|imprint|mentions legales|aviso legal|note legali|colofon)\b"),
    "order": re.compile(r"\b(?:governance|organisation|organization|board of directors|management board|executive board|bolagsstyrning|letters? from|message from|raad van bestuur|organi societari)\b"),
    "about": re.compile(r"\b(?:about us|about the|ueber uns|uber uns|qui sommes nous|quienes somos|sobre nosotros|chi siamo|over ons|om oss|om os|o nas|o nama|history|our story|heritage|historia|histoire|storia|geschichte|historie)\b"),
    "contact": re.compile(r"\b(?:contact|kontakt|yhteystiedot|contatti|contacto)\b")}
_NOT_THERE = re.compile(r"careers?|jobs?/|/jobs?\b|teams?/(?:pricing|features)|for-teams|peopleops|/products?/|/solutions?/|case-stud|privacy|/terms|cookie|/shop/|/cart|/tag/|/category/|/author/|/kategorie/|/categoria/|/feed\b|wp-json|"
                        r"team-?building|testimonial|refund|shipping", re.I)
#: Without a model, where every page has to be worth it: the handbook of a product has pages about "teams" and "organizations" too, and they are not those of the company.
_A_HANDBOOK = re.compile(r"^https?://(?:docs?|documentation|developers?|manual|api|status|learn|academy)\.|"
                         r"/(?:docs?|documentation|changelog|api|reference|guides?|integrations?|templates?|examples?|tutorials?|courses?|books?|catalog(?:ue)?|use-?cases?)/|/[\w-]*\b(?:red|blue)-team\b", re.I)
#: Whoever sells for the company has a page on its website, with an imprint and a chief of their own.
_OF_A_DEALER = re.compile(r"/[^/]*(?:haendler|handler|dealer|forhandler|aterforsaljare|concessionn?a|franchise|reseller|distributor)[^/]*/[^/]+/", re.I)
_A_TARIFF = re.compile(r"/(?:[\w-]+-)?teams/?$", re.I)
#: "/es/company/leadership" says what "/company/leadership" has said.
_A_LANGUAGE = re.compile(r"^([^/]+)/(?:[a-z]{2}(?:[-_][a-z]{2,4})?)(?=/)", re.I)
#: Below these stand the houses of others, or one branch of many.
_OF_A_PLACE = re.compile(r"/(?:find-(?:us|a|your)|where-to|her-finner-du[^/]*|locations?|branches|members?|dealers?|partners?|stores?|avdeling(?:er)?|medlemm\w*|forhandler\w*|aterforsaljare|standorte?|filialen?|mitglieder|haendler|handler|agences|magasins|adherents|"
                         r"sedes|sedi|oficinas|vestigingen|leden|oddzialy|toimipisteet)/", re.I)
_A_FILE = re.compile(r"\.(?:pdf|jpe?g|png|gif|webp|svg|zip|docx?|xlsx?|pptx?|mp[34]|ics|css|js)$|/(?:log-?(?:in|out)|sign-?(?:in|out|up)|admin|wp-admin|cart|checkout|account)(?:/|$)", re.I)
_A_PERSON = re.compile(r"(?:about|meet|over|om|ueber|uber|sobre|bio|a propos de) ([a-z]{2,15})(?: [a-z]{2,20}){0,2}")
_ENDING = re.compile(r"\.(?:html?|php\d?|aspx?|jsp)$", re.I)
#: Where a page of the kind usually is, for a menu that only a script shows.
_GUESSES = {"": (("team", "/team"), ("about", "/about"), ("about", "/about-us"), ("contact", "/contact")),
            "de": (("team", "/team"), ("about", "/ueber-uns")), "at": (("team", "/team"), ("about", "/ueber-uns")), "ch": (("team", "/team"), ("about", "/ueber-uns")),
            "fr": (("team", "/equipe"), ("about", "/a-propos")), "es": (("about", "/quienes-somos"), ("contact", "/contacto")), "it": (("about", "/chi-siamo"), ("contact", "/contatti")),
            "nl": (("team", "/team"), ("about", "/over-ons")), "no": (("about", "/om-oss"), ("contact", "/kontakt")), "se": (("about", "/om-oss"), ("contact", "/kontakt")),
            "dk": (("about", "/om-os"), ("contact", "/kontakt")), "fi": (("about", "/yritys"), ("contact", "/yhteystiedot")), "pl": (("about", "/o-nas"), ("contact", "/kontakt")),
            "cz": (("about", "/o-nas"), ("contact", "/kontakt")), "br": (("about", "/quem-somos"), ("contact", "/contato")), "pt": (("about", "/quem-somos"), ("contact", "/contactos")),
            "hr": (("about", "/o-nama"), ("contact", "/kontakt")), "ro": (("about", "/despre-noi"), ("contact", "/contact")), "lt": (("about", "/apie-mus"), ("contact", "/kontaktai"))}
_BY_NUMBER = re.compile(r"^[^?]*/\?(?:page_id|p|page|id)=\d{1,6}$")            # an old WordPress
_LAWS = {"de": "/impressum", "at": "/impressum", "ch": "/impressum", "fr": "/mentions-legales", "es": "/aviso-legal"}
_MAP = re.compile(r"<loc>\s*(?:<!\[CDATA\[\s*)?([^<\s\]]{10,400})", re.I)       # never one \s* right behind another: a page of spaces would take hours


class Tour:
    """The pages of one website, in the order in which they are worth reading. `sparing`: without the handbooks of products, and no page in a second language."""

    def __init__(self, front: str, sheet: Sheet, sparing: bool = False) -> None:
        self.front, self._home, self._sparing = front, registrable(front), sparing
        self._known: dict[str, tuple[str, int]] = {}            # address: its kind, and how well it sounds
        self._been, self._read = {_same(front)}, {_plainly(front)}
        self._taken: dict[str, int] = {}
        self._mapped = False
        self.see(front, sheet)
        land = (urlsplit(front).hostname or "").rpartition(".")[2]
        kinds = {kind for kind, _ in self._known.values()}
        if not kinds & {"team", "about", "order"}:
            for kind, path in _GUESSES.get(land, _GUESSES[""]):
                self._known.setdefault(urljoin(front, path), (kind, _SOUNDS[kind] - 30))
        if land in _LAWS and "law" not in kinds:
            self._known.setdefault(urljoin(front, _LAWS[land]), ("law", _SOUNDS["law"] - 20))

    def see(self, url: str, sheet: Sheet, kind: str = "") -> None:
        """Take in what a page links. The page above one that is linked is there as well."""
        self._read.add(_plainly(url))
        base = join(url, sheet.about.get("base", "")) or url
        links: dict[str, list[str]] = {}
        for words, href, _ in sheet.links[:1500]:
            try:
                address = urljoin(base, href).split("#")[0] if "mailto:" not in href else ""
                address = address if _BY_NUMBER.search(address) else address.split("?")[0].rstrip("/")
                path = urlsplit(address).path
            except ValueError:
                continue                            # "http://[your-website]": one broken link is not a broken page
            links.setdefault(address, []).append(words)
            parts = path.strip("/").split("/")
            for up in range(1, min(len(parts), 4)):
                links.setdefault(address.rsplit("/", up)[0], [])
        self._weigh(links)
        if kind == "news":                          # what a page of news lists are its articles, wherever they lie
            for address in links:
                if registrable(address) == self._home and len(_bare(address.rsplit("/", 1)[-1]).split()) >= 5 and not _NOT_THERE.search(address):
                    self._known.setdefault(address, ("article", _SOUNDS["article"]))

    def map_needed(self) -> bool:
        """Whether to look at the site map now: once, when the links have not led to anybody."""
        needed, self._mapped = not self._mapped, True
        return needed

    def take_map(self, text: str) -> list[str]:
        """Take in a site map. Gives the addresses of further maps it names, the one of the plain pages first."""
        found = [one for one in _MAP.findall(text[:2_000_000])[:5000] if join(one)]
        maps = [one for one in found if urlsplit(one).path.endswith(".xml") and registrable(one) == self._home]
        self._weigh({one.rstrip("/"): [] for one in found if one not in maps})
        return sorted(maps, key=lambda one: (not re.search(r"page", one), re.search(r"product|tag|categor|author|image|video", one) is not None))[:2]

    def back(self, page: tuple[str, str, int]) -> None:
        """Not read after all."""
        self._been.discard(_same(page[1]))
        self._taken[page[0]] -= 1

    def next(self, least: int = 1) -> tuple[str, str, int] | None:
        """Kind, address and worth of the page to read now; None when no other is worth at least so much."""
        best = max(((min(worth - self._taken.get(kind, 0) * _ONCE_MORE[kind], worth // 10 if self._is_a_copy(address) else worth), -len(address), kind, address)
                    for address, (kind, worth) in self._known.items() if _same(address) not in self._been), default=None)
        if not best or best[0] < least:
            return None
        worth, _, kind, address = best
        self._been.add(_same(address))
        self._taken[kind] = self._taken.get(kind, 0) + 1
        return kind, address, worth

    def _is_a_copy(self, address: str) -> bool:
        """What was read in another language comes when nothing better is left: "/us/about" and "/uk/about" may be two pages, and "/en/impressum" may say "Please see the German version"."""
        return self._sparing and _plainly(address) in self._read

    def _weigh(self, links: dict[str, list[str]]) -> None:
        for address, labels in links.items():
            path = urlsplit(address).path
            if not address.startswith("http") or len(path) < 2 and "?" not in address or path.count("/") > 6 or len(address) > 220 or _A_FILE.search(path) or registrable(address) != self._home:
                continue
            if self._sparing and (_A_HANDBOOK.search(address) and not _A_HANDBOOK.search(self.front) or _OF_A_DEALER.search(path) or path.endswith("/overview") and not re.search("compan|about|corporate", path)):
                continue
            labels = [label for label in labels if _bare(label) != "overview"] if self._sparing else labels         # of the product, mostly
            kind, worth = _kind(path, labels, slug(self._home.partition(".")[0]))
            if self._sparing and kind == "team" and _A_TARIFF.search(path):
                worth -= 45                         # "Acme for Teams" is a tariff; a club has teams as well, so it is read when nothing better is there
            if kind and worth > self._known.get(address, ("", 0))[1]:
                self._known[address] = kind, worth


def _kind(path: str, labels: list[str], house: str = "") -> tuple[str, int]:
    """What kind of page this is by its address and by the words of its links, and how well it sounds."""
    parts = [_bare(part) for part in path.strip("/").split("/")]
    last, said = parts[-1], {_bare(label) for label in labels if len(label) <= 45}
    deep = 4 * (len(parts) - 1)
    if _NOT_THERE.search(path):
        return "", 0
    news = [part in listed("page news") or set(part.split()) <= listed("page news") for part in parts if part]
    if any(news):
        if {"tag", "category", "author", "page"} & set(parts):
            return "", 0
        text = " ".join([*parts, *map(_bare, labels)])
        hits = {text[hit.start:hit.end] for hit in find(text, "sounds like the boss")}
        if hits or news[-1]:
            return "news", _SOUNDS["news"] + min(24, 6 * len(hits))
        return ("article", _SOUNDS["article"]) if len(last.split()) >= 5 else ("", 0)
    branch = 40 if _OF_A_PLACE.search(path) else 0
    for kind in ("team", "law", "order", "about", "contact", "signed"):
        words = listed(f"page {kind}")
        if last in words or not said.isdisjoint(words):
            return kind, _SOUNDS[kind] - deep - branch - (0 if last in words else 2)
    for kind, inside in _INSIDE.items():
        if len(last) <= 45 and inside.search(last):
            return kind, _SOUNDS[kind] - 14 - deep - branch
    if len(parts) > 1 and parts[-2] in listed("page team"):
        return "person", _SOUNDS["person"] - deep               # /team/ann
    about = re.match(r"(?:about|om|over|ueber|uber|sobre|despre|somos|we are|wir sind|chi e|o) ", last)
    if about and house and slug(last[about.end():])[:5] == house[:5]:
        return "about", _SOUNDS["about"] - 6 - deep             # /about-acme
    alone = _A_PERSON.fullmatch(last)
    if alone and listed_first(alone[1]):
        return "person", _SOUNDS["person"] - deep
    text = " ".join([last, *said])
    hits = {text[hit.start:hit.end] for hit in find(text, "sounds like the boss")} if len(last) > 12 else set()
    return ("news", _SOUNDS["news"] - 8 + min(24, 6 * len(hits))) if hits else ("", 0)


def asks_for_a_human(text: str) -> bool:
    """A page that wants to know whether we are a machine. We are, so there is nothing to read here."""
    return len(text) < 60_000 and re.search(r"making sure you.re not a bot|checking (?:if the site connection is secure|your browser)|just a moment\.\.\.|"
                                            r"attention required! \| cloudflare|verify you are human", text[:20_000], re.I) is not None


def join(address: str, link: str = "") -> str:
    """The address that a link on a page means, or "" when it is none: strangers write "http://[your-website]"."""
    try:
        whole = urljoin(address, link)
        urlsplit(whole)
    except ValueError:
        return ""
    return whole


def _plainly(address: str) -> str:
    """The address without the language in it."""
    return _A_LANGUAGE.sub(r"\1", _same(address))


def _same(address: str) -> str:
    return address.split("//", 1)[-1].removeprefix("www.").rstrip("/").lower()


def _bare(text: str) -> str:
    """`Über-uns.html` -> `uber uns`"""
    return " ".join(WORD.findall(fold(_ENDING.sub("", unquote(text)))))
