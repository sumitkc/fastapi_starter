from types import SimpleNamespace

import pytest

from app.api.deps import get_openai_client


def make_chunk(text):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text))])


class FakeOpenAI:
    def __init__(self, chunks):
        self.calls = []
        self._chunks = chunks
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        return iter(self._chunks)


@pytest.fixture
def fake_openai(client):
    fake = FakeOpenAI(
        [
            SimpleNamespace(choices=[]),  # e.g. usage-only chunk
            make_chunk(None),  # role-only first chunk
            make_chunk("The capital "),
            make_chunk("is Paris."),
        ]
    )
    client.app.dependency_overrides[get_openai_client] = lambda: fake
    return fake


def test_ask_streams_text(client, fake_openai):
    messages = [{"role": "user", "content": "What is the capital of France?"}]

    response = client.post("/ask/streaming", json={"messages": messages})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == "The capital is Paris."
    assert fake_openai.calls[0]["stream"] is True
    assert fake_openai.calls[0]["messages"] == messages


def test_ask_result_returns_json_with_usage(client):
    reply = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{"answer": "Paris.", "sources": ["Wikipedia"], "confidence": 0.95}'))],
        usage=SimpleNamespace(prompt_tokens=1000, completion_tokens=500, total_tokens=1500),
    )
    fake = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kw: reply))
    )
    client.app.dependency_overrides[get_openai_client] = lambda: fake

    response = client.post(
        "/ask/result", json={"messages": [{"role": "user", "content": "Capital of France?"}]}
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Paris.",
        "tokens_used": 1500,
        "cost_usd": 0.00045,  # 1000*0.15/1M + 500*0.60/1M
        "sources": ["Wikipedia"],
        "confidence": 0.95,
    }


def test_ask_requires_messages(client, fake_openai):
    response = client.post("/ask/streaming", json={"messages": []})

    assert response.status_code == 422


def test_parse_result_falls_back_on_plain_text():
    from app.api.routes.ask import parse_result

    assert parse_result("just text") == ("just text", [], 0.0)


def test_parse_result_clamps_confidence():
    from app.api.routes.ask import parse_result

    assert parse_result('{"answer": "x", "sources": null, "confidence": 7}') == ("x", [], 1.0)


def test_ask_result_returns_fallback_when_openai_fails(client):
    from openai import OpenAIError

    def boom(**kw):
        raise OpenAIError("down")

    fake = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=boom)))
    client.app.dependency_overrides[get_openai_client] = lambda: fake

    response = client.post("/ask/result", json={"messages": [{"role": "user", "content": "hi"}]})

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Sorry, I couldn't find the answer at the moment.",
        "tokens_used": 0,
        "cost_usd": None,
        "sources": [],
        "confidence": 0.0,
    }
