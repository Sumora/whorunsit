"""The three questions to a small language model, and how its answers are read.

The first question picks everybody out of the excerpts who may run the company. The second one goes to a sceptic, about the one at the head of that list
only: a person at all, of this very company, in charge of all of it, today, and nobody above? Whoever would then be "sure" is asked about a last time: do
the pages show one of the usual mistakes? Each answer is a line of words with semicolons, not JSON: any
model can write that, also a small one at home, and it costs a third of the letters."""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from .evidence import Excerpt
from .words import fold

WHO = """You read excerpts from one company's own website and list the people who may be the ones running THIS company today.
Each excerpt has a number, the kind of page, the heading it stands under, then its lines divided by |.
Write one line for each such person, the one who decides first at the top, at most 4 lines:
number of excerpt;full name exactly as written;job exactly as written there;class
Classes:
TOP = holds the top job of the whole company: CEO, managing director, general manager, president, Geschäftsführer, gérant, daglig leder, jednatel, amministratore, direktor, owner or proprietor and the like, in any language
FOUNDER = founder, co-founder, partner or principal, and no top job is written
LAW = only named as legal representative, publisher or as responsible for the content
CHAIR = only chair or president of a board
ALONE = no job written, but the pages show that this person works alone and is the business
Leave out: customers and their quotes, people of other companies, agencies that made the website, authors, former or late people, deputies, heads of a department, a branch, a region or a product, words that are no person's name.
A name and its job must stand next to each other and belong together. Never guess and never add what is not written.
If nobody fits, write only: NONE"""

DOUBT = """You check one claim about who runs a company. Be sceptical: a wrong yes is much worse than a wrong no.
You get the company's website, what the website calls the company, a claim (a name and a job) and excerpts from the website.
Answer with one line of six words, divided by semicolons:
person;house;role;now;above;sure
person: YES if the name is the name of a human being, else NO
house: which company does this person lead? THIS = the very one named under COMPANY (if none is named there, the one whose website this is); GROUP = its parent, its whole group, an association or an international business, while COMPANY is only one member or one country of it; MEMBER = a member, branch, shop, subsidiary or partner of it; OTHER = a customer, supplier, web agency or any other company, or the website does not belong to COMPANY at all; UNCLEAR
role: TOP if the written job means being in charge of the whole company (owner-manager included); JOINT if several share that; FOUNDER if only founder or partner is written; CHAIR if only chair of a board; LAW if only named as legal representative or as responsible for the content; PART if in charge of only a part, or a deputy; NONE if no job is written
now: YES if the pages show them in this job today; PAST if they have left, died, retired or were replaced, or the text only tells history; UNCLEAR
above: NO if nobody in the excerpts stands above them at this company, else the name of who does
sure: 0 to 100, how sure you are that this person runs this very company today"""

LAST = """Somebody claims to know who runs a company today and wants to write to that person. Before the letter goes out you look for a reason why the claim is a mistake.
You get the company, its website, the first lines of the website, the claim, and excerpts of its pages, each with the address of the page.
The usual mistakes:
TEMPLATE = the page is left over from a website template: the same person or the same text again and again, Latin filler text, a made-up team that does not fit the company
TAKEN = the website now belongs to something else (gambling, a domain for sale, another firm), or it leads to the website of another company
GROUP = COMPANY is the branch, country or subsidiary of a larger group and the person heads the group; or the person heads a sister company, a member firm or a customer
PART = by the heading or the job the person leads only one place, country, shop, department or product
PAST = the text tells history, or another line names somebody else for the same job now, or says that the person has left, retired or died
OTHER = other people are named as the ones who lead, own or manage this company, and this person is not among them
Answer with one line: one of the words TEMPLATE, TAKEN, GROUP, PART, PAST, OTHER or NOTHING; then a semicolon; then the few words of the excerpts that show it.
NOTHING = the pages plainly support the claim. Several people who lead together are no mistake. Do not invent a reason: it has to stand in the lines you got."""

MISTAKES = {"TEMPLATE": "the page looks like the leftover of a template", "TAKEN": "the website seems to belong to somebody else now", "GROUP": "may head the group, not this company",
            "PART": "may head only a part of the company", "PAST": "may have been so in the past", "OTHER": "the pages name others who lead the company"}
NONE, CLASSES = "NONE", ("TOP", "FOUNDER", "LAW", "CHAIR", "ALONE")


@dataclass(frozen=True)
class Claim:
    """Somebody the model has picked."""
    number: int
    name: str
    job: str
    kind: str


@dataclass(frozen=True)
class Doubt:
    """What the sceptic says."""
    person: bool
    house: str
    role: str
    now: str
    above: str
    sure: int


