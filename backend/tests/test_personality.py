from datetime import datetime

from progga_api.personality import (
    GUARDRAILS,
    build_messages,
    build_system_prompt,
    detect_language,
    select_memories,
    turn_note,
    window_history,
)
from progga_api.schemas import Profile


def test_prompt_uses_profile_names_and_guardrails() -> None:
    p = Profile(user_name="Mitu", companion_name="Nila", personality="girlfriend")
    prompt = build_system_prompt(p)
    assert "Your name is Nila" in prompt
    assert "Call the user Mitu" in prompt
    assert GUARDRAILS in prompt
    assert "AI" in prompt


def test_note_without_memories_has_only_the_time() -> None:
    note = turn_note(Profile(user_name="A"), now=datetime(2026, 1, 1, 9, 5))
    assert "09:05" in note and "memories" not in note


def test_memories_and_time_go_in_the_note_not_the_system_prompt() -> None:
    mems = [{"category": "preference", "content": "loves mango", "updated_at": "x"}]
    p = Profile(user_name="A")
    msgs = build_messages(p, [], "hi", mems, now=datetime(2026, 1, 1, 9, 0))
    assert msgs[0] == {"role": "system", "content": build_system_prompt(p)}
    assert "loves mango" not in msgs[0]["content"] and "09:00" not in msgs[0]["content"]
    assert msgs[-1]["content"].startswith("hi\n\n[Note:") and "loves mango" in msgs[-1]["content"]


def test_note_tells_the_reply_language_in_auto_mode() -> None:
    p = Profile(user_name="A", language="auto")
    assert "reply in Bangla." in turn_note(p, message="তুমি কেমন আছো?")
    assert "reply in English" in turn_note(p, message="Thanks, that helps.")
    assert "reply in" not in turn_note(Profile(user_name="A", language="bn"), message="Thanks")


def test_system_prompt_is_stable_over_time() -> None:
    p = Profile(user_name="A", personality="girlfriend")
    a = build_messages(p, [], "x", now=datetime(2026, 1, 1, 9, 0))[0]
    b = build_messages(p, [], "y", now=datetime(2026, 6, 1, 23, 59))[0]
    assert a == b


def test_history_window_drops_old_messages_in_blocks() -> None:
    hist = [{"role": "user", "content": str(i)} for i in range(35)]
    assert window_history(hist[:20]) == hist[:20]
    # 21..30 messages -> all start at message 10 (prefix stays identical for 10 turns)
    starts = {window_history(hist[:n])[0]["content"] for n in range(21, 31)}
    assert starts == {"10"}
    assert window_history(hist[:31])[0]["content"] == "20"
    assert all(10 <= len(window_history(hist[:n])) <= 20 for n in range(21, 36))


def test_custom_personality_falls_back_when_blank() -> None:
    p = Profile(user_name="A", personality="custom", custom_personality="   ")
    assert "best friend" in build_system_prompt(p)


def test_names_are_normalised() -> None:
    assert Profile(user_name="  Rafi   Ahmed ").user_name == "Rafi Ahmed"


def test_detect_language() -> None:
    assert detect_language("তুমি কেমন আছো?") == "bn"
    assert detect_language("How are you?") == "en"
    assert detect_language("123 !!") == "en"


def test_select_memories_prefers_overlap() -> None:
    mems = [
        {"category": "fact", "content": "exam on Monday", "updated_at": "1"},
        {"category": "fact", "content": "favourite colour is blue", "updated_at": "2"},
    ]
    assert select_memories(mems, "when is my exam?", limit=1)[0]["content"] == "exam on Monday"
