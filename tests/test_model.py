"""The small model: which one, asked how, what counts as an answer, and what it costs. No test asks a real one."""
import json
import re

import pytest
from conftest import KEY

from whorunsit import model as module
from whorunsit.model import LONGEST, MODELS, Model
from whorunsit.post import Purse

PAGE = "Ann Lee has led Acme since 2019.\nWe repair \"old\" clocks in Köln."
ANN = "1;Ann Lee;CEO;TOP"
SMALL = {"gemini": "gemini/gemini-3.5-flash-lite", "openai": "openai/gpt-6-luna", "anthropic": "anthropic/claude-haiku-5-5"}


def answer(provider, text, *, read=1000, written=100, whole=True):
    """What each provider sends back, as its documentation shows it, with some thinking before the text."""
    if provider == "gemini":
        return {"object": "interaction", "status": "completed" if whole else "incomplete",
                "steps": [{"type": "thought", "signature": "x", "summary": [{"type": "text", "text": "Let me see."}]}, {"type": "model_output", "content": [{"type": "text", "text": text}]}],
                "usage": {"total_input_tokens": read, "total_output_tokens": written - 40, "total_thought_tokens": 40, "total_tokens": read + written}}
    if provider == "openai":
        return {"object": "response", "status": "completed" if whole else "incomplete", "incomplete_details": None if whole else {"reason": "max_output_tokens"},
                "output": [{"type": "reasoning", "summary": []}, {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": text, "annotations": []}]}],
                "usage": {"input_tokens": read, "output_tokens": written, "output_tokens_details": {"reasoning_tokens": 40}}}
    return {"type": "message", "role": "assistant", "stop_reason": "end_turn" if whole else "max_tokens",
            "content": [{"type": "thinking", "thinking": "Let me see.", "signature": "x"}, {"type": "text", "text": text}], "usage": {"input_tokens": read, "output_tokens": written}}


@pytest.fixture(params=SMALL)
def provider(request):
    return request.param


@pytest.fixture
def model(provider):
    return Model(SMALL[provider], KEY)


# Which one.

def test_without_a_key_there_is_no_model():
    assert Model.from_env() is None
    assert Model.from_env({"GEMINI_API_KEY": "", "OPENAI_API_KEY": "  "}) is None


@pytest.mark.parametrize("keys, name, key", [
    ({"GEMINI_API_KEY": "g", "OPENAI_API_KEY": "o", "ANTHROPIC_API_KEY": "a"}, "gemini/gemini-3.5-flash-lite", "g"),
    ({"GOOGLE_API_KEY": "g", "OPENAI_API_KEY": "o"}, "gemini/gemini-3.5-flash-lite", "g"),
    ({"GOOGLE_API_KEY": "g", "GEMINI_API_KEY": "first"}, "gemini/gemini-3.5-flash-lite", "first"),
    ({"GEMINI_API_KEY": " ", "OPENAI_API_KEY": "o", "ANTHROPIC_API_KEY": "a"}, "openai/gpt-6-luna", "o"),
    ({"ANTHROPIC_API_KEY": "a\n"}, "anthropic/claude-haiku-5-5", "a"),
    ({"GEMINI_API_KEY": "g", "ANTHROPIC_API_KEY": "a", "WHORUNSIT_MODEL": "anthropic/claude-haiku-5-5"}, "anthropic/claude-haiku-5-5", "a"),
    ({"GEMINI_API_KEY": "g", "WHORUNSIT_MODEL": " gemini/gemini-3.1-flash-lite "}, "gemini/gemini-3.1-flash-lite", "g"),
])
def test_the_first_key_decides_unless_somebody_wants_another(monkeypatch, keys, name, key):
    for variable, value in keys.items():
        monkeypatch.setenv(variable, value)
    for found in (Model.from_env(), Model.from_env(keys)):
        assert (found.name, found._key) == (name, key)


def test_wants_a_model_but_has_no_key_for_it():
    with pytest.raises(ValueError, match="^WHORUNSIT_MODEL asks for openai/gpt-6-luna, but OPENAI_API_KEY is not set$"):
        Model.from_env({"GEMINI_API_KEY": KEY, "WHORUNSIT_MODEL": "openai/gpt-6-luna"})


@pytest.mark.parametrize("wanted", ["gpt-6-luna", "openai/gpt-99", "openai/", KEY])
def test_a_model_without_a_known_price_is_not_asked(wanted):
    with pytest.raises(ValueError) as no:
        Model.from_env({"OPENAI_API_KEY": KEY, "WHORUNSIT_MODEL": wanted})
    assert str(no.value).startswith("WHORUNSIT_MODEL must be one of gemini/") and "openai/gpt-6-luna" in str(no.value)
    assert KEY not in str(no.value)         # somebody may have mixed up the two variables
    with pytest.raises(ValueError, match="^the model must be one of "):
        Model(wanted, KEY)


def test_every_price_says_where_it_stands_and_since_when():
    assert set(SMALL.values()) < set(MODELS)
    homes = {"gemini": "https://aistudio.google.com/", "openai": "https://developers.openai.com/", "anthropic": "https://platform.claude.com/"}
    for name, price in MODELS.items():
        assert price.page.startswith(homes[name.split("/")[0]])
        assert re.fullmatch(r"202\d-\d\d-\d\d", price.seen)
        assert 0 < price.read < price.written


# How it is asked.

def test_asks_gemini(wire):
    wire.says(answer("gemini", ANN))
    assert Model(SMALL["gemini"], KEY).ask("Who runs it?", PAGE) == ANN
    address, headers, body = wire.asked[0]
    system, text = body.pop("system_instruction"), body.pop("input")
    assert address == "generativelanguage.googleapis.com/v1/interactions"       # the key is not in the address
    assert headers["x-goog-api-key"] == KEY and "Authorization" not in headers
    assert body == {"model": "gemini-3.5-flash-lite", "store": False, "generation_config": {"temperature": 0, "thinking_level": "minimal", "max_output_tokens": 2000}}
    assert (system, text) == ("Who runs it?", PAGE)


def test_asks_openai(wire):
    wire.says(answer("openai", ANN))
    assert Model(SMALL["openai"], KEY).ask("Who runs it?", PAGE) == ANN
    address, headers, body = wire.asked[0]
    system, text = body.pop("instructions"), body.pop("input")
    assert (address, headers["Authorization"]) == ("api.openai.com/v1/responses", f"Bearer {KEY}")
    assert body == {"model": "gpt-6-luna", "store": False, "reasoning": {"effort": "low"}, "max_output_tokens": 2000, "service_tier": "default", "prompt_cache_options": {"mode": "explicit"}}
    assert (system, text) == ("Who runs it?", PAGE)


def test_asks_claude(wire):
    wire.says(answer("anthropic", ANN))
    assert Model(SMALL["anthropic"], KEY).ask("Who runs it?", PAGE) == ANN
    address, headers, body = wire.asked[0]
    system, (message,) = body.pop("system"), body.pop("messages")
    assert (address, headers["Authorization"], headers["anthropic-version"]) == ("api.anthropic.com/v1/messages", f"Bearer {KEY}", "2026-10-21")
    assert "x-api-key" not in headers       # "Send only one"
    assert body == {"model": "claude-haiku-5-5", "max_tokens": 2000, "output_config": {"effort": "low"}}
    assert (system, message) == ("Who runs it?", {"role": "user", "content": PAGE})


# Any other service.

HOME = {"WHORUNSIT_URL": "http://localhost:11434/v1", "WHORUNSIT_MODEL": "small"}


def chat(text, reason="stop"):
    return {"choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": reason}], "usage": {"prompt_tokens": 1000, "completion_tokens": 100}}


