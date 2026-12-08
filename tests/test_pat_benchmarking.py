import json
import tempfile
import unittest
from pathlib import Path

from modules.pat_benchmarking import calculate_pat_benchmark


REGISTRY = Path(__file__).resolve().parents[1] / "data" / "benchmarks" / "bee_pat_benchmarks.json"
DC = "PPC Plant 1 (anonymized BEE table row; identity unavailable)"


def calc(**overrides):
    values = {
        "sector": "Cement",
        "subsector": "Portland Pozzolana Cement (PPC)",
        "designated_consumer": DC,
        "energy_consumption": 60000,
        "annual_production": 100,
        "reporting_year": "2014-15",
        "energy_unit": "kcal",
        "production_unit": "kg",
        "pat_cycle": "I",
    }
    values.update(overrides)
    return calculate_pat_benchmark(**values)


def with_registry(mutator):
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    mutator(data["records"][0])
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "pat.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return calc(registry_path=path)


class PATBenchmarkTests(unittest.TestCase):
    def test_valid_sec_calculation_without_inferred_entity_target(self):
        result = calc(designated_consumer="Unlisted Cement Facility")
        self.assertEqual(result["facility_sec"], 600)
        self.assertEqual(result["sec_unit"], "kcal/kg")
        self.assertEqual(result["benchmark_status"], "TARGET_UNAVAILABLE")

    def test_zero_production_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            calc(annual_production=0)

    def test_negative_energy_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            calc(energy_consumption=-1)

    def test_missing_baseline_reported(self):
        result = with_registry(lambda row: row.update(baseline_sec=None))
        self.assertEqual(result["benchmark_status"], "BASELINE_UNAVAILABLE")

    def test_missing_target_reported(self):
        result = with_registry(lambda row: row.update(target_sec=None))
        self.assertEqual(result["benchmark_status"], "TARGET_UNAVAILABLE")

    def test_wrong_pat_cycle_reported(self):
        self.assertEqual(calc(pat_cycle="II")["benchmark_status"], "PAT_CYCLE_UNAVAILABLE")

    def test_unit_mismatch_rejected(self):
        result = calc(energy_unit="GJ")
        self.assertEqual(result["benchmark_status"], "UNIT_MISMATCH")

    def test_unsupported_sector_reported(self):
        self.assertEqual(calc(sector="Glass")["benchmark_status"], "UNSUPPORTED_SECTOR")

    def test_missing_official_source_rejected(self):
        result = with_registry(lambda row: row.update(source_url=None, verification_status="unverified"))
        self.assertEqual(result["benchmark_status"], "SOURCE_UNVERIFIED")

    def test_anonymized_historical_row_is_not_applied_to_facility(self):
        result = calc()
        self.assertEqual(result["benchmark_status"], "HISTORICAL_CONTEXT_ONLY")
        self.assertIsNone(result["baseline_sec"])
        self.assertIsNone(result["target_sec"])

    def test_no_dc_name_means_no_inferred_sector_target(self):
        result = calc(designated_consumer=None)
        self.assertEqual(result["benchmark_status"], "TARGET_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
