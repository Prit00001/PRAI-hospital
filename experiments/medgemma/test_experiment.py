import json
import unittest

from experiments.medgemma.medgemma_provider import EvidenceError, MedGemmaProvider, validate_response
from experiments.medgemma.benchmark import evaluate, load_fixtures
from foundation.evidence import BaselineProvider


class CandidateTests(unittest.TestCase):
    def test_exact_quote(self):
        page = "Fictional\nChemotherapy chart"
        raw = json.dumps([{"kind": "Chemotherapy chart", "quote": "Chemotherapy chart"}])
        self.assertEqual(MedGemmaProvider(lambda _: raw).locate(page, {"Chemotherapy chart"}),
                         [{"kind": "Chemotherapy chart", "quote": "Chemotherapy chart"}])

    def test_bad_shapes_and_fabricated_quotes(self):
        for raw in ["not JSON", "{}", '[{"kind":"other","quote":"x"}]',
                    '[{"kind":"A","quote":"fabricated"}]', '[{"kind":"A","quote":" "}]',
                    '[{"kind":"A","quote":"x","decision":"approve"}]',
                    '[{"kind":"A","quote":"x"},{"kind":"A","quote":"x"}]']:
            with self.subTest(raw=raw), self.assertRaises(EvidenceError):
                validate_response(raw, "x", {"A"})

    def test_blank_skips_model(self):
        def unexpected(_):
            raise AssertionError("model should not run")
        self.assertEqual(MedGemmaProvider(unexpected).locate(" ", {"A"}), [])
        self.assertEqual(MedGemmaProvider(unexpected).locate("x", set()), [])

    def test_oversize_page(self):
        with self.assertRaises(EvidenceError):
            MedGemmaProvider(lambda _: "[]").locate("x"*25001, {"A"})

    def test_benchmark_failed_page_counts_as_miss(self):
        row = {"id":"one", "page":"x", "allowed":["A"], "expected":{"A":"x"}}
        result = evaluate(MedGemmaProvider(lambda _: "bad"), [row])
        self.assertEqual((result["failed_pages"], result["fn"]), (1, 1))

    def test_valid_but_wrong_quote(self):
        row = {"id":"one", "page":"heading\nactual evidence", "allowed":["A"],
               "expected":{"A":"actual evidence"}}
        provider = MedGemmaProvider(lambda _: '[{"kind":"A","quote":"heading"}]')
        result = evaluate(provider, [row])
        self.assertEqual((result["tp"], result["fp"], result["fn"]), (0, 1, 1))

    def test_baseline_and_fixtures(self):
        rows = load_fixtures()
        result = evaluate(BaselineProvider(), rows)
        self.assertEqual(result["pages"], len(rows))
        self.assertEqual(result["failed_pages"], 0)

if __name__ == "__main__":
    unittest.main()
