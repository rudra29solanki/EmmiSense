import sqlite3
import tempfile
import unittest
from pathlib import Path

from modules.database import (
    compare_scenarios,
    create_database,
    get_scenario,
    get_scenario_history,
    save_scenario,
)


class SyntheticNumpyScalar:
    """Test-only stand-in for a NumPy scalar's .item() conversion protocol."""
    def __init__(self, value):
        self.value = value

    def item(self):
        return self.value


class DatabaseTests(unittest.TestCase):
    def test_database_numeric_storage_and_retrieval(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "history.db"
            create_database(db)
            first_id = save_scenario({
                "scenario_name": "A", "predicted_solar_kwh": SyntheticNumpyScalar(12.5),
                "scope_1_kg_co2e": SyntheticNumpyScalar(10), "optional": None,
            }, db)
            second_id = save_scenario({
                "scenario_name": "B", "predicted_solar_kwh": 15.0,
            }, db)
            connection = sqlite3.connect(db)
            try:
                row = connection.execute(
                    "SELECT predicted_solar_kwh, typeof(predicted_solar_kwh) "
                    "FROM scenarios WHERE id=?", (first_id,),
                ).fetchone()
            finally:
                connection.close()
            self.assertEqual(row, (12.5, "real"))
            self.assertIsNone(get_scenario(first_id, db)["metadata"]["optional"])
            self.assertEqual(get_scenario_history(db)[0]["id"], second_id)
            comparison = compare_scenarios(first_id, second_id, db)
            self.assertEqual(comparison["second_minus_first"]["predicted_solar_kwh"], 2.5)

    def test_nan_is_stored_as_null(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "history.db"
            scenario_id = save_scenario({"avoided_tco2e": float("nan")}, db)
            self.assertIsNone(get_scenario(scenario_id, db)["avoided_tco2e"])

    def test_legacy_schema_is_extended_without_dropping_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "legacy.db"
            connection = sqlite3.connect(db)
            connection.execute("CREATE TABLE scenarios (id INTEGER PRIMARY KEY, created_at TEXT, predicted_solar_kwh REAL)")
            connection.execute("INSERT INTO scenarios (created_at, predicted_solar_kwh) VALUES (?, ?)",
                               ("2026-01-01T00:00:00+00:00", 9.0))
            connection.commit()
            connection.close()
            create_database(db)
            new_id = save_scenario({"predicted_solar_kwh": 11.0}, db)
            history = get_scenario_history(db)
            self.assertEqual(len(history), 2)
            self.assertTrue(any(item["predicted_solar_kwh"] == 9.0 for item in history))
            self.assertTrue(any(item["id"] == new_id for item in history))

    def test_regulatory_scenario_fields_and_comparisons(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "regulatory.db"
            first_id = save_scenario({
                "scenario_name": "A",
                "facility_id": "site-1",
                "sector": "Cement",
                "product": "Portland Pozzolana Cement",
                "production_quantity": 1000,
                "reporting_year": "2025-26",
                "ccts_mapping_status": "VERIFIED_MATCH",
                "facility_gei": 0.40,
                "ccts_target_gei": 0.444,
                "ccts_gei_difference": -0.044,
                "ccts_estimated_performance_gap_tco2e": 44,
                "pat_cycle": "I",
                "pat_sec": 650,
                "pat_baseline_sec": None,
                "pat_target_sec": None,
                "pat_sec_unit": "kcal/kg",
                "ccts_source_url": "https://example.gov/source.pdf",
            }, db)
            second_id = save_scenario({
                "scenario_name": "B",
                "facility_gei": 0.39,
                "ccts_target_gei": 0.444,
                "ccts_gei_difference": -0.054,
                "ccts_estimated_performance_gap_tco2e": 54,
                "pat_sec": 640,
                "pat_sec_unit": "kcal/kg",
            }, db)
            saved = get_scenario(first_id, db)
            self.assertEqual(saved["metadata"]["facility_id"], "site-1")
            self.assertEqual(saved["metadata"]["ccts_mapping_status"], "VERIFIED_MATCH")
            self.assertEqual(saved["metadata"]["pat_sec_unit"], "kcal/kg")
            compared = compare_scenarios(first_id, second_id, db)["second_minus_first"]
            self.assertAlmostEqual(compared["facility_gei"], -0.01)
            self.assertEqual(compared["ccts_estimated_performance_gap_tco2e"], 10)
            self.assertEqual(compared["pat_sec"], -10)

    def test_regulatory_comparison_with_different_units_is_suppressed(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "units.db"
            first_id = save_scenario({"pat_sec": 600, "pat_sec_unit": "kcal/kg"}, db)
            second_id = save_scenario({"pat_sec": 0.06, "pat_sec_unit": "toe/tonne"}, db)
            result = compare_scenarios(first_id, second_id, db)
            self.assertIsNone(result["second_minus_first"]["pat_sec"])


if __name__ == "__main__":
    unittest.main()
