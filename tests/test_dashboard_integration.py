from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np

from components.solar import build_one_step_frame, load_solar_assets
from components.state import make_scenario_payload
from modules.database import get_scenario, save_scenario
from modules.solar_forecasting import prepare_features, predict_one_step
from scripts.train_solar_model import _read_and_preprocess


class DashboardIntegrationTests(unittest.TestCase):
    def test_restored_model_runs_on_real_held_out_feature_row(self):
        model, metadata, metrics, names = load_solar_assets()
        _, prepared = _read_and_preprocess(Path("data/raw"))
        x_test_row = prepared["x"].iloc[[prepared["split"]["split_index"]]].copy()
        self.assertNotIn("SOLAR_POWER_KW", x_test_row.columns)
        result = predict_one_step(model, x_test_row, names)
        self.assertEqual(result["feature_names"], names)
        self.assertEqual(metadata["feature_ordering"], names)
        self.assertTrue(np.isfinite(result["predictions_kw"][0]))
        self.assertEqual(type(result["predictions_kw"][0]), float)
        self.assertIn("xgboost", metrics)

    def test_one_step_feature_construction_uses_eight_observed_readings(self):
        from datetime import datetime
        readings = [100.0, 110.0, 120.0, 130.0, 140.0, 150.0, 160.0, 170.0]
        features = build_one_step_frame(datetime(2026, 11, 20, 12, 15), 25.0, 30.0, 0.45, readings)
        self.assertEqual(features.iloc[0]["POWER_LAG_1"], 170.0)
        self.assertEqual(features.iloc[0]["POWER_LAG_2"], 160.0)
        self.assertEqual(features.iloc[0]["POWER_LAG_4"], 140.0)
        self.assertEqual(features.iloc[0]["POWER_LAG_8"], 100.0)
        self.assertAlmostEqual(features.iloc[0]["POWER_ROLLING_MEAN"], 155.0)
        self.assertEqual(len(features.columns), 17)

    def test_feature_validation_rejects_missing_input(self):
        _, _, _, names = load_solar_assets()
        row = build_one_step_frame(__import__("datetime").datetime(2026, 11, 20), 25, 30, 0.3, [1] * 8)
        with self.assertRaisesRegex(ValueError, "Missing required model features"):
            prepare_features(row.drop(columns=[names[0]]), names)

    def test_session_scenario_payload_persists_native_solar_and_operational_values(self):
        state = {
            "scenario_name": "Integration scenario",
            "facility": {"facility_name": "Test plant", "sector": "Cement", "production_quantity": 3.0,
                         "production_unit": "tonne", "fuel_consumption": 2.0, "fuel_unit": "m3",
                         "electricity_kwh": 500.0, "renewable_generation_kwh": 25.0},
            "solar_result": {"prediction_kw": 42.5, "forecast_timestamp": "2026-11-20T12:00:00"},
            "emissions_result": {"scope_1_kg_co2e": 10.0, "scope_2_kg_co2e": 20.0,
                                 "total_emissions_kg_co2e": 30.0},
            "ccts_mapping": {"status": "ENTITY_NOT_FOUND"}, "ccts_result": None, "pat_result": None,
        }
        payload = make_scenario_payload(state)
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "scenario.sqlite"
            scenario_id = save_scenario(payload, db_path)
            saved = get_scenario(scenario_id, db_path)
            self.assertEqual(saved["predicted_solar_kw"], 42.5)
            self.assertEqual(saved["electricity_kwh"], 500.0)
            self.assertEqual(saved["total_emissions_kg_co2e"], 30.0)
            self.assertEqual(saved["metadata"]["facility_name"], "Test plant")


if __name__ == "__main__":
    unittest.main()
