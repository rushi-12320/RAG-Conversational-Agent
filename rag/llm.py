from __future__ import annotations
import os
from abc import ABC, abstractmethod
from typing import List, Dict


class LLMBackend(ABC):
    name: str

    @abstractmethod
    def generate(self, messages: List[Dict[str, str]], system: str = "") -> str:
        ...


class ClaudeLLM(LLMBackend):
    name = "Anthropic Claude (claude-3-5-haiku-20241022)"

    def __init__(self):
        import anthropic
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            raise EnvironmentError("ANTHROPIC_API_KEY not set")
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = "claude-3-5-haiku-20241022"

    def generate(self, messages, system=""):
        kwargs = dict(model=self._model, max_tokens=1024, messages=messages)
        if system:
            kwargs["system"] = system
        response = self._client.messages.create(**kwargs)
        return response.content[0].text


class GeminiLLM(LLMBackend):
    name = "Google Gemini 2.0 Flash"

    def __init__(self):
        import google.generativeai as genai
        api_key = os.environ.get("GOOGLE_API_KEY", "")
        if not api_key:
            raise EnvironmentError("GOOGLE_API_KEY not set")
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel("gemini-2.0-flash")

    def generate(self, messages, system=""):
        parts = []
        if system:
            parts.append(system + "\n\n")
        for m in messages:
            role = "User" if m["role"] == "user" else "Assistant"
            parts.append(f"{role}: {m['content']}")
        response = self._model.generate_content("\n".join(parts))
        return response.text


class OpenAILLM(LLMBackend):
    name = "OpenAI GPT-4o-mini"

    def __init__(self):
        from openai import OpenAI
        api_key = os.environ.get("OPENAI_API_KEY", "")
        if not api_key: 
            raise EnvironmentError("OPENAI_API_KEY not set")
        self._client = OpenAI(api_key=api_key)
        self._model = "gpt-4o-mini"

    def generate(self, messages, system=""):
        full_messages = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)
        response = self._client.chat.completions.create(
            model=self._model, messages=full_messages, max_tokens=1024, temperature=0
        )
        return response.choices[0].message.content


def get_llm(name: str) -> LLMBackend:
    backends = {"claude": ClaudeLLM, "openai": OpenAILLM, "gemini": GeminiLLM}
    cls = backends.get(name.lower())
    if cls is None:
        raise ValueError(f"Unknown LLM backend: {name!r}. Choose from {list(backends)}")
    return cls()