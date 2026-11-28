import json
from typing import Any

from assistant.context.base import Context, ContextManager, ModelCall
from assistant.conversation import Conversation, Message

MAINTENANCE_PROMPT = """You maintain a short memory of a conversation between a user and an assistant.
You receive the current memory and the user's latest message. Decide how the memory must change.

Rules:
- Add a fact only if the message states a lasting instruction, preference, constraint, convention or personal fact that matters in later turns. Ignore ordinary questions and small talk.
- If the message changes or contradicts an existing fact, use "replace" with that fact's id and write the complete new fact.
- If the message cancels an existing fact, use "delete" with that fact's id.
- Write each fact as one short, self-contained sentence in English.
- If nothing needs to change, return an empty operations list.

Return only JSON."""

OPERATIONS_SCHEMA = {
    "type": "object",
    "properties": {
        "operations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "op": {"type": "string", "enum": ["add", "replace", "delete"]},
                    "id": {"type": "integer"},
                    "text": {"type": "string"},
                },
                "required": ["op"],
            },
        }
    },
    "required": ["operations"],
}


class ManagedContext(ContextManager):
    """Keep a short list of facts, plus the most recent turns.

    The memory is a list of facts ({"id": int, "text": str}). It is injected as
    one extra system message (id=None) right after the system prompt. The
    recent turns work exactly like RecentWindowContext. After each assistant
    turn, update() asks the model which facts to add, replace or delete.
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

    def update(self, conversation: Conversation) -> None:
        if self.model_call is None:
            return
        messages = conversation.messages
        if len(messages) < 3 or messages[-2].role != "user":
            return

        result = self.model_call(
            self._maintenance_messages(messages[-2].content),
            format=OPERATIONS_SCHEMA,
        )
        if result.done_reason == "length":
            raise ValueError("maintenance output was truncated")

        data = json.loads(result.text)
        if not isinstance(data, dict):
            raise ValueError("maintenance output is not a JSON object")
        self._apply_operations(data.get("operations", []))

    def _maintenance_messages(self, user_text: str) -> list[dict[str, str]]:
        if self._facts:
            memory = "\n".join(f"[{f['id']}] {f['text']}" for f in self._facts)
        else:
            memory = "(empty)"
        content = f"Current memory:\n{memory}\n\nLatest user message:\n{user_text}"
        return [
            {"role": "system", "content": MAINTENANCE_PROMPT},
            {"role": "user", "content": content},
        ]

    def _apply_operations(self, operations: list[Any]) -> None:
        for op in operations:
            if not isinstance(op, dict):
                continue
            kind = op.get("op")
            text = str(op.get("text") or "").strip()
            fact = self._find_fact(op.get("id"))
            if kind == "add" and text:
                self._facts.append({"id": self._next_fact_id, "text": text})
                self._next_fact_id += 1
            elif kind == "replace" and fact is not None and text:
                fact["text"] = text
            elif kind == "delete" and fact is not None:
                self._facts.remove(fact)

    def _find_fact(self, fact_id: Any) -> dict[str, Any] | None:
        for fact in self._facts:
            if fact["id"] == fact_id:
                return fact
        return None

    def _memory_message(self) -> Message | None:
        if not self._facts:
            return None
        lines = "\n".join(f"- {fact['text']}" for fact in self._facts)
        content = (
            "Facts established earlier in this conversation. "
            "Apply them when relevant:\n" + lines
        )
        return Message(id=None, role="system", content=content)
