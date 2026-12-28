"""The other end of the line, as it exists only in the tests: it writes down what it is asked and says what the test
wants. No test needs the internet, a real key or money."""
import json

import pytest

from whorunsit import post

KEY = "no-key"         # opens nothing


class Wire:
    """Takes the place of `post._connect`."""

    def __init__(self):
        self.answers = []           # one for each request: (status, headers, body), an exception or a function; the last one is said again and again
        self.asked = []             # one for each request: (address, headers, body)
        self.before = None          # an exception or a function in the place of a connection

    def says(self, body, status=200, **headers):
        raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.answers.append((status, {name.replace("_", "-"): value for name, value in headers.items()}, raw))

    def connect(self, host, seconds, is_open=False):
        if self.before:
            _do(self.before)
        return Line(self, host)

    @property
    def sent(self):
        """Everything that left this computer, in one string."""
        return json.dumps(self.asked, ensure_ascii=False)


class Line:
    def __init__(self, wire, host):
        self.wire, self.host = wire, host

    def request(self, method, path, body, headers):
        assert method == "POST"
        self.wire.asked.append((self.host + path, dict(headers), json.loads(body)))

    def getresponse(self):
        answer = self.wire.answers.pop(0) if len(self.wire.answers) > 1 else self.wire.answers[0]
        return Said(*_do(answer))

    def close(self):
        pass


class Said:
    def __init__(self, status, headers, body):
        self.status, self.headers, self.body = status, headers, body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def read(self, limit):
        return self.body[:limit]


def _do(it):
    if isinstance(it, BaseException):
        raise it
    return it() if callable(it) else it


@pytest.fixture
def wire(monkeypatch):
    wire = Wire()
    monkeypatch.setattr(post, "_connect", wire.connect)
    monkeypatch.setattr(post, "PAUSE", 0.0)
    return wire


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    """Whoever runs these tests may have real keys. No test sees them."""
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "WHORUNSIT_MODEL", "WHORUNSIT_URL", "WHORUNSIT_KEY", "WHORUNSIT_PRICE", "WHORUNSIT_SECONDS", "COMPANIES_HOUSE_KEY"):
        monkeypatch.delenv(name, raising=False)
