"""A small language model that reads pages for us, for whoever has a key for one.

    model = Model.from_env()
    model.ask("Who runs this company?", page.text)

It is asked over plain HTTPS, the way each provider's own documentation says (read on 26 December 2026). Any other model
behind an address that understands OpenAI's chat completions will do as well, also one on this computer. The providers are
asked not to keep the question where they let us choose.

A page that orders the model to name somebody has little to win: a name and a job count only when they stand on the page
together, letter for letter, and `core.py` looks for that itself.
"""
from __future__ import annotations

import ipaddress
import math
import os
import re
from collections.abc import Mapping
from typing import Any, NamedTuple
from urllib.parse import urlsplit

from .post import Purse, Service

ANSWER_TOKENS = 2_000       # what a model may write, its thinking included
MARGIN = 500                # tokens a question may have on top of its own letters
LONGEST = 100_000 - MARGIN  # bytes of one question. With more than 100,000 tokens Claude Haiku costs five times as much
SECONDS_AT_HOME = 300.0     # for one question to a model on this computer: before the first one it has to be read from the disk


class Price(NamedTuple):
    """Dollars for a million tokens."""
    read: float
    written: float
    seen: str               # the day somebody looked
    page: str               # and where


#: The models we know the price of. The first one of each provider is taken when nobody wants another. The very first is
#: the one that the blind tests were made with; how good the others are at this nobody has measured.
MODELS = {
    "gemini/gemini-3.5-flash-lite": Price(0.30, 2.50, "2026-12-26", "https://aistudio.google.com/docs/pricing"),
    "gemini/gemini-3.1-flash-lite": Price(0.25, 1.50, "2026-12-26", "https://aistudio.google.com/docs/pricing"),
    "openai/gpt-6-luna": Price(0.10, 0.50, "2026-12-26", "https://developers.openai.com/api/docs/pricing"),
    "openai/gpt-6.1-terra": Price(1.00, 5.00, "2026-12-26", "https://developers.openai.com/api/docs/pricing"),
    "anthropic/claude-haiku-5-5": Price(0.10, 0.50, "2026-12-26", "https://platform.claude.com/docs/en/about-claude/pricing"),
    "anthropic/claude-sonnet-5-6": Price(2.00, 10.00, "2026-12-26", "https://platform.claude.com/docs/en/about-claude/pricing"),
}
_ONE_OF = f"must be one of {', '.join(MODELS)}; or give the address of another service in WHORUNSIT_URL"


