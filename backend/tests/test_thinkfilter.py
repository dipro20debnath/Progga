from progga_api.llm.thinkfilter import ThinkFilter


def run(chunks: list[str]) -> str:
    f = ThinkFilter()
    return "".join(f.feed(c) for c in chunks) + f.flush()


def test_plain_text_passes_through() -> None:
    assert run(["Hello ", "there!"]) == "Hello there!"


def test_think_block_removed() -> None:
    assert run(["<think>secret plan</think>Hi love!"]) == "Hi love!"


def test_tags_split_across_chunks() -> None:
    assert run(["<thi", "nk>reason", "ing...</th", "ink>", "Hello", "!"]) == "Hello!"


def test_partial_open_tag_lookalike_is_kept() -> None:
    assert run(["a <thin", "g> b"]) == "a <thing> b"


def test_unclosed_think_is_dropped() -> None:
    assert run(["Hi", "<think>never closed"]) == "Hi"
