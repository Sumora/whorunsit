"""Paying for an answer: the purse is asked first, the limit holds, and nobody ever sees the key."""
import json
import shutil
import socket
import ssl
import subprocess
import threading
import time
import traceback
from http.client import RemoteDisconnected
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from conftest import KEY

from whorunsit import post, web
from whorunsit.post import Purse, Service

URL = "https://api.acme.example/v1/ask"


def ask(service, most=1.0, price=lambda data: data.get("cents"), **body):
    return service._post(URL, {"Authorization": f"Bearer {KEY}"}, body or {"question": "why"}, most, price)


@pytest.fixture
def acme():
    return Service("Acme", KEY, Purse(2.0))


# The purse.

def test_a_purse_gives_what_it_has_and_no_more():
    purse = Purse(2.0)
    assert purse.hold(1.4)
    assert not purse.hold(0.7)              # the first call is still on its way and may cost all of it
    purse.pay(1.4, 0.3)
    assert (purse.spent, round(purse.left, 9)) == (0.3, 1.7)
    assert purse.hold(1.7) and purse.left == 0


def test_a_limit_can_be_used_up_to_the_last_cent():
    purse = Purse(1.0)
    for _ in range(10):                     # ten times 0.1 is a little less or more than 1 for a computer
        assert purse.hold(0.1)
        purse.pay(0.1, 0.1)
    assert not purse.hold(0.01)


@pytest.mark.parametrize("limit", [0, -1, float("nan")])
def test_a_limit_that_is_none_pays_for_nothing(limit):
    assert not Purse(limit).hold(0.1)