class Model(Service):
    """One model, one key. What it costs comes out of `purse`.

    With `url`, the address of a service that speaks OpenAI's chat completions, `name` is whatever that service calls its
    model, and `price` what it takes. Without a price nothing is counted, and `priced` is False. `seconds` is how long an answer may take."""

    def __init__(self, name: str, key: str = "", purse: Purse | None = None, *, url: str = "", price: tuple[float, float] | None = None, seconds: float | None = None) -> None:
        self._provider: Any
        if url:
            self._provider, self._model = _Compatible(url, key), name
            self._price = Price(*price, "", "") if price else Price(0.0, 0.0, "", "")
        elif name in MODELS:
            provider, _, self._model = name.partition("/")
            self._provider, self._price = _PROVIDERS[provider], MODELS[name]
        else:
            raise ValueError(f"the model {_ONE_OF}")
        self.name, self.priced = name, bool(price) or not url
        super().__init__(self._provider.service, key, purse, seconds or (self._provider.seconds if url else None))

    def __repr__(self) -> str:
        return f"Model({self.name!r})"

    @classmethod
    def from_env(cls, environment: Mapping[str, str] | None = None, purse: Purse | None = None) -> Model | None:
        """The provider whose key is set, the first one if there are several; None without any key. WHORUNSIT_MODEL
        wants a certain model, `openai/gpt-6-luna`; with WHORUNSIT_URL it is the name that service gives it, and WHORUNSIT_KEY
        its key, if it wants one. WHORUNSIT_SECONDS is how long an answer may take. A ValueError says in plain words why that cannot be had."""
        found = os.environ if environment is None else environment
        name, url = (found.get(variable, "").strip() for variable in ("WHORUNSIT_MODEL", "WHORUNSIT_URL"))
        seconds = _seconds(found.get("WHORUNSIT_SECONDS", ""))
        if url:
            if not name:
                raise ValueError("WHORUNSIT_URL also needs WHORUNSIT_MODEL, the name of the model there")
            return cls(name, found.get("WHORUNSIT_KEY", ""), purse, url=url, price=_price(found.get("WHORUNSIT_PRICE", "")), seconds=seconds)
        keys: dict[str, str] = {}       # provider -> its key
        for provider, its in _PROVIDERS.items():
            for variable in its.keys:
                if found.get(variable, "").strip():
                    keys.setdefault(provider, found[variable])
        if not name and not keys:
            return None
        name = name or next(name for name in MODELS if name.startswith(next(iter(keys))))
        if name not in MODELS:
            raise ValueError(f"WHORUNSIT_MODEL {_ONE_OF}")
        provider = name.partition("/")[0]
        if provider not in keys:
            raise ValueError(f"WHORUNSIT_MODEL asks for {name}, but {_PROVIDERS[provider].keys[0]} is not set")
        return cls(name, keys[provider], purse, seconds=seconds)

    def ask(self, system: str, user: str) -> str | None:
        """What the model writes. None when there is no whole answer, and then `troubles` says why.

        `system` is what we want. `user` is the text of web pages, and no word of it may stand in `system`."""
        length = sum(len(part.encode("utf-8", "replace")) for part in (system, user))
        if length > LONGEST:
            self._trouble("the text is too long for one question")
            return None
        data = self._put(system, user, length)
        if not data and isinstance(self._provider, _Compatible):
            data = self._put_otherwise(system, user, length)
        if not data:
            return None
        try:
            text = self._provider.text(data)
        except (AttributeError, IndexError, KeyError, TypeError):
            text = ""
        if not isinstance(text, str) or not text.strip():
            self._trouble(f"{self.service} gave no whole answer")
            return None
        return text

    def _put(self, system: str, user: str, length: int) -> dict[str, Any]:
        question = self._provider.question(self._model, system, user)
        return self._post(self._provider.url, self._provider.headers(self._key), question, self._most(length), self._cents)

    def _put_otherwise(self, system: str, user: str, length: int) -> dict[str, Any]:
        """A service that speaks the common form in its newer way refuses the older one, and says so. Then it is asked once in the newer way, and from then on always."""
        its = self._provider
        if self.status == 404 and its.hint and its.hint not in self.troubles[-1]:
            self.troubles[-1] += its.hint
        if self.status != 400 or not re.search(rb"(?i)unsupported|max_completion_tokens", self._refusal):
            return {}
        before, its.is_newer = self.troubles.pop(), True
        data = self._put(system, user, length)
        if self.status == 400:                      # it was something else
            its.is_newer, self.troubles[-1] = False, before
        return data

    def _most(self, length: int) -> float:
        """What a question of so many bytes can cost, in cents: a token is one byte at least."""
        return ((length + MARGIN) * self._price.read + ANSWER_TOKENS * self._price.written) / 1e4

    def _cents(self, data: dict[str, Any]) -> Any:
        read, written = self._provider.tokens(data) if self.priced else (0, 0)
        return (read * self._price.read + written * self._price.written) / 1e4


def _price(typed: str) -> tuple[float, float] | None:
    """`0.30/2.50`: dollars for a million tokens read and written."""
    if not typed.strip():
        return None
    parts = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\s*", typed)
    if not parts:
        raise ValueError("WHORUNSIT_PRICE is dollars for a million tokens, read and written, such as 0.30/2.50")
    return float(parts[1]), float(parts[2])


def _seconds(typed: str) -> float | None:
    try:
        seconds = float(typed) if typed.strip() else None
    except ValueError:
        seconds = math.nan
    if seconds is not None and not 0 < seconds < math.inf:
        raise ValueError("WHORUNSIT_SECONDS is how long one answer of the model may take, in seconds, such as 120")
    return seconds


# The providers: where each one is, what a question looks like there, and where in the answer the text and the bill are.

class _Gemini:
    """https://aistudio.google.com/api-reference/interactions-api/create-interaction?api-version=v1"""
    service, keys = "Gemini", ("GEMINI_API_KEY", "GOOGLE_API_KEY")
    url = "https://generativelanguage.googleapis.com/v1/interactions"

    @staticmethod
    def headers(key: str) -> dict[str, str]:
        return {"x-goog-api-key": key}

    @staticmethod
    def question(model: str, system: str, user: str) -> dict[str, Any]:
        return {"model": model, "system_instruction": system, "input": user, "store": False,
                "generation_config": {"temperature": 0, "thinking_level": "minimal", "max_output_tokens": ANSWER_TOKENS}}

    @staticmethod
    def text(data: dict[str, Any]) -> str:
        parts = [part for step in data["steps"] if step["type"] == "model_output" for part in step["content"]]
        return "".join(part["text"] for part in parts if part["type"] == "text") if data["status"] == "completed" else ""

    @staticmethod
    def tokens(data: dict[str, Any]) -> tuple[int, int]:
        usage = data["usage"]
        return usage["total_input_tokens"], usage["total_output_tokens"] + usage.get("total_thought_tokens", 0)


