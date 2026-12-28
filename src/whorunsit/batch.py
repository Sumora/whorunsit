"""Many companies: a table goes in, and a table with as many rows comes out. It can be stopped and started again: what is answered stays answered. Websites
that did not answer, and rows for which the model did not, are then asked for once more."""
from __future__ import annotations

import csv
import errno
import io
import os
import queue
import re
import shutil
import sys
import threading
import time
from collections import Counter, deque
from collections.abc import Iterable, Sequence
from contextlib import suppress
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, TextIO

from . import registers
from .find import Answer, NotAWebsite, _start, whorunsit
from .post import Purse
from .web import REASONS

COLUMNS = ("website", "company", "name", "job", "level", "but", "sentence", "page", "others", "why", "cents", "seconds")
_REASON = "the website could not be read: {}"
_NO_ANSWER = "the model gave no answer"             # such a row is asked for again at the next start
_WEBSITE = ("website", "domain", "url", "site", "homepage")
_COMPANY = ("company", "company name", "company_name", "name", "organisation", "organization")
_COUNTRY = ("country", "country code", "country_code", "land")

PAUSE = 60.0                # seconds in which nobody asks a model that takes no more questions for now and does not say for how long
LONGEST_PAUSE = 3600.0      # whoever wants a longer one is asked another day
PAUSES = 3                  # so many in a row, and together as long as so many of ours, and the table ends
IN_A_QUEUE = 2              # threads that wait for a register which lets a question through only now and then

_Row = tuple[str, str, str]         # website, company, country


class Wrong(ValueError):
    """The table cannot be used. The text says why."""


class _Over(Exception):
    """The model takes no more questions, or somebody has stopped the table: this row has no answer."""


def run(source: str, target: str | None, at_once: int, options: dict[str, Any]) -> int:
    """Answer for every row of `source`. Gives the exit code of the command."""
    if target and os.path.islink(target) and (os.path.isfile(target) or not os.path.exists(target)):
        target = os.path.realpath(target)           # a link stays one. Not that of a pipe, /dev/stdout: it leads to no path
    rows, there = _rows(source), _there(target)
    questions, old = [_question(row) for row in rows], {}
    if target and there is not None:
        stays = [cells for cells in there if not _is_asked_again(cells)]
        stays = _clear(rows, stays)
        if len(stays) < len(there):
            _write(target, stays)
        old = _answered(rows, stays)
        _say(f"{len(old)} of {len(rows)} are answered already")
    known = {questions[at]: cells for at, cells in old.items()}
    tasks: dict[str, _Task] = {}
    copies = []                                     # the same company as another row that is answered, typed in another way
    for at, question in enumerate(questions):
        if at not in old and question in known:
            copies.append([_tame(rows[at][0]), *known[question][1:-2], "0.0000", "0.0"])
        elif at not in old:
            tasks.setdefault(question[0], _Task()).questions.setdefault(question, []).append(at)
    if options.get("register", True):
        _mark_queues(tasks)
    todo = sum(len(places) for task in tasks.values() for places in task.questions.values())
    desk, ready = _Desk(options.get("model")), queue.SimpleQueue[tuple[list[int], Answer]]()
    out: TextIO = open(target, "a", encoding="utf-8", newline="") if target else _stdout()  # noqa: SIM115
    done, sure, named, cents = 0, 0, 0, 0.0
    try:
        table = csv.writer(out, lineterminator="\n")
        if there is None:
            table.writerow(COLUMNS)
        table.writerows(copies)
        out.flush()
        work = _Work(tasks.values(), min(IN_A_QUEUE, max(1, at_once - 1)))
        crew = [threading.Thread(target=_ask_all, args=(work, rows, options, desk, ready), daemon=True) for _ in range(min(at_once, len(tasks)))]
        for one in crew:
            one.start()
        while done < todo:
            try:
                places, answer = ready.get(timeout=0.5)         # never without an end: on Windows nobody would hear Ctrl-C
            except queue.Empty:
                if desk.over or not any(one.is_alive() for one in crew):
                    break
                continue
            for again, at in enumerate(places):
                table.writerow(_row(rows[at][0], replace(answer, cents=0.0, seconds=0.0) if again else answer))
                done, named, sure = done + 1, named + bool(answer), sure + (answer.level == "sure")
                if done % 25 == 0 or done == todo:
                    _say(f"{done} of {todo}: {sure} sure, {named - sure} likely, {done - named} nobody, {cents + answer.cents:.3g} cents")
            cents += answer.cents
            out.flush()
    except KeyboardInterrupt:
        desk.over = "stopped"                       # from now on nobody pays for anything
        while not ready.empty():
            places, answer = ready.get()
            table.writerows(_row(rows[at][0], replace(answer, cents=0.0, seconds=0.0) if again else answer) for again, at in enumerate(places))
            done += len(places)
        _say(f"Stopped: {_so_far(len(rows) - todo + done, len(rows), target)}")
        raise
    except OSError as no:
        desk.over = "stopped"
        if not target and no.errno in (errno.EPIPE, errno.EINVAL):
            raise BrokenPipeError from None         # nobody reads any more: `| head`. Windows has another word for it
        _say(f"{target or 'The answers'} cannot be written: {no.strerror}. {_so_far(len(rows) - todo + done, len(rows), target)}")
        return 3
    finally:
        if target:
            with suppress(OSError):                 # a full disk has been spoken of
                out.close()
    if done < todo:
        _say(f"{desk.over or 'this program has failed'}. {_so_far(len(rows) - todo + done, len(rows), target)}")
        return 3
    if target:
        _in_order(target, rows)
    return 0


