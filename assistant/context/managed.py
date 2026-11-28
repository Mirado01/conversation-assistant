from typing import Any

from assistant.context.base import Context, ContextManager, ModelCall
from assistant.conversation import Conversation, Message


class ManagedContext(ContextManager):
    """Keep a short list of facts, plus the most recent turns.

    The memory is a list of facts ({"id": int, "text": str}). It is injected as
    one extra system message (id=None) right after the system prompt. The
    recent turns work exactly like RecentWindowContext.
    """

    name = "managed"

    def __init__(self, model_call: ModelCall | None = None, recent_turns: int = 3):
        super().__init__(model_call=model_call, recent_turns=recent_turns)
        self._facts: list[dict[str, Any]] = []
        self._next_fact_id = 1

    def reset(self) -> None:
        self._facts = []
        self._next_fact_id = 1

    def state(self) -> dict[str, Any]:
        # Return copies so that callers can never modify the memory.
        return {"facts": [dict(fact) for fact in self._facts]}

    def build(self, conversation: Conversation) -> Context:
        messages = conversation.messages
        if len(messages) <= 1:
            return Context(messages=messages)

        system = messages[0]
        current = messages[-1]
        history = messages[1:-1]

        keep = self.recent_turns * 2
        recent = history[len(history) - keep:] if keep < len(history) else history

        result = [system]
        memory = self._memory_message()
        if memory is not None:
            result.append(memory)
        result.extend(recent)
        result.append(current)
        return Context(messages=result)

    def _memory_message(self) -> Message | None:
        if not self._facts:
            return None
        lines = "\n".join(f"- {fact['text']}" for fact in self._facts)
        content = (
            "Facts established earlier in this conversation. "
            "Apply them when relevant:\n" + lines
        )
        return Message(id=None, role="system", content=content)
