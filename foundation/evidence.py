from typing import Protocol
from intelligence import classify


class EvidenceProvider(Protocol):
    def locate(self, page: str, allowed: set[str]) -> list[dict]: ...


class BaselineProvider:
    def locate(self, page: str, allowed: set[str]) -> list[dict]:
        _, signals = classify(page)
        return [{"kind": kind, "quote": signal["line"], "similarity": signal["similarity"]}
                for kind, signal in signals.items() if kind in allowed and signal["line"] in page]