def _say(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def _so_far(done: int, rows: int, target: str | None) -> str:
    return f"{done} of {rows} rows are done" + ("; start it again to go on" if target else "")


def _stdout() -> TextIO:
    """In a file or a pipe the table is UTF-8, whatever the terminal speaks: on Windows `> answers.csv` would lose the letters that a terminal there does not have."""
    if hasattr(sys.stdout, "reconfigure") and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    return sys.stdout


# Who asks what, and when.

@dataclass
class _Task:
    """What is to be asked about one website. One thread asks it all, one question after the other: so a website is read by one of us at a time, and rows that
    only their country tells apart are written in the order of the table."""
    questions: dict[_Row, list[int]] = field(default_factory=dict)          # each with the rows that have it
    is_slow: bool = False                   # may have to stand in the queue of a register


class _Work:
    """The tasks that are left. No more than `most` threads take one for a slow register at the same time, and the others go on with the rest."""

    def __init__(self, tasks: Iterable[_Task], most: int) -> None:
        self._slow: deque[_Task] = deque()
        self._rest: deque[_Task] = deque()
        for task in tasks:
            (self._slow if task.is_slow else self._rest).append(task)
        self._free, self._lock = most, threading.Lock()

    def take(self) -> _Task | None:
        with self._lock:
            if self._slow and self._free:
                self._free -= 1
                return self._slow.popleft()
            return self._rest.popleft() if self._rest else None

    def give_back(self, task: _Task) -> None:
        with self._lock:
            self._free += task.is_slow


def _mark_queues(tasks: dict[str, _Task]) -> None:
    """Which tasks may have to stand in the queue of a register, and a word about how long that takes, before anybody wonders why nothing happens."""
    waiting: dict[str, int] = {}
    for website, task in tasks.items():
        for _, _, country in task.questions:
            whose = registers.slow(website, country)
            task.is_slow = task.is_slow or bool(whose)
            waiting[whose] = waiting.get(whose, 0) + bool(whose)
    for whose, count in waiting.items():
        seconds = 2 * registers.SLOW_PAUSE * count          # two questions for a company, mostly
        if seconds > 30:
            _say(f"{whose} register wants {registers.SLOW_PAUSE:g} seconds between two questions: {count} of these rows can take up to {max(1, round(seconds / 60))} minutes. "
                 f"The others go on meanwhile, and --no-register leaves it out")


def _ask_all(work: _Work, rows: Sequence[_Row], options: dict[str, Any], desk: _Desk, ready: queue.SimpleQueue[tuple[list[int], Answer]]) -> None:
    """What each thread does."""
    while not desk.over and (task := work.take()):
        for places in task.questions.values():
            try:
                ready.put((places, _one(*rows[places[0]], options, desk)))
            except _Over:
                return
        work.give_back(task)


def _one(website: str, company: str, country: str, options: dict[str, Any], desk: _Desk) -> Answer:
    mine = _Asked(desk) if desk.model else None
    try:
        answer = whorunsit(website, company, country=country, **{**options, "model": mine})
    except _Over:
        raise
    except NotAWebsite as no:
        return Answer(website, company, why=str(no))
    except Exception as trouble:  # noqa: BLE001  # a mistake of ours with one website must not cost the other thousand
        return Answer(website, company, why=f"this program failed on it: {type(trouble).__name__}")
    if not mine or not mine.missing or answer.level == "sure":
        return answer
    return replace(answer, but=f"{answer.but}; {mine.missing}") if answer else replace(answer, why=f"{answer.why}; {mine.missing}")


# The model.

class _Desk:
    """Where all rows of a table ask their model. When it wants a pause all of them wait. When it takes no more questions at all the table ends there: else the rules
    alone would answer for the rest, and nobody would ask the model about these rows again."""

    def __init__(self, model: Any) -> None:
        self.model = model
        self.over = ""                      # why nobody is asked any more
        self._opens, self._pauses, self._closed = 0.0, 0, 0         # when; how many in a row; how often in all
        self._waited = 0.0                  # seconds in a row
        self._told: set[str] = set()
        self._lock = threading.Lock()

    def wait(self) -> int:
        """Until questions are taken again. Gives how often it has been closed so far."""
        while not self.over and time.monotonic() < self._opens:
            time.sleep(min(0.2, max(0.0, self._opens - time.monotonic())))
        if self.over:
            raise _Over
        return self._closed

    def answered(self) -> None:
        self._pauses, self._waited = 0, 0.0

    def close(self, why: str) -> None:
        self.over = self.over or why
        raise _Over

    def pause(self, closed: int, wanted: str, why: str) -> None:
        """Nobody asks for a while. Of eight rows that hear it at the same time the first one counts."""
        with self._lock:
            if closed != self._closed or self.over:
                return
            seconds = float(wanted) if re.fullmatch(r"\d{1,9}", wanted) else PAUSE
            if self._pauses >= PAUSES and self._waited >= PAUSES * PAUSE or seconds > LONGEST_PAUSE:
                self.close(why)
            self._pauses, self._closed, self._opens, self._waited = self._pauses + 1, self._closed + 1, time.monotonic() + seconds, self._waited + max(seconds, 1.0)
        _say(f"{why}. All rows wait for {seconds:g} seconds")

    def tell(self, why: str, behind: str) -> None:
        """Say it, the first time."""
        with self._lock:
            new = why not in self._told
            self._told.add(why)
        if new:
            _say(why + behind)


class _Asked:
    """The model, as one row asks it."""

    def __init__(self, desk: _Desk) -> None:
        self._desk, self._model = desk, desk.model
        self.troubles: list[str] = []       # stays empty: the row says it, see `missing`
        self.missing = ""                   # why the model gave no answer

    def paying_from(self, purse: Purse) -> _Asked:
        self._model = self._model.paying_from(purse)
        return self

    def ask(self, system: str, user: str) -> str | None:
        while True:
            closed = self._desk.wait()
            said: str | None = self._model.ask(system, user)
            if said is not None:
                self._desk.answered()
                return said
            why, status = (self._model.troubles or [_NO_ANSWER])[-1], getattr(self._model, "status", 0)
            if status in (401, 402, 403, 404):
                self._desk.close(why)
            if status is None:              # it was not even asked: that would have gone over the limit of cents, and will tomorrow
                self.missing = why
                self._desk.tell(why, "")
                return None
            if status != 429:
                self.missing = f"{_NO_ANSWER}: {why}"
                self._desk.tell(why, ". Rows without its answer say so, and are asked again at the next start")
                return None
            self._desk.pause(closed, self._model.wait, why)
            self._model = self._model.paying_from(self._model.purse)        # without the trouble, and asks again


# The tables.

def _row(typed: str, answer: Answer) -> list[str]:
    proof = answer.pages[0] if answer.pages else None
    return [_tame(cell) for cell in (
        typed, answer.company, answer.name, answer.job, answer.level, answer.but, proof.words if proof else "", proof.url if proof else "",
        "; ".join(f"{one.name}, {one.job}".strip(", ") for one in answer.others), answer.why, f"{answer.cents:.4f}", f"{answer.seconds:.1f}")]


def _tame(cell: str) -> str:
    """Strangers wrote much of this, and a spreadsheet runs what begins with = as a formula."""
    cell = " ".join("".join(sign if sign.isprintable() else " " for sign in cell).split())
    return f"'{cell}" if cell[:1] in ("=", "+", "-", "@") else cell


def _rows(source: str) -> list[_Row]:
    """Website, company, country, as they are typed."""
    try:
        text = _letters(source)
        first = next((line for line in text.splitlines() if line.strip()), "")
        # Where a comma stands in numbers, Excel parts the cells of a CSV with semicolons; its "Unicode text" does so with tabs.
        sign = max(",;\t", key=lambda sign: len(next(csv.reader([first], delimiter=sign), [])))
        table = [row for row in csv.reader(io.StringIO(text, newline=""), delimiter=sign) if any(cell.strip() for cell in row)]
    except (OSError, csv.Error) as trouble:
        raise Wrong(f"{source} cannot be read as a table: {getattr(trouble, 'strerror', None) or trouble}") from None
    if not table:
        raise Wrong(f"{source} is empty")
    head = [cell.strip().lower() for cell in table[0]]
    at = [next((head.index(name) for name in names if name in head), -1) for names in (_WEBSITE, _COMPANY, _COUNTRY)]
    if at[0] < 0:
        if len(head) > 1 or "." not in head[0]:
            raise Wrong(f"{source} has no column with the name website")
        table, at = [[], *table], [0, -1, -1]           # a plain list of websites, without a heading
    rows = []
    for row in table[1:]:
        website, company, country = (row[place].strip() if 0 <= place < len(row) else "" for place in at)
        rows.append((website, " ".join(company.split())[:120], country))
    return rows


def _letters(source: str) -> str:
    """The text of a table: UTF-8, or what Excel saves instead of it."""
    raw = Path(source).read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", "replace")
    for alphabet in ("utf-8-sig", "mbcs", "cp1252"):            # mbcs is what a Windows computer writes in its own country; no other system knows the word
        with suppress(UnicodeDecodeError, LookupError):
            text = raw.decode(alphabet)
            if alphabet != "utf-8-sig":
                _say(f"{source} is not saved as UTF-8. If letters come out wrong, save it as \"CSV UTF-8\"")
            return text
    raise Wrong(f"{source} is in letters that this program does not know. Save it as \"CSV UTF-8\"")


def _question(row: _Row) -> _Row:
    """What is asked for a row: `acme.com`, `WWW.ACME.COM` and `https://acme.com/` are one website."""
    website, company, country = row
    with suppress(NotAWebsite):
        start = _start(website)
        website = start._replace(host=start.host.removeprefix("www.")).url
    return website, company, country


def _there(target: str | None) -> list[list[str]] | None:
    """The rows of the answer table; None when there is none yet. A last line without its end was being written when the power went or the disk was full: it leaves the table."""
    if not target or not Path(target).is_file() or not Path(target).stat().st_size:
        return None
    raw = Path(target).read_text(encoding="utf-8-sig", errors="replace")
    text = raw.rstrip("\0")
    whole, _, last = text.rpartition("\n")
    try:
        cells = next(csv.reader([last]), [])
        if last and not (len(cells) == len(COLUMNS) and re.fullmatch(r"\d+\.\d", cells[-1])):
            text = whole if whole else ",".join(COLUMNS) if ",".join(COLUMNS).startswith(last) else last
        table = [row for row in csv.reader(io.StringIO(text, newline="")) if row]
    except csv.Error:
        table = []
    if not table or tuple(table[0]) != COLUMNS:
        raise Wrong(f"{target} is there already and is no table of ours. Choose another name")
    if last or text != raw:
        _write(target, table[1:])                   # or the next answer would be written onto half a line
    return table[1:]


def _is_asked_again(row: Sequence[str]) -> bool:
    if len(row) != len(COLUMNS):
        return False
    but, why = row[COLUMNS.index("but")], row[COLUMNS.index("why")]
    return _NO_ANSWER in f"{but} {why}" or not row[2] and any(_REASON.format(REASONS[one]) in why for one in ("cannot connect", "too slow"))       # our own line may have been down


def _write(target: str, rows: Iterable[Sequence[str]]) -> None:
    """The whole answer table anew: at every moment either the old file is there or the new one."""
    half = Path(f"{target}.half")
    with open(half, "w", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows([COLUMNS, *rows])
    shutil.copymode(target, half)
    half.replace(target)


def _answered(rows: Sequence[_Row], there: Iterable[Sequence[str]]) -> dict[int, Sequence[str]]:
    """Which row has which of the answers. They do not say the country, and where nobody typed a company they have what the website calls itself: so the rows with a
    company choose first, and the others get what is left for their website."""
    left: dict[str, list[Sequence[str]]] = {}
    for cells in there:
        if len(cells) == len(COLUMNS):
            left.setdefault(cells[0], []).append(cells)
    found: dict[int, Sequence[str]] = {}
    for with_company in (True, False):
        for at, (website, company, _) in enumerate(rows):
            some = left.get(_tame(website), [])
            fits = next((n for n, cells in enumerate(some) if not company or cells[1] == _tame(company)), -1) if bool(company) is with_company else -1
            if fits >= 0:
                found[at] = some.pop(fits)
    return found


def _clear(rows: Sequence[_Row], there: Sequence[list[str]]) -> list[list[str]]:
    """The answers without those of which nobody can say whose they are: two rows that only their country tells apart, and one answer. Both are asked for again."""
    asked: dict[str, list[tuple[str, str]]] = {}
    for website, company, country in rows:
        asked.setdefault(_tame(website), []).append((_tame(company), country))
    answers = Counter(cells[0] for cells in there if len(cells) == len(COLUMNS))
    unclear = {website for website, some in asked.items() if 0 < answers[website] < len(some) and _only_a_land_apart(some)}
    return [cells for cells in there if len(cells) != len(COLUMNS) or cells[0] not in unclear]


def _only_a_land_apart(some: Sequence[tuple[str, str]]) -> bool:
    """Whether two rows of one website differ in their country and not in their company. A row without a company may have the answer of any other: there stands what the website calls itself."""
    lands: dict[str, set[str]] = {}
    for company, country in some:
        lands.setdefault(company, set()).add(country)
    return any(len(one) > 1 for one in lands.values()) or "" in lands and len(set().union(*lands.values())) > 1


def _in_order(target: str, rows: Sequence[_Row]) -> None:
    """The answers stand in the order in which they were ready. Now that all are there, put them into that of the table; what else is in the file comes behind them."""
    with suppress(OSError, Wrong):                  # somebody has the file open: then it stays as it is, and nothing is missing
        there = _there(target) or []
        found = _answered(rows, there)
        mine = {id(cells) for cells in found.values()}
        ordered = [*(found[at] for at in sorted(found)), *(cells for cells in there if id(cells) not in mine)]
        if ordered != there:
            _write(target, ordered)
