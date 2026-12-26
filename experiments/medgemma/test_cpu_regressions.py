import unittest

from experiments.medgemma.benchmark import CHALLENGE_FIXTURES, evaluate, load_fixtures
from experiments.medgemma.cpu_challenger import CPUChallenger


class CPURegressionTests(unittest.TestCase):
    def test_original_pages(self):
        for rows, positives in [(load_fixtures(), 10), (load_fixtures(CHALLENGE_FIXTURES), 18)]:
            with self.subTest(pages=len(rows)):
                result = evaluate(CPUChallenger(), rows)
                self.assertEqual((result["tp"], result["fp"], result["fn"],
                                  result["failed_pages"]), (positives, 0, 0, 0))

    def test_fresh_synthetic_pages(self):
        cases = [
            ("CA 19-9 laboratory report:", {"CA 19-9": "CA 19-9 laboratory report:"}),
            ("FNA cytology specimen report", {"Pathology or FNAC": "FNA cytology specimen report"}),
            ("Extracorporeal renal replacement session log",
             {"Dialysis chart": "Extracorporeal renal replacement session log"}),
            ("Please send the CA 19-9 laboratory report.", {}),
            ("Discharge summary\nDischarge summary is missing; requested today.\nFull blood count",
             {"Blood count": "Full blood count"}),
            ("No discharge report provided.\nDischarge summary", {}),
            ("Discharge summary\nNo discharge summary amendments attached.",
             {"Discharge summary": "Discharge summary"}),
            ("Dialysis chart\nNo dialysis chart attached.\nFNA cytology specimen report",
             {"Pathology or FNAC": "FNA cytology specimen report"}),
        ]
        allowed = {"CA 19-9", "Pathology or FNAC", "Dialysis chart", "Blood count", "Discharge summary"}
        for page, expected in cases:
            with self.subTest(page=page):
                hits = CPUChallenger().locate(page, allowed)
                self.assertEqual({hit["kind"]: hit["quote"] for hit in hits}, expected)

    def test_document_status_in_page_order(self):
        heading = "Discharge summary"
        allowed = {heading, "Blood count"}
        cases = [
            ("Discharge summary\nNo discharge summary attached. Please send it.", {}),
            ("No discharge summary attached.\nDischarge summary\nDischarge summary now attached.",
             {heading: heading}),
            ("Discharge summary\nDischarge summary now attached. Discharge summary is missing.", {}),
            ("Discharge summary\nNo discharge summary attached. CBC report now attached.\nFull blood count",
             {"Blood count": "Full blood count"}),
            ("Discharge summary\nNo discharge summary attached. Is discharge summary now attached?", {}),
        ]
        for page, expected in cases:
            with self.subTest(page=page):
                hits = CPUChallenger().locate(page, allowed)
                self.assertEqual({hit["kind"]: hit["quote"] for hit in hits}, expected)
