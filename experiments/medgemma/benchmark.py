"""Compare independent synthetic page labels, not real-world claim outcomes."""
from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter

from foundation.evidence import BaselineProvider

FIXTURES = Path(__file__).with_name("fixtures.json")
CHALLENGE_FIXTURES = Path(__file__).with_name("challenge_fixtures.json")


def load_fixtures(path=FIXTURES):
    rows = json.loads(Path(path).read_text())
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate fixture ID")
    for row in rows:
        assert set(row["expected"]) <= set(row["allowed"])
        assert all(quote in row["page"] for quote in row["expected"].values())
    return rows


def evaluate(provider, rows=None):
    """Count failed pages as misses for their positives, not as successful negatives.

    A true positive is an accepted kind with an exact source substring that
    overlaps its independently specified supporting line. A wrong quote counts
    as both a false positive and a missed positive. No scores imply coverage.
    """
    rows = load_fixtures() if rows is None else rows
    results = []
    tp = fp = fn = errors = 0
    for row in rows:
        start = perf_counter()
        expected = row["expected"]
        error = None
        try:
            candidates = provider.locate(row["page"], set(row["allowed"]))
            if not isinstance(candidates, list):
                raise ValueError("Expected list")
            valid = []
            for hit in candidates:
                kind, quote = hit["kind"], hit["quote"]
                if kind not in row["allowed"] or not quote.strip() or quote not in row["page"]:
                    raise ValueError("Ungrounded candidate")
                valid.append((kind, quote))
            matched = set()
            false = 0
            for kind, quote in valid:
                # Exact designated phrase must occur in the quote. A heading
                # alone does not count if the fixture expects a substantive line.
                if kind not in matched and kind in expected and expected[kind] in quote:
                    matched.add(kind)
                else:
                    false += 1
            page_tp, page_fp = len(matched), false
        except Exception as exc:
            # Do not persist exception content or any model prompt.
            error = type(exc).__name__
            errors += 1
            page_tp, page_fp = 0, 0
        page_fn = len(expected) - page_tp
        tp += page_tp
        fp += page_fp
        fn += page_fn
        results.append(dict(id=row["id"], tp=page_tp, fp=page_fp, fn=page_fn,
                            error=error, seconds=round(perf_counter()-start, 3)))
    ratio = lambda n, d: round(n/d, 4) if d else None
    return dict(pages=len(rows), failed_pages=errors, successful_pages=len(rows)-errors,
                tp=tp, fp=fp, fn=fn, precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn),
                results=results)


if __name__ == "__main__":
    from experiments.medgemma.cpu_challenger import CPUChallenger
    for name, dataset in (("smoke", FIXTURES), ("challenge", CHALLENGE_FIXTURES)):
        rows = load_fixtures(dataset)
        for label, provider in (("baseline", BaselineProvider()), ("cpu_challenger", CPUChallenger())):
            result = evaluate(provider, rows)
            print(json.dumps({"dataset": name, "provider": label, **result}, indent=2))
