import unittest
from pathlib import Path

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

    def test_pr5_packets(self):
        for row in load_fixtures(Path(__file__).with_name("cpu_holdout_v1.json")):
            with self.subTest(page=row["id"]):
                hits = CPUChallenger().locate(row["page"], set(row["allowed"]))
                self.assertEqual({h["kind"]: h["quote"] for h in hits}, row["expected"])

    def test_checklist_boundaries_and_signed_copy(self):
        cases = [
            ("Dialysis chart\nNo signed dialysis chart included; placeholder title only.", {}),
            ("REQUIRED DOCUMENTS:\n- Discharge summary\n\n2) Dialysis chart", {}),
            ("Documents requested:\n1. Discharge summary\nAttached reports:\nFull blood count",
             {"Blood count": "Full blood count"}),
            ("Full blood count\nEnclosure inventory:\nDialysis chart",
             {"Blood count": "Full blood count"}),
            ("Documents still required:\nCBC report\nEnd of checklist\nCBC report",
             {"Blood count": "CBC report"}),
            ("Discharge summary\nNo signed discharge summary provided. Draft heading only.\nFull blood count",
             {"Blood count": "Full blood count"}),
            ("Discharge summary\nNo signed discharge summary attached. Unsigned report enclosed.",
             {"Discharge summary": "Discharge summary"}),
            ("Enclosure inventory:\nDischarge summary\n\nFull blood count", {}),
            ("Documents still required:\nDialysis chart\nAttached documents:\nDialysis chart",
             {"Dialysis chart": "Dialysis chart"}),
        ]
        allowed = {"Dialysis chart", "Discharge summary", "Blood count"}
        for page, expected in cases:
            with self.subTest(page=page):
                hits = CPUChallenger().locate(page, allowed)
                self.assertEqual({h["kind"]: h["quote"] for h in hits}, expected)
