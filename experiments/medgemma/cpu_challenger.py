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
    "CA 19-9": ("ca 19-9 laboratory result", "ca 19-9 laboratory report"),
    "Pathology or FNAC": (
        "histopathology report", "pathology report", "fnac report",
        "fine needle aspiration cytology report", "cytology report",
        "fna cytology: specimen report", "fna cytology specimen report",
    ),
    "Dialysis chart": (
        "dialysis chart", "dialysis session record", "haemodialysis session log",
        "extracorporeal renal replacement session record",
        "extracorporeal renal replacement session log", "hemodialysis session log", "haemodialysis chart", "hemodialysis chart",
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


# Inventory entries and requested documents can look exactly like report headings.
_LIST_START = re.compile(
    r"(?:enclosure inventory(?: only)?(?: \(no reports enclosed\))?"
    r"|(?:required|requested) documents|documents (?:still )?(?:required|requested))"
)
_LIST_END = {"end of inventory", "end of checklist", "end of list",
             "attached reports", "attached documents", "enclosed reports"}


def evidence_text(page: str) -> str:
    """Mask list sections before both matchers; retain original line positions."""
    lines = []
    in_list = False
    for line in page.splitlines():
        heading = normalize_heading(line)
        if _LIST_START.fullmatch(heading):
            in_list = True
        elif in_list and heading in _LIST_END:
            in_list = False
            lines.append("")
            continue
        lines.append("" if in_list else line)
    return "\n".join(lines)


# Match an explicit document status at the start of a clause. Requiring a
# complete document name avoids treating "No discharge summary amendments
# attached" as a denial of the summary itself.
_ABSENT = re.compile(
    r"(?:no (?P<prefix>.+?) (?:attached|provided|included|available)"
    r"|(?P<suffix>.+?) (?:is |was )?(?:missing|not attached|not provided|not included))"
)


_SUPPLIED = re.compile(r"(?P<name>.+?) (?:is )?(?:now )?(?:attached|provided|included)")


def absent_kinds(page: str, allowed: set[str]) -> set[str]:
    names = {}
    for kind in allowed:
        for name in (kind.casefold(), *ALIASES.get(kind, ())):
            names[name] = kind
    absent = set()
    # Read declarations in order. A bare heading does not cancel a denial.
    # Keep question marks so a question cannot become an affirmative update.
    # A missing signature alone does not establish that the document is absent.
    page = re.sub(
        r"\bno signed (?=[^.!;\n]+ (?:attached|provided|included|available)"
        r"[.;]\s*(?:(?:draft|placeholder) (?:heading|title) only|heading only)\b)",
        "no ", page, flags=re.IGNORECASE,
    )
    for clause in re.split(r"[.!;\n\r]", page):
        clause = normalize_heading(clause)
        missing = _ABSENT.fullmatch(clause)
        if missing:
            name = missing.group("prefix") or missing.group("suffix")
            if name in names:
                absent.add(names[name])
            continue
        supplied = _SUPPLIED.fullmatch(clause)
        if supplied and supplied["name"] in names:
            absent.discard(names[supplied["name"]])
    return absent


class CPUChallenger:
    """Adds conservative exact heading aliases to the unchanged baseline.

    Matching a heading is only a candidate for review and never proof that
    evidence is complete or authentic.
    """
    def locate(self, page: str, allowed: set[str]) -> list[dict]:
        page = evidence_text(page)
        allowed = allowed - absent_kinds(page, allowed)
        candidates = BaselineProvider().locate(page, allowed)
        result = {hit["kind"]: hit for hit in candidates}
        for line in page.splitlines()[:80]:
            heading = normalize_heading(line)
            for kind in sorted(allowed & ALIASES.keys()):
                if kind not in result and heading in ALIASES[kind]:
                    result[kind] = {"kind": kind, "quote": line.strip()}
        return list(result.values())