@pytest.mark.parametrize("url, address", [("https://api.example.com/v1", "api.example.com/v1/chat/completions"), ("https://api.example.com/v1/chat/completions", "api.example.com/v1/chat/completions"),
                                          ("api.example.com", "api.example.com/chat/completions"), ("http://localhost:11434/v1/", "localhost:11434/v1/chat/completions")])
def test_asks_any_service_that_speaks_the_common_form(wire, url, address):
    wire.says(chat(ANN))
    model = Model.from_env({"WHORUNSIT_URL": url, "WHORUNSIT_MODEL": "small"})
    assert model.ask("Who runs it?", PAGE) == ANN
    asked, headers, body = wire.asked[0]
    assert asked == address and "Authorization" not in headers
    assert body == {"model": "small", "temperature": 0, "max_tokens": 2000, "messages": [{"role": "system", "content": "Who runs it?"}, {"role": "user", "content": PAGE}]}
    assert (model.purse.spent, model.priced) == (0, False)


def test_a_service_with_a_key_and_a_price(wire):
    wire.says(chat(ANN))
    model = Model.from_env({"WHORUNSIT_URL": "https://api.example.com/v1", "WHORUNSIT_MODEL": "small", "WHORUNSIT_KEY": KEY, "WHORUNSIT_PRICE": "0.30/2.50"})
    model.ask("s", PAGE)
    assert wire.asked[0][1]["Authorization"] == f"Bearer {KEY}" and model.purse.spent == pytest.approx(0.055) and model.priced


@pytest.mark.parametrize("change, says", [({"WHORUNSIT_MODEL": ""}, "needs WHORUNSIT_MODEL"), ({"WHORUNSIT_URL": "ftp://x"}, "is no address"), ({"WHORUNSIT_URL": "https://"}, "is no address"), ({"WHORUNSIT_PRICE": "cheap"}, "0.30/2.50"),
                                          ({"WHORUNSIT_URL": "http://api.example.com/v1", "WHORUNSIT_KEY": KEY}, "open line")])
def test_a_service_that_cannot_be_had(change, says):
    with pytest.raises(ValueError, match=re.escape(says)) as no:
        Model.from_env({**HOME, **change})
    assert KEY not in str(no.value)


