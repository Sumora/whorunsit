"""Asking a paid service: JSON goes there, JSON comes back, and a purse is asked first.

Here, and nowhere else in this package, a key is used and money is spent. The addresses are those of a few known
services that stand in the code, or the one that whoever runs this has chosen, so the rules of `web.py` for strangers'
websites are not needed; the certificates are checked the same way.

A key goes into one header of the question. It never goes into a sentence, a file or an exception.
"""
from __future__ import annotations

import copy
import json
import math
import re
import threading
import time
from collections.abc import Callable
from http.client import HTTPConnection, HTTPSConnection
from typing import Any, NamedTuple, TypeVar
from urllib.parse import urlsplit

from . import web

MAX_CENTS = 2.0                 # for one question to us, when nobody says otherwise
SECONDS = 60.0                  # for one question to a service, with its second try, when nobody says otherwise
TRIES = 2
PAUSE = 1.0                     # before the second try, when the service does not say how long
ANSWER_BYTES = 5_000_000

_Same = TypeVar("_Same", bound="Service")
_Price = Callable[[dict[str, Any]], Any]        # what came back -> cents, or anything else when it does not say


class Purse:
    """What a question may cost. Every paid call asks it first and tells it the real price afterwards."""

    def __init__(self, max_cents: float) -> None:
        self.max_cents = max_cents
        self.spent = 0.0        # cents
        self._held = 0.0        # set aside for calls that are on their way
        self._lock = threading.Lock()

    @property
    def left(self) -> float:
        return max(0.0, self.max_cents - self.spent - self._held)

    def hold(self, cents: float) -> bool:
        """May a call be made that costs so much at most? If so, the money is set aside until `pay`."""
        with self._lock:
            if not self.spent + self._held + cents <= self.max_cents + 1e-9:        # so a limit that is no number pays for nothing
                return False
            self._held += cents
            return True

    def pay(self, held: float, real: float) -> None:
        """The call is over. It could have cost `held` and has cost `real`."""
        with self._lock:
            self._held -= held
            self.spent += real


class Service:
    """Somebody who answers for money. `Model` is made of this."""

    def __init__(self, service: str, key: str, purse: Purse | None = None, seconds: float | None = None) -> None:
        self.service = service              # its name in a sentence
        self.purse = purse or Purse(MAX_CENTS)
        self.seconds = seconds              # for one question
        self.troubles: list[str] = []       # why questions brought nothing: plain sentences, each of them once
        self.status: int | None = None      # what it said to the last question: 200, 401 ...; 0 when no answer came, None when it was not asked
        self.wait = ""                      # and for how many seconds it wants no other
        self._refusal = b""                 # in its own words, for us alone: they may quote the key
        self._key = key.strip()
        self._silent = False                # to go on asking would change nothing

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.service!r})"

    def paying_from(self: _Same, purse: Purse) -> _Same:  # noqa: PYI019  (Python 3.10 has no Self)
        """The same service and key for another question: with another purse and without the old troubles."""
        other = copy.copy(self)
        other.purse, other.troubles, other.status, other._silent = purse, [], None, False
        return other

    def _post(self, url: str, headers: dict[str, str], body: dict[str, Any], most: float, price: _Price) -> dict[str, Any]:
        """The answer to one question; or {}, and `troubles` says why. Nothing that a network or a service does raises.

        `most` is what the answer can cost, in cents, and the purse is asked for that much. `price` finds in the answer
        what it has cost. Where nobody can tell (the answer was lost, or does not say) we count `most`."""
        if self._silent:
            return {}
        self.status = None
        if not all(value.isascii() and value.isprintable() for value in headers.values()):
            self.status = 401
            return self._trouble(f"the {self.service} key has a sign in it that belongs in no key", lasting=True)
        if not self.purse.hold(most):
            return self._trouble(f"the next question to {self.service} could go over the limit of {self.purse.max_cents:g} cents")
        cost = most
        try:
            headers = {**headers, "Content-Type": "application/json", "User-Agent": web.USER_AGENT}
            said = _ask(url, headers, json.dumps(body, ensure_ascii=False).encode("utf-8", "replace"), self.seconds or SECONDS)
            data, self.status, self.wait, self._refusal = _json(said.raw), said.status, said.wait, said.raw if said.status != 200 else b""
            if said.status == 200 and data and isinstance(data, dict):
                cost = _cents(price, data, most)
                return data
            if said.status == 200:
                return self._trouble(f"{self.service} sent an answer that makes no sense")
            if said.status or not said.sent:
                cost = 0.0                  # nobody bills a question that was refused or never left
            return self._trouble(*self._why(said, data))
        finally:
            self.purse.pay(most, cost)

    def _trouble(self, sentence: str, lasting: bool = False) -> dict[str, Any]:
        """Write down why there is no answer. Every sentence comes by here, so none can carry the key."""
        if len(self._key) > 5:              # "no" and "none" are what people type for a model at home, and stand in many a word
            sentence = sentence.replace(self._key, "...")
        if sentence not in self.troubles:
            self.troubles.append(sentence)
        self._silent = self._silent or lasting
        return {}

    def _why(self, said: _Said, data: Any) -> tuple[str, bool]:
        """What went wrong, for a person, and whether it will go wrong again."""
        if not said.status:
            return f"{self.service} {said.trouble}", True
        googles = said.status == 400 and re.search(rb"(?i)api[ _]key[ _](?:not|invalid|expired)", said.raw)      # it has said it so
        if said.status == 401 or googles:
            self.status = 401
            return f"the {self.service} key was not accepted", True
        means = "{} cannot answer at the moment" if said.status >= 500 else _MEANS.get(said.status, "{} did not take the question")
        return f"{means.format(self.service)} ({f'{said.status} {_code(data)}'.strip()})", said.status in _MEANS or said.status >= 500


