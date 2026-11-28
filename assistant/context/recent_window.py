from assistant.context.base import Context, ContextManager
from assistant.conversation import Conversation


class RecentWindowContext(ContextManager):
    """Return stored ``Message`` objects for the required window."""

    name = "recent_window"

    def build(self, conversation: Conversation) -> Context:
        messages = conversation.messages
        if len(messages) <= 1:
            return Context(messages=messages)

        system = messages[0]
        current = messages[-1]
        history = messages[1:-1]

        keep = self.recent_turns * 2
        recent = history[len(history) - keep:] if keep < len(history) else history

        return Context(messages=[system, *recent, current])
