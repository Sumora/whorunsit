"""The command.

    whorunsit acme.com
    whorunsit --csv companies.csv --out answers.csv
    whorunsit --mcp
"""
from __future__ import annotations

import argparse
import errno
import json
import math
import os
import sys
import traceback
from collections.abc import Sequence
from contextlib import suppress
from typing import TextIO

from . import __version__, batch, mcp, titles
from .cache import Kept
from .core import Person
from .find import Answer, NotAWebsite, Reads, whorunsit
from .model import Model
from .post import MAX_CENTS
from .web import REASONS, Page, Reader

SOMEBODY, NOBODY, WRONG_INPUT, COULD_NOT_LOOK = range(4)            # the exit codes
STOPPED, NOBODY_READS = 130, 141                                    # and two that a shell expects: after Ctrl-C, and when `| head` has had enough

_USAGE = """whorunsit WEBSITE [--company NAME] [--country LAND] [--json] [-v] [options]
       whorunsit --csv FILE [--out FILE] [--at-once N] [options]
       whorunsit --mcp [options]"""
_MORE = """\
A small language model reads the lines that matter. Bring a key for one, in the
environment:
  GEMINI_API_KEY (or GOOGLE_API_KEY), OPENAI_API_KEY, ANTHROPIC_API_KEY
                     the first key that is set is used
  WHORUNSIT_MODEL    another model, such as openai/gpt-6-luna
  WHORUNSIT_URL      any service that speaks OpenAI's chat completions, also one
                     on this computer: http://localhost:11434/v1 . Needs
                     WHORUNSIT_MODEL; WHORUNSIT_KEY and WHORUNSIT_PRICE
                     (dollars per million tokens, 0.30/2.50) if it has them
  WHORUNSIT_SECONDS  how long one answer of the model may take: 60, and 300 for a
                     model on this computer, when you do not say otherwise
Without a model fixed rules read the pages. They find about 70 people where a model
finds 100, and call nobody more than "likely" unless an official register names them.

Exit code: 0 somebody, 1 nobody, 2 wrong input, 3 could not look. With --csv: 0 when
every row has its answer, whatever it is, 3 when the table had to stop before."""
AT_ONCE = 8
_HINT = "Only fixed rules have read the pages. A small language model finds more: set GEMINI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY or WHORUNSIT_URL."


