"""Thin LLM layer: Claude when a key is present, a deterministic offline client otherwise.

The offline client is not a toy. It lets the whole pipeline, the tests and CI run
without credentials or spend, and it returns the deterministic draft that the
prompt carries, so you can diff what the model changed against a known baseline.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Protocol

DEFAULT_MODEL = os.environ.get("FPA_AI_MODEL", "claude-sonnet-5-5")

# EUR per million tokens; override via env when prices move. Used for cost logging only.
PRICE_IN = float(os.environ.get("FPA_AI_PRICE_IN_EUR", "2.80"))
PRICE_OUT = float(os.environ.get("FPA_AI_PRICE_OUT_EUR", "14.00"))


class LLMClient(Protocol):
    name: str

    def complete(self, system: str, user: str, max_tokens: int = 800) -> str: ...


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def cost_eur(self) -> float:
        return (self.input_tokens * PRICE_IN + self.output_tokens * PRICE_OUT) / 1e6


@dataclass
class OfflineClient:
    """Returns the <draft>...</draft> block from the prompt, unchanged."""

    name: str = "offline"
    usage: Usage = field(default_factory=Usage)

    def complete(self, system: str, user: str, max_tokens: int = 800) -> str:
        self.usage.calls += 1
        m = re.search(r"<draft>(.*?)</draft>", user, re.DOTALL)
        return m.group(1).strip() if m else "No draft supplied."


@dataclass
class ClaudeClient:
    model: str = DEFAULT_MODEL
    temperature: float = 0.2
    name: str = "claude"
    usage: Usage = field(default_factory=Usage)

    def __post_init__(self) -> None:
        import anthropic  # optional dependency: pip install fpa-ai-toolkit[llm]

        self._client = anthropic.Anthropic()
        self.name = f"claude:{self.model}"

    def complete(self, system: str, user: str, max_tokens: int = 800) -> str:
        resp = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=self.temperature,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        self.usage.calls += 1
        self.usage.input_tokens += resp.usage.input_tokens
        self.usage.output_tokens += resp.usage.output_tokens
        return "".join(b.text for b in resp.content if b.type == "text").strip()


def get_client(prefer_offline: bool = False) -> LLMClient:
    if prefer_offline or not os.environ.get("ANTHROPIC_API_KEY"):
        return OfflineClient()
    return ClaudeClient()
