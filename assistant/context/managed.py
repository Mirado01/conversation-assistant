import copy
import json
from typing import Any

from assistant.context.base import Context, ContextManager, ModelCall
from assistant.conversation import Conversation, Message

MAX_FACTS = 8
MAX_FACT_CHARS = 200

MAINTENANCE_PROMPT = """You maintain a short memory of a conversation between a user and an assistant.
You receive the current memory (each fact has an id in brackets) and the user's latest messages, oldest first. Decide how the memory must change.

Return JSON with three lists:
- "add": new facts to remember, each one a short self-contained sentence in English.
- "replace": existing facts that a message changes or contradicts, as {"id": <id of the existing fact>, "text": <the complete new fact>}.
- "delete": ids of existing facts that a message cancels.

Only store a standing instruction: something the user wants applied to ALL later answers, a notation or convention they define for the whole conversation, or a lasting fact about themselves. Test: would it still matter when answering a different, unrelated question later? If not, store nothing.
A question, a request for an explanation, a one-time request, or a format request for this single answer ("in one sentence...", "start by...") is NOT a standing instruction. Never rephrase the user's question as a fact, and never answer it yourself.
If a message changes or cancels a remembered fact, use "replace" or "delete" with its id. Never add a fact that is already in the memory.

Examples:
Memory: (empty)
Message: From now on, answer in French.
Output: {"add": ["Answer in French."], "replace": [], "delete": []}

Memory: (empty)
Message: In one sentence, what is a hash table?
Output: {"add": [], "replace": [], "delete": []}

Memory: (empty)
Message: Start by recalling what a prime number is.
Output: {"add": [], "replace": [], "delete": []}

Memory: [1] Answer in French.
Message: Actually, answer in English instead.
Output: {"add": [], "replace": [{"id": 1, "text": "Answer in English."}], "delete": []}

Memory: [1] Answer in English.
Message: Forget my instruction about the language.
Output: {"add": [], "replace": [], "delete": [1]}"""

OPERATIONS_SCHEMA = {
    "type": "object",
    "properties": {
        "add": {"type": "array", "items": {"type": "string"}},
        "replace": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "text": {"type": "string"},
                },
                "required": ["id", "text"],
            },
        },
        "delete": {"type": "array", "items": {"type": "integer"}},
    },
    "required": ["add", "replace", "delete"],
}


def _normalize(text: str) -> str:
    return " ".join(text.lower().split()).rstrip(".")


class ManagedContext(ContextManager):
    """Keep a bounded list of facts, plus the most recent turns.

    The memory is a list of at most ``max_facts`` facts of at most
    ``max_fact_chars`` characters ({"id": int, "text": str}). It is injected as
    one extra system message (id=None) right after the system prompt. The
    recent turns work exactly like RecentWindowContext.

    update() asks the model which facts to add, replace or delete, but only
    once every ``recent_turns`` turns, on all the user messages not yet
    processed: a message is always still inside the recent window when the
    memory takes it over. When the memory is full, new facts are rejected.
    state() exposes the facts, the limits, the size and a log of the last
    update, so that every decision can be explained.
    """

    name = "managed"

    def __init__(
        self,
        model_call: ModelCall | None = None,
        recent_turns: int = 3,
        max_facts: int = MAX_FACTS,
        max_fact_chars: int = MAX_FACT_CHARS,
    ):
        super().__init__(model_call=model_call, recent_turns=recent_turns)
        if max_facts < 1 or max_fact_chars < 1:
            raise ValueError("max_facts and max_fact_chars must be positive")
        self.max_facts = max_facts
        self.max_fact_chars = max_fact_chars
        self._clear()

    def _clear(self) -> None:
        self._facts: list[dict[str, Any]] = []
        self._next_fact_id = 1
        self._ignored = 0
        self._rejected = 0
        self._duplicates = 0
        self._last_processed_id = 0
        self._pending = 0
        self._last_update: dict[str, Any] = {}

    def reset(self) -> None:
        self._clear()

    def state(self) -> dict[str, Any]:
        # Return copies so that callers can never modify the memory.
        return {
            "facts": [dict(fact) for fact in self._facts],
            "limits": {
                "max_facts": self.max_facts,
                "max_fact_chars": self.max_fact_chars,
            },
            "size_chars": sum(len(fact["text"]) for fact in self._facts),
            "ignored_operations": self._ignored,
            "rejected_operations": self._rejected,
            "duplicates_skipped": self._duplicates,
            "pending_turns": self._pending,
            "last_update": copy.deepcopy(self._last_update),
        }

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
        unprocessed = [
            m for m in messages
            if m.role == "user" and (m.id or 0) > self._last_processed_id
        ]
        self._pending = len(unprocessed)
        if self._pending < max(1, self.recent_turns):
            return

        result = self.model_call(
            self._maintenance_messages([m.content for m in unprocessed]),
            format=OPERATIONS_SCHEMA,
        )
        if result.done_reason == "length":
            raise ValueError("maintenance output was truncated")

        data = json.loads(result.text)
        if not isinstance(data, dict):
            raise ValueError("maintenance output is not a JSON object")

        log = self._apply_operations(data)
        log["user_message_ids"] = [m.id for m in unprocessed]
        self._last_update = log

        # Only reached when the call succeeded: after a failure, the same
        # messages are retried at the next turn.
        self._last_processed_id = messages[-1].id or 0
        self._pending = 0

    def _maintenance_messages(self, user_texts: list[str]) -> list[dict[str, str]]:
        if self._facts:
            memory = "\n".join(f"[{f['id']}] {f['text']}" for f in self._facts)
        else:
            memory = "(empty)"
        numbered = "\n".join(f"{i}. {text}" for i, text in enumerate(user_texts, 1))
        content = (
            f"Current memory:\n{memory}\n"
            f"Memory: {len(self._facts)} of {self.max_facts} facts used. "
            "When it is full, replace or delete a fact instead of adding one.\n\n"
            f"Latest user messages:\n{numbered}"
        )
        return [
            {"role": "system", "content": MAINTENANCE_PROMPT},
            {"role": "user", "content": content},
        ]

    def _clean(self, text: Any) -> str:
        text = str(text or "").strip()
        return text[: self.max_fact_chars].rstrip()

    def _apply_operations(self, data: dict[str, Any]) -> dict[str, Any]:
        log: dict[str, Any] = {
            "added": [],
            "replaced": [],
            "deleted": [],
            "rejected": [],
            "duplicates": [],
        }

        for fact_id in data.get("delete") or []:
            fact = self._find_fact(fact_id)
            if fact is None:
                self._ignored += 1
            else:
                self._facts.remove(fact)
                log["deleted"].append(dict(fact))

        for item in data.get("replace") or []:
            if not isinstance(item, dict):
                self._ignored += 1
                continue
            fact = self._find_fact(item.get("id"))
            text = self._clean(item.get("text"))
            if fact is None or not text:
                self._ignored += 1
                continue
            log["replaced"].append(
                {"id": fact["id"], "old": fact["text"], "new": text}
            )
            fact["text"] = text

        for raw in data.get("add") or []:
            text = self._clean(raw)
            if not text:
                self._ignored += 1
            elif any(_normalize(f["text"]) == _normalize(text) for f in self._facts):
                self._duplicates += 1
                log["duplicates"].append(text)
            elif len(self._facts) >= self.max_facts:
                self._rejected += 1
                log["rejected"].append(text)
            else:
                self._facts.append({"id": self._next_fact_id, "text": text})
                self._next_fact_id += 1
                log["added"].append(text)

        return log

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