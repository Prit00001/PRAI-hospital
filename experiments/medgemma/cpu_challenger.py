"""An experimental, CPU-only comparator; never used by the live pipeline."""
from __future__ import annotations

import re

from foundation.evidence import BaselineProvider

# Curated aliases for existing historical practice categories, not coverage rules.
# Only full heading matches are accepted, not mentions within narrative.
ALIASES = {
    "Chemotherapy chart": (
        "chemotherapy chart", "chemotherapy administration chart",
        "chemotherapy administration record", "chemo chart", "systemic therapy chart",
    ),
    "Blood count": (
        "complete blood count", "complete blood count report",
        "complete blood count (cbc) report", "cbc", "cbc report", "full blood count",
        "haemogram", "hemogram",
    ),
    "Pathology or FNAC": (
        "histopathology report", "pathology report", "fnac report",
        "fine needle aspiration cytology report", "cytology report",
    ),
    "Dialysis chart": (
        "dialysis chart", "dialysis session record", "haemodialysis session log",
        "hemodialysis session log", "haemodialysis chart", "hemodialysis chart",
    ),
    "Liver function": ("liver function test", "liver function test report", "lft report"),
    "Renal function": ("renal function test", "renal function test report", "rft report"),
    "Random glucose": ("random blood sugar", "random blood glucose", "random glucose report"),
    "CT staging": ("ct staging report", "ct staging", "cect staging report"),
    "Transfusion slips": ("blood transfusion record", "transfusion slip", "transfusion slips"),
    "Drug barcode": ("drug barcode", "medicine barcode label"),
    "Investigation reports": ("investigation report", "investigation reports"),
    "Lens barcode": ("intraocular lens label", "iol sticker", "lens barcode"),
    "Discharge summary": ("discharge summary", "discharge report", "day-care discharge report"),
    "Procedure note": ("operative report", "operation note", "procedure note", "operative notes"),
}


def normalize_heading(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip().casefold().rstrip(":")).strip()


class CPUChallenger:
    """Adds conservative exact heading aliases to the unchanged baseline.

    Matching a heading is only a candidate for review and never proof that
    evidence is complete or authentic.
    """
    def locate(self, page: str, allowed: set[str]) -> list[dict]:
        candidates = BaselineProvider().locate(page, allowed)
        result = {hit["kind"]: hit for hit in candidates}
        for line in page.splitlines()[:80]:
            heading = normalize_heading(line)
            for kind in sorted(allowed & ALIASES.keys()):
                if kind not in result and heading in ALIASES[kind]:
                    result[kind] = {"kind": kind, "quote": line.strip()}
        return list(result.values())