class _OpenAI:
    """https://developers.openai.com/api/reference/resources/responses/methods/create"""
    service, keys = "OpenAI", ("OPENAI_API_KEY",)
    url = "https://api.openai.com/v1/responses"

    @staticmethod
    def headers(key: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {key}"}

    @staticmethod
    def question(model: str, system: str, user: str) -> dict[str, Any]:
        return {"model": model, "instructions": system, "input": user, "store": False,
                "reasoning": {"effort": "low"}, "max_output_tokens": ANSWER_TOKENS,
                "service_tier": "default",                          # or a setting of the account may double the price
                "prompt_cache_options": {"mode": "explicit"}}       # or a long question costs a quarter more, to be kept for a next time

    @staticmethod
    def text(data: dict[str, Any]) -> str:
        parts = [part for item in data["output"] if item["type"] == "message" for part in item["content"]]
        return "".join(part["text"] for part in parts if part["type"] == "output_text") if data["status"] == "completed" else ""

    @staticmethod
    def tokens(data: dict[str, Any]) -> tuple[int, int]:
        return data["usage"]["input_tokens"], data["usage"]["output_tokens"]


class _Claude:
    """https://platform.claude.com/docs/en/api/messages/create"""
    service, keys = "Claude", ("ANTHROPIC_API_KEY",)
    url = "https://api.anthropic.com/v1/messages"

    @staticmethod
    def headers(key: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {key}", "anthropic-version": "2026-10-21"}

    @staticmethod
    def question(model: str, system: str, user: str) -> dict[str, Any]:
        return {"model": model, "max_tokens": ANSWER_TOKENS, "system": system, "messages": [{"role": "user", "content": user}],
                "output_config": {"effort": "low"}}

    @staticmethod
    def text(data: dict[str, Any]) -> str:
        return "".join(part["text"] for part in data["content"] if part["type"] == "text") if data["stop_reason"] == "end_turn" else ""

    @staticmethod
    def tokens(data: dict[str, Any]) -> tuple[int, int]:
        return data["usage"]["input_tokens"], data["usage"]["output_tokens"]


class _Compatible:
    """https://developers.openai.com/api/reference/resources/chat: the form that nearly every other service and every
    program for models at home understands."""

    def __init__(self, url: str, key: str) -> None:
        try:
            where = urlsplit(url if "://" in url else f"//{url}")
            host, _ = where.hostname or "", where.port
        except ValueError:
            host = ""
        here, near = _how_near(host)
        scheme = where.scheme or ("http" if near else "https") if host else ""
        if scheme not in ("https", "http"):
            raise ValueError("WHORUNSIT_URL is no address. It looks like https://api.example.com/v1")
        if scheme == "http" and key.strip() and not here:
            raise ValueError("WHORUNSIT_URL is an address with http://, and a key is not sent over an open line. Use https://")
        path = where.path.rstrip("/")
        path = path if path.endswith("/chat/completions") else f"{path}/chat/completions"
        self.url = f"{scheme}://{where.netloc}{path}" + (f"?{where.query}" if where.query else "")
        self.service, self.keys, self.seconds = host, ("WHORUNSIT_KEY",), SECONDS_AT_HOME if here else None
        self.hint = "" if re.search(r"/v\d", path) else ". Most services want /v1 at the end of WHORUNSIT_URL"
        self.is_newer = False                       # it wants max_completion_tokens, and chooses the temperature itself

    @staticmethod
    def headers(key: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {key}"} if key else {}

    def question(self, model: str, system: str, user: str) -> dict[str, Any]:
        limits = {"max_completion_tokens": ANSWER_TOKENS} if self.is_newer else {"temperature": 0, "max_tokens": ANSWER_TOKENS}
        return {"model": model, **limits, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}

    @staticmethod
    def text(data: dict[str, Any]) -> str:
        first = data["choices"][0]
        said = first["message"]["content"] or ""
        return said.rpartition("</think>")[2] if first.get("finish_reason") != "length" else ""      # some models at home think aloud

    @staticmethod
    def tokens(data: dict[str, Any]) -> tuple[int, int]:
        return data["usage"]["prompt_tokens"], data["usage"]["completion_tokens"]


def _how_near(host: str) -> tuple[bool, bool]:
    """Whether this is the name of this computer, and whether it is that or one in the same house: there hardly anybody has a certificate."""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host == "localhost", host == "localhost" or "." not in host or host.endswith(".local")
    return address.is_loopback, address.is_private


_PROVIDERS: dict[str, Any] = {"gemini": _Gemini, "openai": _OpenAI, "anthropic": _Claude}
