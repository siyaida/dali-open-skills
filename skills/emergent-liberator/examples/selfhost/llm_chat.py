"""Self-hosted stand-in for `emergentintegrations.llm.chat` (template for backend/selfhost/llm_chat.py).

Keeps the chainable surface Emergent apps use:

    chat = LlmChat(api_key=None, session_id=sid, system_message="...").with_model("openai", "gpt-4o")
    reply: str = await chat.send_message(UserMessage(text="hi"))

and calls the official SDKs directly (openai, anthropic, google-genai) with the user's own keys.
The stub builder must compare these signatures with the app's call sites and the package source
at the pinned version, and trim providers the app does not use.

Behaviour notes
- History is kept per LlmChat instance. If the app expects turns to persist across requests for
  the same session_id, load earlier messages from the database and pass them as initial_messages.
- Keys: an explicit api_key wins unless it is an Emergent Universal Key (sk-emergent-...), which
  is ignored. Otherwise OPENAI_API_KEY / ANTHROPIC_API_KEY / GEMINI_API_KEY are read.
- Model IDs pass through unchanged. Retired model IDs fail at the provider; move them to config.
"""
from __future__ import annotations

import base64
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

PROVIDER_KEYS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY"}
DEFAULT_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "4096"))


class LlmConfigError(RuntimeError):
    """Raised when a provider key or model is missing. Never falls back silently."""


@dataclass
class ImageContent:
    image_base64: str

    @property
    def mime_type(self) -> str:
        head = self.image_base64[:12]
        if head.startswith("iVBOR"):
            return "image/png"
        if head.startswith("R0lG"):
            return "image/gif"
        if head.startswith("UklG"):
            return "image/webp"
        return "image/jpeg"


@dataclass
class FileContentWithMimeType:
    file_path: str
    mime_type: str

    def as_base64(self) -> str:
        with open(self.file_path, "rb") as fh:
            return base64.b64encode(fh.read()).decode()


@dataclass
class UserMessage:
    text: str = ""
    file_contents: list[Any] = field(default_factory=list)


