import json
from types import SimpleNamespace

import pytest

from assistant.context import FullHistoryContext, ManagedContext, RecentWindowContext
from assistant.conversation import Conversation


def make_conversation(turns):
    """System message, ``turns`` complete turns, then a pending user message."""
    c = Conversation("system")
    for i in range(turns):
        c.add_user(f"q{i}")
        c.add_assistant(f"a{i}")
    c.add_user("final")
    return c


def ids(context):
    return [m.id for m in context.messages]


def fake_model(add=(), replace=(), delete=(), done_reason="stop", calls=None):
    payload = json.dumps(
        {"add": list(add), "replace": list(replace), "delete": list(delete)}
    )

    def call(messages, **kwargs):
        if calls is not None:
            calls.append(messages)
        return SimpleNamespace(text=payload, done_reason=done_reason)

    return call


def new_managed(model, recent_turns=1):
    return ManagedContext(model_call=model, recent_turns=recent_turns), Conversation("system")


def play_turn(manager, conversation, user="u", assistant="ANSWER"):
    conversation.add_user(user)
    conversation.add_assistant(assistant)
    manager.update(conversation)


def fact_texts(manager):
    return [fact["text"] for fact in manager.state()["facts"]]


# --- Full History -----------------------------------------------------------

def test_full_history_keeps_every_message_in_order():
    c = make_conversation(4)
    assert ids(FullHistoryContext().build(c)) == list(range(10))


# --- Recent Window ----------------------------------------------------------

@pytest.mark.parametrize(
    "recent_turns, expected",
    [
        (0, [0, 11]),
        (1, [0, 9, 10, 11]),
        (2, [0, 7, 8, 9, 10, 11]),
        (10, list(range(12))),
    ],
)
def test_recent_window_sizes(recent_turns, expected):
    c = make_conversation(5)
    assert ids(RecentWindowContext(recent_turns=recent_turns).build(c)) == expected


def test_recent_window_with_only_the_system_message():
    assert ids(RecentWindowContext().build(Conversation("system"))) == [0]


def test_recent_window_first_user_message():
    c = make_conversation(0)
    assert ids(RecentWindowContext(recent_turns=2).build(c)) == [0, 1]


# --- Managed Context: build, state, reset -----------------------------------

def test_managed_without_memory_behaves_like_recent_window():
    c = make_conversation(5)
    assert ids(ManagedContext(recent_turns=2).build(c)) == [0, 7, 8, 9, 10, 11]


def test_managed_memory_is_an_extra_system_message_without_id():
    m, c = new_managed(fake_model(add=["The loss function is denoted E."]))
    play_turn(m, c)
    for i in range(4):
        c.add_user(f"q{i}")
        c.add_assistant(f"a{i}")
    c.add_user("final")

    context = m.build(c)

    assert ids(context) == [0, None, 9, 10, 11]
    assert context.messages[1].role == "system"
    assert "The loss function is denoted E." in context.messages[1].content


def test_state_returns_copies_and_is_json_serializable():
    m, c = new_managed(fake_model(add=["fact A"]))
    play_turn(m, c)

    snapshot = m.state()
    json.dumps(snapshot)
    snapshot["facts"].clear()
    snapshot["facts"].append({"id": 99, "text": "x"})

    assert fact_texts(m) == ["fact A"]


def test_reset_clears_everything():
    m, c = new_managed(fake_model(add=["A"], delete=[99]))
    play_turn(m, c)
    assert m.state()["facts"] and m.state()["ignored_operations"] == 1

    m.reset()

    state = m.state()
    assert state["facts"] == []
    assert state["ignored_operations"] == 0
    assert state["pending_turns"] == 0
    assert state["last_update"] == {}


def test_reset_allows_a_fresh_conversation_to_be_processed():
    m, c = new_managed(fake_model(add=["fact A"]))
    play_turn(m, c)
    m.reset()

    m.model_call = fake_model(add=["fact B"])
    play_turn(m, Conversation("system"))

    assert m.state()["facts"] == [{"id": 1, "text": "fact B"}]


# --- Managed Context: memory operations -------------------------------------

def test_replace_and_delete_use_fact_ids():
    m, c = new_managed(fake_model(add=["old"]))
    play_turn(m, c)

    m.model_call = fake_model(replace=[{"id": 1, "text": "new"}])
    play_turn(m, c)
    assert m.state()["facts"] == [{"id": 1, "text": "new"}]

    m.model_call = fake_model(delete=[1])
    play_turn(m, c)
    assert m.state()["facts"] == []