def who(website: str, company: str, called: Sequence[str], some: Sequence[Excerpt]) -> tuple[str, str]:
    """The first question: what the model is told, and what it is to read."""
    return WHO, f"{_head(website, company, called)}\n\n{_listed(some)}"


def doubt(website: str, company: str, called: Sequence[str], claim: Claim, some: Sequence[Excerpt]) -> tuple[str, str]:
    """The second question."""
    return DOUBT, f"{_head(website, company, called)}\nCLAIM: {claim.name} | {claim.job or 'no job written'} | from excerpt {claim.number}\n\n{_listed(some)}"


def last(website: str, company: str, front: Sequence[str], claim: Claim, some: Sequence[Excerpt]) -> tuple[str, str]:
    """The third question, only about somebody who would be a sure one: every excerpt, with the addresses."""
    lines = [f"TODAY: {date.today().isoformat()}", f"WEBSITE: {website}", f"COMPANY: {company or website}", "THE FIRST LINES OF THE WEBSITE: " + " / ".join(line[:80] for line in front[:14])[:600],
             f"CLAIM: {claim.name} | {claim.job} | from excerpt {claim.number}", ""]
    lines += [f"{at} ({one.url.partition('://')[2]}{f', {one.day}' if one.day else ''}{f', under: {one.head}' if one.head and one.head not in one.lines else ''}) {one.text}"
              for at, one in enumerate(some, 1)]
    return LAST, "\n".join(lines)


def mistake(text: str) -> str | None:
    """What speaks against the claim, "" for nothing; None when it is no answer. The word stands at the head of a line: "It is no TEMPLATE" is not one of them."""
    for line in text.splitlines():
        word = re.match(r"[\W\d_]*(?:(?:the )?answer(?: is|:)\W*)?([a-z]+)", line, re.I)
        if word and word[1].upper() in MISTAKES:
            return MISTAKES[word[1].upper()]
        if word and word[1].upper() == "NOTHING":
            return ""
    return None


def _head(website: str, company: str, called: Sequence[str]) -> str:
    lines = [f"TODAY: {date.today().isoformat()}", f"WEBSITE: {website}"] + ([f"COMPANY: {company}"] if company else [])
    return "\n".join(lines + ["THE WEBSITE CALLS ITSELF: " + " / ".join(one[:110] for one in called[:6])])


def _listed(some: Sequence[Excerpt]) -> str:
    return "\n".join(f"{at} ({one.kind} page{f', {one.day}' if one.day else ''}{f', under: {one.head}' if one.head and one.head not in one.lines else ''}) {one.text}"
                     for at, one in enumerate(some, 1))


def picked(text: str, most: int) -> list[Claim] | None:
    """The people of the first answer; None when it is no answer at all."""
    found, whole = [], False
    for line in text.replace("```", "").splitlines():
        parts = [part.strip(" *`\"") for part in line.split(";")]
        if line.strip(" .*`").upper() == NONE:
            whole = True
        elif len(parts) >= 4 and (number := re.search(r"\d+", parts[0])) and parts[-1].upper().strip(".") in CLASSES:
            whole = True
            if 1 <= int(number[0]) <= most and parts[1]:
                found.append(Claim(int(number[0]), parts[1], "; ".join(parts[2:-1]), parts[-1].upper().strip(".")))
    return found if whole else None


def doubted(text: str, name: str = "") -> Doubt | None:
    """The sceptic's line; None when there is none. Is it a person? One answer in a hundred gives the name itself in the place of the yes; anything else, such as NEIN, is none."""
    for line in reversed(text.replace("```", "").splitlines()):
        parts = [part.strip(" *`\".") for part in re.sub(r"^\W*(?:\d+[.)]\s*)?(?:(?:answer|person)\s*:)?\W*", "", line, flags=re.I).split(";")]
        if len(parts) == 6 and parts[0].rstrip("]").upper() not in ("YES", "NO") and fold(parts[0]) != fold(name):
            continue                    # "JA", "TRUE": no answer that we can read, and that is said
        parts[0] = parts[0].rstrip("]")
        if len(parts) == 6 and (sure := re.fullmatch(r"(\d{1,3})\s?%?", parts[5])):
            above = "" if parts[4].upper() in ("NO", "NONE", "NOBODY", "") else parts[4]
            now = "YES" if parts[3].upper() == "NOW" else parts[3].upper()          # small models take the heading for the answer
            return Doubt(parts[0].upper() == "YES" or bool(name) and fold(parts[0]) == fold(name), parts[1].upper(), parts[2].upper(), now, above, min(100, int(sure[1])))
    return None