def main(arguments: Sequence[str] | None = None) -> int:
    """Answer on the terminal. Gives the exit code."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")        # a name in letters that this terminal lacks is no reason to break off
    parser = _parser()
    asked = parser.parse_args(arguments)
    if (bool(asked.website) + bool(asked.csv) + asked.mcp) != 1:
        parser.error("give one website, or --csv with a file of them, or --mcp")
    if not asked.website and (asked.json or asked.company or asked.country):
        parser.error("--json, --company and --country go with one website. In a table company and country are columns")
    if not asked.csv and (asked.out or asked.at_once):
        parser.error("--out and --at-once go with --csv")
    try:
        code = _answer(asked)
        sys.stdout.flush()                              # now we hear it when nobody reads, and not only when Python ends
        return code
    except (NotAWebsite, batch.Wrong) as wrong:
        return _wrong(wrong)
    except KeyboardInterrupt:
        return STOPPED
    except BrokenPipeError:
        with suppress(OSError, ValueError):             # what is still to be written goes nowhere, or Python complains about it at its end
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return NOBODY_READS
    except Exception as trouble:  # noqa: BLE001  (a mistake of ours: Python would end with 1, and that means "nobody")
        if isinstance(trouble, OSError) and trouble.filename:
            return _wrong(ValueError(f"{trouble.filename} cannot be used: {trouble.strerror}"))
        if isinstance(trouble, OSError) and trouble.errno in (errno.ENOSPC, errno.EFBIG, errno.EIO, getattr(errno, "EDQUOT", errno.ENOSPC)):
            _say(f"whorunsit: the answer cannot be written: {trouble.strerror}", sys.stderr)
            with suppress(OSError, ValueError):
                os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
            return COULD_NOT_LOOK
        traceback.print_exc()
        return COULD_NOT_LOOK


def _answer(asked: argparse.Namespace) -> int:
    try:
        model = None if asked.no_model else Model.from_env()
    except ValueError as wrong:
        return _wrong(wrong)
    reader = _Noting(Kept(asked.cache) if asked.cache else Reader(), asked.v)
    options = {"reader": reader, "model": model, "register": not asked.no_register, "max_cents": asked.max_cents}
    if asked.mcp:
        if hasattr(sys.stdin, "reconfigure"):
            sys.stdin.reconfigure(encoding="utf-8", errors="replace")           # the protocol speaks nothing else, whatever the terminal does
        return mcp.serve(sys.stdin, sys.stdout, options)
    if asked.csv:
        return batch.run(asked.csv, asked.out, asked.at_once or AT_ONCE, options)
    answer = whorunsit(" ".join(asked.website), asked.company, country=asked.country or "", **options)
    could_look = reader.got or not reader.asked
    if asked.json:
        print(json.dumps(answer.as_dict()))
    elif answer:
        _show(answer, model)
    else:
        _say(f"{answer.why[:1].upper()}{answer.why[1:]}.{f' {_bill(answer, model)}' if could_look else ''}")
        if could_look and not model and not asked.no_model:
            _say(_HINT)
    return SOMEBODY if answer else NOBODY if could_look else COULD_NOT_LOOK


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="whorunsit", usage=_USAGE, epilog=_MORE, allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Who runs this company? Give it a website. If it finds out there who runs the company,\nit names the person, says how sure it is, and shows the page and the words that say it.")
    parser.add_argument("website", nargs="*", metavar="WEBSITE", help="the company's website, such as acme.com")
    parser.add_argument("--company", metavar="NAME", help="the company's name, if you know it: it helps where a website belongs to a group")
    parser.add_argument("--country", metavar="LAND", help="its country (Norway, no, NOR): it helps to find the right official register")
    parser.add_argument("--json", action="store_true", help="print one JSON object and nothing else")
    parser.add_argument("--csv", metavar="FILE", help="many at once: a table with a column `website`, and `company` and `country` if you have them")
    parser.add_argument("--out", metavar="FILE", help="where the answers go (default: the terminal). What is in there already is not asked again")
    parser.add_argument("--at-once", metavar="N", type=_threads, help=f"how many websites are read at the same time (default {AT_ONCE})")
    parser.add_argument("--mcp", action="store_true", help="answer an AI assistant over the Model Context Protocol, on stdin and stdout")
    parser.add_argument("--no-model", action="store_true", help="do not ask a model, even with a key for it")
    parser.add_argument("--no-register", action="store_true", help="do not ask official company registers")
    parser.add_argument("--max-cents", metavar="N", type=_cents, default=MAX_CENTS, help=f"never spend more than this on one company (default {MAX_CENTS:g}). It needs a price: with WHORUNSIT_URL also give WHORUNSIT_PRICE")
    parser.add_argument("--cache", metavar="DIR", help="keep the pages that were read in this folder for a week, so that nobody is asked twice; older ones are deleted at the next start")
    parser.add_argument("-v", action="store_true", help="say which pages are read")
    parser.add_argument("--version", action="version", version=f"whorunsit {__version__}")
    return parser


def _cents(typed: str) -> float:
    try:
        cents = float(typed)
    except ValueError:
        cents = math.nan
    if not 0 <= cents < math.inf:
        raise argparse.ArgumentTypeError("type a number of US cents, such as 2 or 0.5")
    return cents


def _threads(typed: str) -> int:
    if not typed.isdecimal() or not 1 <= int(typed) <= 64:
        raise argparse.ArgumentTypeError("type a number from 1 to 64")
    return int(typed)


class _Noting:
    """A reader that remembers whether it could read anything at all, and with -v says what it reads."""

    def __init__(self, reader: Reads, aloud: bool) -> None:
        self.reader, self.aloud, self.asked, self.got = reader, aloud, 0, 0

    def get(self, url: str) -> Page:
        page = self.reader.get(url)
        self.asked += 1
        self.got += bool(page.text)
        if self.aloud:
            _say(f"read {page.url}" if page.text else f"not read {page.url}: {page.note or REASONS[page.reason]}", sys.stderr)
        return page


# What a person sees.

def _show(answer: Answer, model: Model | None) -> None:
    _say(_with_job(answer))
    for page in answer.pages:
        _say(f'{page.url}: "{page.words}"' if page.words else page.url, indent="  ")
    if answer.profile:
        _say(f"{answer.profile} (linked by that page)", indent="  ")
    _say(f"{answer.level}{f' ({answer.but})' if answer.but else ''}. {_bill(answer, model)}", indent="  ")
    for one in answer.others[:3]:
        _say(f"or {_with_job(one)}", indent="  ")


def _with_job(one: Answer | Person) -> str:
    by_law = one.job and not titles.posts(one.job)                      # "Represented by" is a word of the law, and no title
    return f'{one.name} ("{one.job}")' if by_law else f"{one.name}, {one.job}" if one.job else one.name


def _bill(answer: Answer, model: Model | None) -> str:
    return f"{f'{answer.cents:.3g} cents' if not model or model.priced else 'price not known'}, {answer.seconds:.1f} seconds."


def _wrong(why: ValueError) -> int:
    _say(f"whorunsit: {why}", sys.stderr)
    return WRONG_INPUT


def _say(text: str, where: TextIO | None = None, indent: str = "") -> None:
    """One line. Much of it was written by strangers, so it goes out without the signs that move a cursor, colour a
    terminal or turn letters around."""
    print(indent + " ".join("".join(sign if sign.isprintable() else " " for sign in text).split()), file=where or sys.stdout)