def test_calls_at_the_same_time_cannot_slip_past_together():
    purse, got, start = Purse(2.0), [], threading.Barrier(50)

    def one():
        start.wait()
        got.append(purse.hold(0.1))

    threads = [threading.Thread(target=one) for _ in range(50)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sum(got) == 20


# Asking.

def test_asks_and_books_what_the_answer_has_cost(wire, acme):
    wire.says({"text": "hello", "cents": 0.25})
    assert ask(acme, question="who?", note="Jörg \ud800") == {"text": "hello", "cents": 0.25}
    address, headers, body = wire.asked[0]
    assert (address, body) == ("api.acme.example/v1/ask", {"question": "who?", "note": "Jörg ?"})       # half a letter would be refused
    assert headers == {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "User-Agent": web.USER_AGENT}
    assert (acme.purse.spent, acme.troubles) == (0.25, [])


def test_asks_the_purse_before_it_asks_anybody_else(wire, acme):
    wire.says({"cents": 0.1})
    assert ask(acme, most=2.1) == {}
    assert (wire.asked, acme.purse.spent) == ([], 0)
    assert acme.troubles == ["the next question to Acme could go over the limit of 2 cents"]
    assert ask(acme, most=2.0)              # a smaller one is fine


def test_two_services_share_one_purse(wire):
    wire.says({"cents": 0.7})
    purse = Purse(1.0)
    assert ask(Service("Acme", KEY, purse), most=0.7) and not ask(Service("Globex", KEY, purse), most=0.7)
    assert len(wire.asked) == 1


def test_with_no_purse_of_its_own_a_service_may_spend_two_cents():
    assert Service("Acme", KEY).purse.max_cents == post.MAX_CENTS == 2.0


def test_another_question_gets_another_purse_and_a_clean_sheet(wire, acme):
    wire.says({}, 401)
    ask(acme)
    other = acme.paying_from(Purse(5.0))
    assert (other.purse.max_cents, other.troubles, acme.purse.max_cents, len(acme.troubles)) == (5.0, [], 2.0, 1)
    ask(other)
    assert len(wire.asked) == 2             # it asks again, with the same key
    assert wire.asked[0] == wire.asked[1]


@pytest.mark.parametrize("status, said, trouble", [
    (400, {"error": {"code": "invalid_request", "message": "no such field"}}, "Acme did not take the question (400 invalid_request)"),
    (400, {"error": {"code": 400, "status": "INVALID_ARGUMENT", "message": "API key not valid. Please pass a valid API key."}}, "the Acme key was not accepted"),
    (400, {"error": {"code": "invalid_request", "message": "This API key may not use this field."}}, "Acme did not take the question (400 invalid_request)"),
    (401, {"error": {"code": "invalid_api_key", "message": f"Incorrect API key provided: {KEY}"}}, "the Acme key was not accepted"),
    (401, b"<html>no</html>", "the Acme key was not accepted"),
    (402, {"error": "no more credits", "tag": "NO_MORE_CREDITS"}, "the Acme account has no money left (402 NO_MORE_CREDITS)"),
    (403, {"type": "error", "error": {"type": "permission_error"}}, "Acme does not let this key in, or not from this country (403 permission_error)"),
    (404, {"error": {"code": "model_not_found"}}, "Acme has no such model or page for this key (404 model_not_found)"),
    (429, {"error": {"code": "credit_balance_exhausted"}}, "Acme takes no more questions from this account for now (429 credit_balance_exhausted)"),
    (500, {}, "Acme cannot answer at the moment (500)"),
    (529, {"error": {"type": "overloaded_error"}}, "Acme cannot answer at the moment (529 overloaded_error)"),
    (302, b"", "Acme did not take the question (302)"),
    (400, {"error": {"code": f"bad {KEY}"}}, "Acme did not take the question (400)"),
    (400, ["error"], "Acme did not take the question (400)"),
])
def test_says_in_plain_words_what_went_wrong(wire, acme, status, said, trouble):
    wire.says(said, status)
    assert ask(acme) == {}
    assert acme.troubles == [trouble]
    assert acme.purse.spent == 0            # nobody bills a question that was refused


@pytest.mark.parametrize("status, tries", [(429, 2), (500, 2), (503, 2), (529, 2), (400, 1), (401, 1), (403, 1), (404, 1)])
def test_asks_a_second_time_only_where_that_can_help(wire, acme, status, tries):
    wire.says({}, status)
    ask(acme)
    assert len(wire.asked) == tries


def test_the_second_try_counts_once(wire, acme):
    wire.says({}, 503)
    wire.says({"cents": 0.2})
    assert ask(acme) == {"cents": 0.2}
    assert (acme.purse.spent, acme.troubles) == (0.2, [])


def test_waits_as_long_as_the_service_wants_but_not_for_ever(wire, acme, monkeypatch):
    waits = []
    monkeypatch.setattr(post.time, "sleep", waits.append)
    wire.says({}, 429, Retry_After="7")
    ask(acme)
    assert (waits, len(wire.asked)) == ([7.0], 2)
    wire.answers.clear()
    wire.says({}, 429, Retry_After="3600")
    ask(acme.paying_from(Purse(2.0)))
    assert (waits, len(wire.asked)) == ([7.0], 3)


@pytest.mark.parametrize("status, asks_again", [(401, False), (402, False), (403, False), (404, False), (429, False), (503, False), (400, True)])
def test_after_a_wrong_key_nobody_is_asked_again(wire, acme, status, asks_again):
    wire.says({}, status)
    ask(acme)
    before = len(wire.asked)
    ask(acme)
    assert (len(wire.asked) > before) is asks_again
    assert len(acme.troubles) == 1          # and it is said once


@pytest.mark.parametrize("status, seen", [(200, 200), (400, 400), (402, 402), (429, 429), (503, 503)])
def test_whoever_asks_for_many_can_see_what_was_said(wire, acme, status, seen):
    assert acme.status is None
    wire.says({"cents": 0.1}, status, Retry_After="90")
    ask(acme)
    assert (acme.status, acme.wait, acme.paying_from(Purse(2.0)).status) == (seen, "90", None)
    assert ask(acme.paying_from(Purse(0))) == {} and acme.paying_from(Purse(0)).status is None


def test_a_key_that_is_none_is_not_cut_out_of_every_word(wire):
    """People type "no" for a model at home that wants none, and read "Acme can...t be reached"."""
    wire.before = ConnectionRefusedError(111, "Connection refused")
    service = Service("Acme", "no")
    ask(service)
    assert service.troubles == ["Acme cannot be reached: Connection refused"]


# What is not known costs the most it can.

def broken_tls():
    trouble = ssl.SSLError(1, "broken")
    trouble.reason = "DECRYPTION_FAILED_OR_BAD_RECORD_MAC"         # the library always says it, an error made by hand does not
    return trouble


@pytest.mark.parametrize("lost", [TimeoutError(), ConnectionResetError(), RemoteDisconnected("gone"), broken_tls()])
def test_an_answer_that_was_lost_may_have_been_billed(wire, acme, lost):
    wire.answers.append(lost)
    assert ask(acme, most=0.9) == {}
    assert (acme.purse.spent, len(wire.asked)) == (0.9, 1)
    assert acme.troubles[0].startswith("Acme ")


@pytest.mark.parametrize("trouble, says", [
    (socket.gaierror(socket.EAI_AGAIN, "x"), "is this computer online?"), (ConnectionRefusedError(111, "Connection refused"), "Connection refused"), (TimeoutError(), "within 60 seconds"),
    (web._No("cannot connect", "no certificates"), "no certificates"),
])
def test_a_question_that_never_left_costs_nothing(wire, acme, trouble, says):
    wire.before = trouble
    assert ask(acme) == {}
    assert (acme.purse.spent, wire.asked) == (0, [])
    assert says in acme.troubles[0]


@pytest.mark.parametrize("body", [b"", b"<html>hello</html>", b"{}", b"[1]", b'{"text": "hel', b"[" * 100_000, b'{"a": "' + b"x" * 6_000_000 + b'"}', b"\xff\xfe"])
def test_an_answer_that_makes_no_sense(wire, acme, body):
    wire.says(body)
    assert ask(acme, most=0.9) == {}
    assert (acme.troubles, acme.purse.spent) == (["Acme sent an answer that makes no sense"], 0.9)


@pytest.mark.parametrize("cents", [None, -1, float("nan"), "0.1", True])
def test_an_answer_that_does_not_say_its_price(wire, acme, cents):
    wire.says({"text": "hello", "cents": cents})
    assert ask(acme, most=0.9)
    assert acme.purse.spent == 0.9


def test_a_price_that_cannot_be_read(wire, acme):
    wire.says({"text": "hello"})
    assert ask(acme, most=0.9, price=lambda data: data["usage"]["tokens"]) == {"text": "hello"}
    assert acme.purse.spent == 0.9


# Time.

@pytest.mark.parametrize("where, cost", [("before", 0), ("after", 0.9)])
def test_a_service_that_never_answers(wire, acme, monkeypatch, where, cost):
    monkeypatch.setattr(post, "SECONDS", 0.2)
    if where == "before":
        wire.before = lambda: time.sleep(5)
    else:
        wire.answers.append(lambda: time.sleep(5))
    began = time.monotonic()
    assert ask(acme, most=0.9) == {}
    assert time.monotonic() - began < 2
    assert (acme.troubles, acme.purse.spent) == (["Acme did not answer within 0.2 seconds"], cost)


def test_nothing_leaves_any_more_once_we_have_gone(wire, acme, monkeypatch):
    monkeypatch.setattr(post, "SECONDS", 0.1)
    wire.before = lambda: time.sleep(0.3)           # the name is found at last, when nobody waits for it
    wire.says({"cents": 0.1})
    assert ask(acme) == {}
    time.sleep(0.4)
    assert (wire.asked, acme.purse.spent) == ([], 0)


def test_two_tries_share_the_time_of_one(wire, acme, monkeypatch):
    monkeypatch.setattr(post, "SECONDS", 0.4)

    def slow():
        time.sleep(0.3)
        return 503, {}, b"{}"

    wire.answers.append(slow)
    began = time.monotonic()
    ask(acme)
    assert time.monotonic() - began < 0.6


def test_the_limits_are_the_ones_we_promise():
    assert (post.SECONDS, post.TRIES) == (60.0, 2)


# The key.

@pytest.mark.parametrize("key", ["sk-ab\nc", "sk-ab\r\nX-Other: 1", "“sk-abc”", "sk ünd"])
def test_a_key_with_a_line_break_or_a_curly_quote_goes_nowhere(wire, key):
    service = Service("Acme", key)
    assert service._post(URL, {"Authorization": f"Bearer {service._key}"}, {}, 0.1, lambda data: 0) == {}
    assert (wire.asked, service.purse.spent) == ([], 0)
    assert service.troubles == ["the Acme key has a sign in it that belongs in no key"]


def test_blanks_around_a_key_do_not_matter():
    assert Service("Acme", f" {KEY}\n")._key == KEY


@pytest.mark.parametrize("trouble", [ValueError(f"Invalid header value {KEY!r}"), OSError(KEY), UnicodeEncodeError("latin-1", KEY, 0, 1, KEY), RuntimeError(KEY), OSError(5, KEY)])
@pytest.mark.parametrize("where", ["before", "after"])
def test_no_trouble_ever_shows_the_key(wire, acme, trouble, where):
    if where == "before":
        wire.before = trouble
    else:
        wire.answers.append(trouble)
    assert ask(acme) == {}
    assert acme.troubles and KEY not in repr(acme.troubles) + repr(acme) + str(acme) + repr(acme.purse)


def test_even_ctrl_c_shows_no_key_and_still_counts_the_money(wire, acme, monkeypatch):
    wire.says({"cents": 0.1})
    monkeypatch.setattr(post.threading.Thread, "join", lambda *_: (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        ask(acme, most=0.9)
    assert KEY not in traceback.format_exc()
    assert acme.purse.spent == 0.9


# The real line, on this computer.

class Real(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.asked.append((self.path, self.headers["Authorization"], self.rfile.read(int(self.headers["Content-Length"]))))
        body = json.dumps({"text": "hello", "cents": 0.1}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


@pytest.fixture
def real(tmp_path, monkeypatch):
    """A service with a certificate for api.acme.example. Whoever connects to anybody lands there."""
    if not shutil.which("openssl"):
        pytest.skip("this test makes its certificate with the openssl command")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "key.pem", "-out", "cert.pem", "-days", "2", "-subj", "/CN=api.acme.example",
                    "-addext", "subjectAltName=DNS:api.acme.example", "-addext", "keyUsage=critical,digitalSignature,keyCertSign"], cwd=tmp_path, check=True, capture_output=True)
    server = HTTPServer(("127.0.0.1", 0), Real)
    server.asked, server.handle_error = [], lambda *_: None
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(tmp_path / "cert.pem", tmp_path / "key.pem")
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    connect = socket.create_connection
    server.dialled = []
    monkeypatch.setattr(socket, "create_connection", lambda address, *more: server.dialled.append(address) or connect(server.server_address, *more))
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
    monkeypatch.setenv("SSL_CERT_FILE", str(tmp_path / "cert.pem"))
    yield server
    server.shutdown()
    server.server_close()


def test_the_real_line(real, acme):
    assert ask(acme, question="who?") == {"text": "hello", "cents": 0.1}
    assert acme.troubles == []
    assert real.dialled == [("api.acme.example", 443)]
    assert real.asked == [("/v1/ask", f"Bearer {KEY}", b'{"question": "who?"}')]


def test_nobody_without_the_right_certificate_gets_the_key(real, acme):
    assert acme._post("https://api.globex.example/v1", {"Authorization": f"Bearer {KEY}"}, {}, 1.0, lambda data: 0) == {}
    assert real.asked == []
    assert "certificate is not valid" in acme.troubles[0]
    assert acme.purse.spent == 0
