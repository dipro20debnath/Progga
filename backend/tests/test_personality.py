from datetime import datetime

from progga_api.personality import GUARDRAILS, build_system_prompt, detect_language, select_memories
from progga_api.schemas import Profile


def test_prompt_uses_profile_names_and_guardrails() -> None:
    p = Profile(user_name="Mitu", companion_name="Nila", personality="girlfriend")
    prompt = build_system_prompt(p, now=datetime(2026, 1, 1, 9, 0))
    assert "Your name is Nila" in prompt
    assert "Call the user Mitu" in prompt
    assert GUARDRAILS in prompt
    assert "AI" in prompt


def test_no_memories_section_when_empty() -> None:
    prompt = build_system_prompt(Profile(user_name="A"))
    assert "Things you remember about" not in prompt


def test_memories_included() -> None:
    mems = [{"category": "preference", "content": "loves mango", "updated_at": "x"}]
    prompt = build_system_prompt(Profile(user_name="A"), mems)
    assert "loves mango" in prompt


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