@pytest.mark.parametrize("said, answer", [(chat("<think>Hm. 2;Bo Ray</think>" + ANN), ANN), (chat(ANN, "length"), None), (chat(None), None), ({"choices": []}, None), ({}, None)])
def test_what_a_model_at_home_may_send(wire, said, answer):
    wire.says(said)
    assert Model.from_env(HOME).ask("s", PAGE) == answer


# What counts as an answer.

@pytest.mark.parametrize("text", ["", " \n"])
def test_half_an_answer_is_none(wire, model, provider, text):
    wire.says(answer(provider, text))
    assert model.ask("s", PAGE) is None
    assert model.troubles == [f"{model.service} gave no whole answer"]
    assert model.purse.spent > 0            # it was billed all the same


def test_an_answer_that_was_cut_off_is_none_even_if_it_can_be_read(wire, model, provider):
    wire.says(answer(provider, ANN, whole=False))
    assert model.ask("s", PAGE) is None
    assert model.purse.spent > 0


@pytest.mark.parametrize("name, change", [
    ("anthropic", {"stop_reason": "refusal"}), ("anthropic", {"stop_reason": "schema_enforcement_failed"}), ("anthropic", {"stop_reason": None}), ("anthropic", {"content": []}), ("anthropic", {"content": None}),
    ("openai", {"output": [{"type": "message", "content": [{"type": "refusal", "refusal": ANN}]}]}), ("openai", {"output": []}), ("openai", {"status": "failed", "error": {"code": "server_error"}}),
    ("gemini", {"status": "failed"}), ("gemini", {"status": "requires_action"}), ("gemini", {"steps": []}), ("gemini", {"steps": None}), ("gemini", {"steps": [{"type": "model_output"}]}),
])
def test_a_model_that_will_not_answer(wire, name, change):
    model = Model(SMALL[name], KEY)
    wire.says({**answer(name, ANN), **change})
    assert model.ask("s", PAGE) is None
    assert model.troubles == [f"{model.service} gave no whole answer"]


def test_after_half_an_answer_the_next_question_is_asked(wire, model, provider):
    wire.says(answer(provider, ""))
    wire.says(answer(provider, ANN))
    assert (model.ask("s", PAGE), model.ask("s", PAGE)) == (None, ANN)


def test_a_wrong_key_is_said_in_plain_words(wire, model, provider):
    wire.says({"error": {"message": f"Incorrect API key provided: {KEY}"}}, 401)
    assert model.ask("s", PAGE) is None
    assert model.ask("s", PAGE) is None
    assert model.troubles == [f"the { {'gemini': 'Gemini', 'openai': 'OpenAI', 'anthropic': 'Claude'}[provider]} key was not accepted"]
    assert len(wire.asked) == 1
    assert repr(model) == f"Model('{SMALL[provider]}')"


# What it costs.

@pytest.mark.parametrize("name, cents", [("gemini/gemini-3.1-flash-lite", 0.04), ("gemini/gemini-3.5-flash-lite", 0.055), ("openai/gpt-6-luna", 0.015), ("anthropic/claude-haiku-5-5", 0.015)])
def test_counts_what_was_read_and_written(wire, name, cents):
    model = Model(name, KEY)
    wire.says(answer(name.split("/")[0], ANN, read=1000, written=100))         # with the thinking
    model.ask("s", PAGE)
    assert model.purse.spent == pytest.approx(cents)


def test_an_answer_without_a_bill_costs_the_most(wire, model, provider):
    said = answer(provider, ANN)
    del said["usage"]
    wire.says(said)
    before = model.purse.left
    assert model.ask("s", PAGE) == ANN
    assert before - model.purse.left == pytest.approx(model._most(len(f"s{PAGE}".encode())))


@pytest.mark.parametrize("name", MODELS)
def test_never_more_than_the_limit_even_if_every_byte_were_a_token(wire, name):
    """The worst case: the provider bills a token for each byte we send and all the tokens it may write."""
    model = Model(name, KEY, Purse(4.0))

    def worst():
        sent = len(json.dumps(wire.asked[-1][2], ensure_ascii=False).encode())
        return 200, {}, json.dumps(answer(name.split("/")[0], ANN, read=sent, written=module.ANSWER_TOKENS)).encode()

    wire.answers.append(worst)
    for size in (20_000, 20_000, 60_000, 9_000, 9_000, *[3_000] * 100):
        model.ask("s", "x" * size)
    assert 2.0 < model.purse.spent <= 4.0
    assert "could go over the limit of 4 cents" in model.troubles[-1]


def test_a_question_has_an_end_even_with_a_fat_purse(wire, model, provider):
    """Above 100,000 tokens Claude Haiku costs five times as much, and nobody needs a whole book to name one person."""
    wire.says(answer(provider, ANN))
    model = model.paying_from(Purse(1000))
    assert LONGEST < 100_000
    assert model.ask("s", "x" * LONGEST) is None
    assert (wire.asked, model.troubles) == ([], ["the text is too long for one question"])
