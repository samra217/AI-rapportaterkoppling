
"""
PromptBuilder – ansvarar för att sätta ihop det slutliga system-promptet
som skickas till LLM-providern.

Kombinerar:
  - Det instruktions- och CoT-baserade system-promptet (från feedback.py)
  - RAG-kontext hämtad av retrievern
"""


class PromptBuilder:
    """
    Bygger det slutliga system-promptet för en given feedback_type och RAG-kontext.

    Användning:
        builder = PromptBuilder(SYSTEM_PROMPTS)
        system_prompt = builder.get_system_prompt("general", context_chunks)
    """

    def __init__(self, prompts: dict[str, str]):
        self._prompts = prompts

    def get_system_prompt(self, feedback_type: str, context: list[str]) -> str:
        """
        Returnerar ett komplett system-prompt med CoT-instruktioner och RAG-kontext.

        Args:
            feedback_type: Typ av återkoppling, t.ex. "general".
            context:       Lista med relevanta textchunks från retrievern.

        Returns:
            Komplett system-prompt som sträng.
        """
        base = self._prompts.get(feedback_type) or self._prompts.get("general", "")
        rag_context = "\n\n".join(context)
        return self._inject_context(base, rag_context)

    def _inject_context(self, base_prompt: str, context: str) -> str:
        """
        Injicerar RAG-kontext i slutet av base-promptet.
        Om ingen kontext finns injiceras ett tydligt meddelande om det.
        """
        if not context.strip():
            context_block = "Ingen kontext tillhandahölls. Basera ditt svar enbart på den inskickade texten."
        else:
            context_block = context

        return f"""{base_prompt}

---
KONTEXT (hämtad via RAG):
{context_block}
---"""