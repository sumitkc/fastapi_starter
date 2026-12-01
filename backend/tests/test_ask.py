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

    response = client.post("/ask", json={"messages": messages})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == "The capital is Paris."
    assert fake_openai.calls[0]["stream"] is True
    assert fake_openai.calls[0]["messages"] == messages


def test_ask_requires_messages(client, fake_openai):
    response = client.post("/ask", json={"messages": []})

    assert response.status_code == 422
