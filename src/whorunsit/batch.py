"""Many companies: a table goes in, a table comes out. It can be stopped and started again. Websites that did not answer are then asked once more."""
from __future__ import annotations

import csv
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, TextIO

from .find import Answer, NotAWebsite, whorunsit
from .web import REASONS

COLUMNS = ("website", "company", "name", "job", "level", "but", "sentence", "page", "others", "why", "cents", "seconds")
_REASON = "the website could not be read: {}"
_WEBSITE = ("website", "domain", "url", "site", "homepage")
_COMPANY = ("company", "company name", "company_name", "name", "organisation", "organization")
_COUNTRY = ("country", "country code", "country_code", "land")


class Wrong(ValueError):
    """The table cannot be used. The text says why."""


def run(source: str, target: str | None, at_once: int, options: dict[str, Any]) -> int:
    """Answer for every row of `source`. Gives the exit code of the command."""
    rows = list(_rows(source))
    there = _done(target)
    todo = [row for row in rows if row[0] not in there]
    if there:
        print(f"{len(rows) - len(todo)} of {len(rows)} are answered already", file=sys.stderr)
    out: TextIO = open(target, "a", encoding="utf-8", newline="") if target else sys.stdout  # noqa: SIM115
    named = sure = 0
    cents = 0.0
    try:
        table = csv.writer(out, lineterminator="\n")
        if not there:
            table.writerow(COLUMNS)
        with ThreadPoolExecutor(at_once) as pool:
            waiting = {pool.submit(_one, website, company, country, options): website for website, company, country in todo}
            try:
                for number, ready in enumerate(as_completed(waiting), 1):
                    answer = ready.result()
                    table.writerow(_row(waiting[ready], answer))
                    out.flush()
                    named, sure, cents = named + bool(answer), sure + (answer.level == "sure"), cents + answer.cents
                    if number % 25 == 0 or number == len(todo):
                        print(f"{number} of {len(todo)}: {sure} sure, {named - sure} likely, {number - named} nobody, {cents:.3g} cents", file=sys.stderr)
            except BaseException:
                pool.shutdown(wait=False, cancel_futures=True)
                raise
    finally:
        if target:
            out.close()
    return 0


def _one(website: str, company: str, country: str, options: dict[str, Any]) -> Answer:
    try:
        return whorunsit(website, company, country=country, **options)
    except NotAWebsite as no:
        return Answer(website, company, why=str(no))
    except Exception as trouble:  # noqa: BLE001  # a mistake of ours with one website must not cost the other thousand
        return Answer(website, company, why=f"this program failed on it: {type(trouble).__name__}")


def _row(typed: str, answer: Answer) -> list[str]:
    proof = answer.pages[0] if answer.pages else None
    return [_tame(cell) for cell in (
        typed, answer.company, answer.name, answer.job, answer.level, answer.but, proof.words if proof else "", proof.url if proof else "",
        "; ".join(f"{one.name}, {one.job}".strip(", ") for one in answer.others), answer.why, f"{answer.cents:.4f}", f"{answer.seconds:.1f}")]


def _tame(cell: str) -> str:
    """Strangers wrote much of this, and a spreadsheet runs what begins with = as a formula."""
    cell = " ".join("".join(sign if sign.isprintable() else " " for sign in cell).split())
    return f"'{cell}" if cell[:1] in ("=", "+", "-", "@") else cell


def _rows(source: str) -> Iterator[tuple[str, str, str]]:
    """Website, company, country; each website once."""
    try:
        with open(source, encoding="utf-8-sig", newline="") as file:
            table = [row for row in csv.reader(file) if any(cell.strip() for cell in row)]
    except (OSError, UnicodeDecodeError, csv.Error) as trouble:
        raise Wrong(f"{source} cannot be read as a table: {getattr(trouble, 'strerror', None) or type(trouble).__name__}") from None
    if not table:
        raise Wrong(f"{source} is empty")
    head = [cell.strip().lower() for cell in table[0]]
    at = [next((head.index(name) for name in names if name in head), -1) for names in (_WEBSITE, _COMPANY, _COUNTRY)]
    if at[0] < 0:
        if len(head) > 1 or "." not in head[0]:
            raise Wrong(f"{source} has no column with the name website")
        table, at = [[], *table], [0, -1, -1]           # a plain list of websites, without a heading
    seen: set[str] = set()
    for row in table[1:]:
        website, company, country = (row[place].strip() if 0 <= place < len(row) else "" for place in at)
        if website and website not in seen:
            seen.add(website)
            yield website, company, country


def _done(target: str | None) -> set[str]:
    """The websites that stand in the answers already."""
    if not target or not Path(target).exists() or not Path(target).stat().st_size:
        return set()
    with open(target, encoding="utf-8", newline="") as file:
        table = list(csv.reader(file))
    if not table or tuple(table[0]) != COLUMNS:
        raise Wrong(f"{target} is there already and is no table of ours. Choose another name")
    again = [row for row in table[1:] if len(row) == len(COLUMNS) and not row[2] and any(_REASON.format(REASONS[one]) in row[9] for one in ("cannot connect", "too slow"))]
    if again:                                   # our own line may have been down: these rows leave the table and are asked for again
        table = [row for row in table if row not in again]
        half = Path(f"{target}.half")
        with open(half, "w", encoding="utf-8", newline="") as file:
            csv.writer(file, lineterminator="\n").writerows(table)
        half.replace(target)
    return {row[0].removeprefix("'") for row in table[1:] if len(row) == len(COLUMNS)} or {""}
