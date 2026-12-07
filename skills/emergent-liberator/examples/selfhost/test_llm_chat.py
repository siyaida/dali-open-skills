"""Offline tests for the LlmChat shim (template for backend/tests/test_selfhost_llm_chat.py).

No network, no real keys: the provider client is replaced with a fake. Run with
`pytest -q backend/tests/test_selfhost_llm_chat.py` (needs pytest and pytest-asyncio).
"""
from __future__ import annotations

import sys
import types

import pytest

from selfhost.llm_chat import LlmChat, LlmConfigError, UserMessage


class _FakeCompletions:
    def __init__(self, sink: dict) -> None:
        self.sink = sink

    async def create(self, **kwargs):
        self.sink.update(kwargs)
        msg = types.SimpleNamespace(content="hello from fake")
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])


class _FakeAsyncOpenAI:
    last: dict = {}

    def __init__(self, api_key: str) -> None:
        _FakeAsyncOpenAI.last = {"api_key": api_key}
        self.chat = types.SimpleNamespace(completions=_FakeCompletions(_FakeAsyncOpenAI.last))


@pytest.fixture
def fake_openai(monkeypatch):
    module = types.ModuleType("openai")
    module.AsyncOpenAI = _FakeAsyncOpenAI
    monkeypatch.setitem(sys.modules, "openai", module)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-real")
    return _FakeAsyncOpenAI


@pytest.mark.asyncio
async def test_send_message_uses_own_key_and_keeps_history(fake_openai):
    chat = LlmChat(api_key="sk-emergent-ignored", session_id="s1", system_message="be brief") \
        .with_model("openai", "test-model")
    reply = await chat.send_message(UserMessage(text="hi"))
    assert reply == "hello from fake"
    assert fake_openai.last["api_key"] == "test-key-not-real"  # Universal Key is ignored
    assert fake_openai.last["messages"][0] == {"role": "system", "content": "be brief"}
    assert chat.history[-1] == {"role": "assistant", "content": "hello from fake"}


@pytest.mark.asyncio
async def test_missing_key_fails_loudly(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    chat = LlmChat(session_id="s2").with_model("anthropic", "test-model")
    with pytest.raises(LlmConfigError):
        await chat.send_message(UserMessage(text="hi"))