class LlmChat:
    def __init__(self, api_key: str | None = None, session_id: str = "", system_message: str = "",
                 initial_messages: list[dict] | None = None) -> None:
        self._explicit_key = api_key if api_key and not api_key.startswith("sk-emergent-") else None
        self.session_id = session_id
        self.system_message = system_message
        self.provider = os.getenv("LLM_DEFAULT_PROVIDER", "openai")
        self.model = os.getenv("LLM_DEFAULT_MODEL", "")
        self.params: dict[str, Any] = {}
        self.history: list[dict] = list(initial_messages or [])  # [{"role": "user"|"assistant", "content": str}]

    # ----------------------------------------------------------- chainable config
    def with_model(self, provider: str, model: str) -> "LlmChat":
        self.provider, self.model = provider.lower(), model
        return self

    def with_params(self, **params: Any) -> "LlmChat":
        self.params.update(params)
        return self

    # ----------------------------------------------------------- public API
    async def send_message(self, message: UserMessage) -> str:
        self._check()
        text = await getattr(self, f"_send_{self._provider_name()}")(message)
        self._remember(message, text)
        return text

    async def stream_message(self, message: UserMessage) -> AsyncIterator[str]:
        self._check()
        parts: list[str] = []
        async for chunk in getattr(self, f"_stream_{self._provider_name()}")(message):
            parts.append(chunk)
            yield chunk
        self._remember(message, "".join(parts))

    # ----------------------------------------------------------- helpers
    def _provider_name(self) -> str:
        if self.provider in ("google", "gemini"):
            return "gemini"
        if self.provider not in ("openai", "anthropic"):
            raise LlmConfigError(f"provider {self.provider!r} has no adapter; add one or use litellm")
        return self.provider

    def _key(self) -> str:
        env = PROVIDER_KEYS[self._provider_name()]
        key = self._explicit_key or os.getenv(env) or (os.getenv("GOOGLE_API_KEY") if env == "GEMINI_API_KEY" else None)
        if not key:
            raise LlmConfigError(f"{env} is not set")
        return key

    def _check(self) -> None:
        if not self.model:
            raise LlmConfigError("no model set: call with_model(provider, model) or set LLM_DEFAULT_MODEL")
        self._key()

    def _remember(self, message: UserMessage, reply: str) -> None:
        self.history.append({"role": "user", "content": message.text})
        self.history.append({"role": "assistant", "content": reply})

    @staticmethod
    def _images(message: UserMessage) -> list[tuple[str, str]]:
        out = []
        for item in message.file_contents or []:
            if isinstance(item, ImageContent):
                out.append((item.mime_type, item.image_base64))
            elif isinstance(item, FileContentWithMimeType):
                out.append((item.mime_type, item.as_base64()))
        return out

    # ----------------------------------------------------------- OpenAI
    def _openai_messages(self, message: UserMessage) -> list[dict]:
        content: Any = message.text
        images = self._images(message)
        if images:
            content = [{"type": "text", "text": message.text}] + [
                {"type": "image_url", "image_url": {"url": f"data:{mt};base64,{b64}"}} for mt, b64 in images]
        msgs = [{"role": "system", "content": self.system_message}] if self.system_message else []
        return msgs + self.history + [{"role": "user", "content": content}]

    async def _send_openai(self, message: UserMessage) -> str:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self._key())
        resp = await client.chat.completions.create(model=self.model, messages=self._openai_messages(message),
                                                    **self.params)
        return resp.choices[0].message.content or ""

    async def _stream_openai(self, message: UserMessage) -> AsyncIterator[str]:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self._key())
        stream = await client.chat.completions.create(model=self.model, messages=self._openai_messages(message),
                                                      stream=True, **self.params)
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    # ----------------------------------------------------------- Anthropic
    def _anthropic_kwargs(self, message: UserMessage) -> dict:
        content: Any = message.text
        images = self._images(message)
        if images:
            content = [{"type": "image", "source": {"type": "base64", "media_type": mt, "data": b64}}
                       for mt, b64 in images] + [{"type": "text", "text": message.text}]
        params = dict(self.params)
        kwargs = {"model": self.model, "max_tokens": params.pop("max_tokens", DEFAULT_MAX_TOKENS),
                  "messages": self.history + [{"role": "user", "content": content}], **params}
        if self.system_message:
            kwargs["system"] = self.system_message
        return kwargs

    async def _send_anthropic(self, message: UserMessage) -> str:
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=self._key())
        resp = await client.messages.create(**self._anthropic_kwargs(message))
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")

    async def _stream_anthropic(self, message: UserMessage) -> AsyncIterator[str]:
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=self._key())
        async with client.messages.stream(**self._anthropic_kwargs(message)) as stream:
            async for text in stream.text_stream:
                yield text

    # ----------------------------------------------------------- Gemini (google-genai)
    def _gemini_args(self, message: UserMessage):
        from google.genai import types
        contents = [types.Content(role="model" if m["role"] == "assistant" else "user",
                                  parts=[types.Part.from_text(text=str(m["content"]))]) for m in self.history]
        parts = [types.Part.from_bytes(data=base64.b64decode(b64), mime_type=mt) for mt, b64 in self._images(message)]
        parts.append(types.Part.from_text(text=message.text))
        contents.append(types.Content(role="user", parts=parts))
        config = types.GenerateContentConfig(system_instruction=self.system_message or None, **self.params)
        return contents, config

    async def _send_gemini(self, message: UserMessage) -> str:
        from google import genai
        client = genai.Client(api_key=self._key())
        contents, config = self._gemini_args(message)
        resp = await client.aio.models.generate_content(model=self.model, contents=contents, config=config)
        return resp.text or ""

    async def _stream_gemini(self, message: UserMessage) -> AsyncIterator[str]:
        from google import genai
        client = genai.Client(api_key=self._key())
        contents, config = self._gemini_args(message)
        async for chunk in await client.aio.models.generate_content_stream(model=self.model, contents=contents,
                                                                           config=config):
            if chunk.text:
                yield chunk.text


class OpenAIImageGeneration:
    """Stand-in for emergentintegrations.llm.openai.image_generation.OpenAIImageGeneration."""

    def __init__(self, api_key: str | None = None) -> None:
        self._explicit_key = api_key if api_key and not api_key.startswith("sk-emergent-") else None

    async def generate_images(self, prompt: str, model: str = "gpt-image-1", number_of_images: int = 1,
                              **params: Any) -> list[bytes]:
        from openai import AsyncOpenAI
        key = self._explicit_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise LlmConfigError("OPENAI_API_KEY is not set")
        resp = await AsyncOpenAI(api_key=key).images.generate(model=model, prompt=prompt, n=number_of_images,
                                                              **params)
        return [base64.b64decode(d.b64_json) for d in resp.data if getattr(d, "b64_json", None)]