def test_invalid_operations_are_ignored_and_counted():
    m, c = new_managed(
        fake_model(add=[""], replace=[{"id": 99, "text": "x"}], delete=[42])
    )
    play_turn(m, c)

    assert m.state()["facts"] == []
    assert m.state()["ignored_operations"] == 3


def test_invalid_json_propagates_and_keeps_memory():
    m, c = new_managed(fake_model(add=["fact A"]))
    play_turn(m, c)

    m.model_call = lambda messages, **kwargs: SimpleNamespace(
        text="not json", done_reason="stop"
    )
    with pytest.raises(json.JSONDecodeError):
        play_turn(m, c)

    assert fact_texts(m) == ["fact A"]


def test_truncated_maintenance_output_raises():
    m, c = new_managed(fake_model(add=["x"], done_reason="length"))

    with pytest.raises(ValueError):
        play_turn(m, c)

    assert m.state()["facts"] == []


def test_update_without_model_call_does_nothing():
    m, c = new_managed(None)
    play_turn(m, c)
    assert m.state()["facts"] == []


# --- Managed Context: when maintenance runs ---------------------------------

def test_maintenance_runs_every_recent_turns_turns_on_user_messages_only():
    calls = []
    m, c = new_managed(fake_model(calls=calls), recent_turns=3)

    for i in range(1, 8):
        play_turn(m, c, user=f"q{i}")

    assert len(calls) == 2
    assert "1. q1\n2. q2\n3. q3" in calls[0][-1]["content"]
    assert "1. q4\n2. q5\n3. q6" in calls[1][-1]["content"]
    assert "ANSWER" not in calls[0][-1]["content"]
    assert m.state()["pending_turns"] == 1


def test_failed_maintenance_is_retried_with_all_pending_messages():
    calls = []
    failures = {"left": 1}

    def flaky(messages, **kwargs):
        if failures["left"]:
            failures["left"] -= 1
            raise RuntimeError("down")
        return fake_model(calls=calls)(messages, **kwargs)

    m, c = new_managed(flaky, recent_turns=3)
    play_turn(m, c, user="q1")
    play_turn(m, c, user="q2")
    with pytest.raises(RuntimeError):
        play_turn(m, c, user="q3")
    assert m.state()["pending_turns"] == 3

    play_turn(m, c, user="q4")

    content = calls[0][-1]["content"]
    assert "1. q1" in content and "4. q4" in content
    assert m.state()["pending_turns"] == 0


def test_zero_recent_turns_still_updates_every_turn():
    calls = []
    m, c = new_managed(fake_model(calls=calls), recent_turns=0)

    for _ in range(3):
        play_turn(m, c)

    assert len(calls) == 3


# --- Managed Context: bounded and explainable state --------------------------

def test_exact_duplicate_facts_are_skipped():
    m, c = new_managed(fake_model(add=["Answer in French."]))
    play_turn(m, c)

    m.model_call = fake_model(add=["answer in french"])
    play_turn(m, c)

    assert fact_texts(m) == ["Answer in French."]
    assert m.state()["duplicates_skipped"] == 1


def test_replace_plus_add_of_the_same_fact_leaves_a_single_fact():
    m, c = new_managed(fake_model(add=["old"]))
    play_turn(m, c)

    m.model_call = fake_model(replace=[{"id": 1, "text": "new"}], add=["new"])
    play_turn(m, c)

    assert fact_texts(m) == ["new"]


def test_memory_is_bounded_by_the_number_of_facts():
    m = ManagedContext(
        model_call=fake_model(add=["a", "b", "c", "d"]), recent_turns=1, max_facts=3
    )
    play_turn(m, Conversation("system"))

    assert fact_texts(m) == ["a", "b", "c"]
    assert m.state()["rejected_operations"] == 1
    assert m.state()["last_update"]["rejected"] == ["d"]


def test_fact_length_is_bounded():
    m = ManagedContext(
        model_call=fake_model(add=["x" * 50]), recent_turns=1, max_fact_chars=10
    )
    play_turn(m, Conversation("system"))

    assert fact_texts(m) == ["x" * 10]
    assert m.state()["size_chars"] == 10


def test_last_update_explains_the_decisions():
    m, c = new_managed(fake_model(add=["old"]))
    play_turn(m, c)

    m.model_call = fake_model(
        replace=[{"id": 1, "text": "new"}], add=["other"], delete=[99]
    )
    play_turn(m, c)

    update = m.state()["last_update"]
    assert update["replaced"] == [{"id": 1, "old": "old", "new": "new"}]
    assert update["added"] == ["other"]
    assert update["user_message_ids"] == [3]
    assert m.state()["ignored_operations"] == 1
