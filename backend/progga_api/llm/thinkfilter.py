"""Removes ``<think>…</think>`` reasoning blocks from a streamed reply.

Some models (or Ollama templates) put their hidden reasoning into the normal content. A companion must never
read that aloud, so the stream is filtered incrementally; partial tags split across chunks are handled.
"""

from __future__ import annotations

OPEN = "<think>"
CLOSE = "</think>"


class ThinkFilter:
    def __init__(self) -> None:
        self._buf = ""
        self._inside = False

    def feed(self, delta: str) -> str:
        self._buf += delta
        out: list[str] = []
        while self._buf:
            tag = CLOSE if self._inside else OPEN
            idx = self._buf.find(tag)
            if idx >= 0:
                if not self._inside:
                    out.append(self._buf[:idx])
                self._buf = self._buf[idx + len(tag) :]
                self._inside = not self._inside
                continue
            # Keep a possible partial tag at the end for the next chunk.
            keep = _partial_suffix(self._buf, tag)
            ready = self._buf[: len(self._buf) - keep]
            if not self._inside:
                out.append(ready)
            self._buf = self._buf[len(self._buf) - keep :]
            break
        text = "".join(out)
        return text

    def flush(self) -> str:
        rest = "" if self._inside else self._buf
        self._buf = ""
        return rest


def _partial_suffix(text: str, tag: str) -> int:
    for n in range(min(len(tag) - 1, len(text)), 0, -1):
        if text.endswith(tag[:n]):
            return n
    return 0
