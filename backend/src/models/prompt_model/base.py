# base.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from .feedback import SYSTEM_PROMPTS

@dataclass(frozen=True)
class PromptBuilder:
    """
    Bygger systemprompt för given feedback_type och RAG-kontent.
    KONTEXT (hämtad via RAG):
    ---
    ...
    ---
    """
    context_header: str = "KONTEXT (hämtad via RAG):"
    block_delimiter: str = "---"

    def get_system_prompt(self, feedback_type: str, context: Iterable[Any] | None = None) -> str:
        if feedback_type not in SYSTEM_PROMPTS:
            available = ", ".join(sorted(SYSTEM_PROMPTS.keys()))
            raise KeyError(f"Okänd feedback_type: {feedback_type}. Tillgängliga: {available}")

        base = SYSTEM_PROMPTS[feedback_type].strip()
        context_text = self._format_context(context or [])
        return f"{base}\n\n{self.context_header}\n{self.block_delimiter}\n{context_text}\n{self.block_delimiter}".strip()

    def _format_context(self, context: Iterable[Any]) -> str:
        parts: list[str] = []
        for item in context:
            if item is None:
                continue
            if isinstance(item, dict):
                # Försök plocka ut vanliga fält utan att anta exakt format
                snippet = item.get("text") or item.get("content") or item.get("snippet") or str(item)
                source = item.get("source") or item.get("title") or item.get("id")
                if source:
                    parts.append(f"[{source}] {snippet}".strip())
                else:
                    parts.append(str(snippet).strip())
            else:
                parts.append(str(item).strip())

        joined = "\n\n".join([p for p in parts if p])
        return joined if joined else "(Ingen KONTEXT tillgänglig.)"