_MEANS = {
    402: "the {} account has no money left",
    403: "{} does not let this key in, or not from this country",
    404: "{} has no such model or page for this key",
    429: "{} takes no more questions from this account for now",
}


# The wire.

class _Said(NamedTuple):
    """What came of a question."""
    status: int = 0             # 0: no answer came
    wait: str = ""              # how long the service wants us to wait
    raw: bytes = b""
    trouble: str = ""           # why no answer came
    sent: bool = True           # False: the question never left this computer


def _ask(url: str, headers: dict[str, str], payload: bytes, seconds: float) -> _Said:
    """Ask, and once more when the service is busy."""
    until = time.monotonic() + seconds
    for tries_left in reversed(range(TRIES)):
        said = _try(url, headers, payload, until, seconds)
        pause = float(said.wait) if re.fullmatch(r"\d{1,6}", said.wait) else PAUSE
        if not tries_left or said.status != 429 and said.status < 500 or time.monotonic() + pause >= until:
            break
        time.sleep(pause)
    return said


def _try(url: str, headers: dict[str, str], payload: bytes, until: float, seconds: float) -> _Said:
    """One try. It runs beside us and is left behind when it takes too long: the look-up of a name knows no time limit."""
    where, sent, came = urlsplit(url), threading.Event(), []

    def go() -> None:
        try:
            connection = _connect(where.netloc, max(0.001, until - time.monotonic()), where.scheme == "http")
            try:
                sent.set()
                if time.monotonic() >= until:           # nobody waits for us any more: then nothing leaves
                    raise TimeoutError
                connection.request("POST", f"{where.path}?{where.query}" if where.query else where.path, payload, headers)
                with connection.getresponse() as answer:
                    came.append(_Said(answer.status, answer.headers.get("Retry-After") or "", answer.read(ANSWER_BYTES + 1)))
            finally:
                connection.close()
        except Exception as trouble:  # noqa: BLE001  (its text may hold the key: only a sentence of ours goes on)
            came.append(_Said(trouble=_no_answer(trouble, sent.is_set(), seconds), sent=sent.is_set()))

    beside = threading.Thread(target=go, daemon=True)
    beside.start()
    beside.join(max(0.0, until - time.monotonic()))
    return came[0] if came else _Said(trouble=_no_answer(TimeoutError(), True, seconds), sent=sent.is_set())


def _connect(host: str, seconds: float, is_open: bool = False) -> HTTPConnection:
    """A connection to this very host, proven by its certificate, unless it is an open line to a model at home. The tests
    put their own in its place."""
    connection = HTTPConnection(host, timeout=seconds) if is_open else HTTPSConnection(host, timeout=seconds, context=web._trusted())
    try:
        connection.connect()
    except BaseException:
        connection.close()
        raise
    return connection


# What comes back.

def _no_answer(trouble: Exception, sent: bool, seconds: float) -> str:
    if isinstance(trouble, TimeoutError):
        return f"did not answer within {seconds:g} seconds"
    reason, note = web._why(trouble)
    return f"{'gave no answer' if sent else 'cannot be reached'}: {note or reason}"


def _json(raw: bytes) -> Any:
    try:
        return json.loads(raw) if len(raw) <= ANSWER_BYTES else None
    except (ValueError, RecursionError):
        return None


def _code(data: Any) -> str:
    """The short word for programs that stands in a refusal, `model_not_found`. Never the sentence beside it: that may
    quote the key."""
    if not isinstance(data, dict):
        return ""
    error = data.get("error")
    words = [error.get(name) for name in ("code", "type", "status")] if isinstance(error, dict) else [data.get("tag")]
    return next((word for word in words if isinstance(word, str) and re.fullmatch("[A-Za-z_]{3,60}", word)), "")


def _cents(price: _Price, data: dict[str, Any], most: float) -> float:
    try:
        cents = price(data)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return most
    return cents if type(cents) in (int, float) and 0 <= cents < math.inf else most
