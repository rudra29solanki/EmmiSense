import hashlib
import json
import unittest
from pathlib import Path

from modules.regulatory_plots import plot_ccts_gei, plot_pat_sec


ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class RegulatoryDataTests(unittest.TestCase):
    def test_archived_ccts_source_files_match_register_checksums(self):
        register = load("data/regulatory_sources/ccts/source_register.json")
        for item in register["documents"]:
            path = ROOT / "data" / "regulatory_sources" / "ccts" / item["local_archived_filename"]
            self.assertTrue(path.is_file(), item["local_archived_filename"])
            self.assertTrue(path.read_bytes().startswith(b"%PDF"), item["local_archived_filename"])
            digest = hashlib.sha256(path.read_bytes()).hexdigest().upper()
            self.assertEqual(digest, item["sha256"].upper())

    def test_gsr_794_primary_source_is_verified_and_effective(self):
        register = load("data/regulatory_sources/ccts/source_register.json")
        item = next(doc for doc in register["documents"] if doc["gazette_number"] == "G.S.R. 794(E)")
        self.assertEqual(item["verification_status"], "verified_final_primary_egazette_pdf")
        self.assertEqual(item["notification_date"], "2026-09-07")
        self.assertEqual(item["publication_date"], "2026-09-21")
        self.assertEqual(set(item["applicable_sectors"]), {"Petroleum Refinery", "Textile"})

    def test_draft_iron_and_steel_is_not_a_computable_target(self):
        targets = load("data/benchmarks/ccts_targets.json")["records"]
        self.assertFalse(any(r["notification_number"] == "G.S.R. 517(E)" for r in targets))
        self.assertTrue(all(r["verification_status"] == "officially_notified_verified" for r in targets))

    def test_only_complete_entity_specific_cement_records_are_loaded(self):
        targets = load("data/benchmarks/ccts_targets.json")
        self.assertEqual(targets["registry_status"], "verified_partial_entity_specific_extract")
        cement = [r for r in targets["records"] if r["sector"] == "Cement"]
        self.assertEqual(len(cement), 4)
        self.assertEqual({r["entity_registration_identifier"] for r in cement},
                         {"CMTOE001KA", "CMTOE002KA"})
        self.assertEqual({r["compliance_year"] for r in cement}, {"2025-26", "2026-27"})
        self.assertTrue(all(r["source_document"] == "GSR_739_E_2025-10-08.pdf" for r in cement))

    def test_final_targets_extended_to_verified_sectors_only(self):
        rows = load("data/benchmarks/ccts_targets.json")["records"]
        self.assertTrue({"Aluminium", "Cement", "Chlor-Alkali", "Pulp and Paper",
                         "Petrochemicals", "Petroleum Refinery", "Textile"}.issubset(
                             {row["sector"] for row in rows}
                         ))
        self.assertFalse(any(row["sector"] == "Iron and Steel" for row in rows))
        refinery = [row for row in rows if row["sector"] == "Petroleum Refinery"]
        textile = [row for row in rows if row["sector"] == "Textile"]
        self.assertTrue(refinery and textile)
        self.assertTrue(all(row["notification_number"] == "G.S.R. 794(E)" for row in refinery + textile))

    def test_pat_anonymous_source_row_cannot_map_to_live_facility(self):
        pat = load("data/benchmarks/bee_pat_benchmarks.json")["records"]
        self.assertEqual(len(pat), 1)
        self.assertFalse(pat[0]["mapping_eligible"])
        self.assertIsNone(pat[0]["actual_sec"])
        self.assertEqual(pat[0]["sec_unit"], "kcal/kg")

    def test_charts_are_suppressed_without_source_backed_benchmark(self):
        self.assertIsNone(plot_ccts_gei({"facility_gei": 1.0, "applicable_target_gei": None}))
        self.assertIsNone(plot_pat_sec({
            "benchmark_status": "HISTORICAL_CONTEXT_ONLY",
            "facility_sec": 600,
            "baseline_sec": None,
            "target_sec": None,
        }))


if __name__ == "__main__":
    unittest.main()
