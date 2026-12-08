import unittest
try:
    import numpy as np
    import pandas as pd
except ImportError as exc:
    raise unittest.SkipTest(f"Solar inference tests require NumPy and pandas: {exc}")

from modules.solar_forecasting import (
    FEATURES,
    calculate_energy_from_power,
    load_model,
    predict_one_step,
    prepare_features,
)


def test_saved_model_loading_when_joblib_is_available():
    import tempfile
    from pathlib import Path
    try:
        import joblib
    except ImportError:
        return
    with tempfile.TemporaryDirectory() as directory:
        model_path = Path(directory) / "synthetic_model.joblib"
        joblib.dump(ConstantModel(), model_path)
        loaded = load_model(model_path)
        assert isinstance(loaded, ConstantModel)


class ConstantModel:
    def predict(self, frame):
        return np.full(len(frame), 123.0)


def feature_frame(rows=2):
    return pd.DataFrame({name: np.ones(rows) for name in reversed(FEATURES)})


class SolarForecastingTests(unittest.TestCase):
 def test_saved_model_loading(self):
    test_saved_model_loading_when_joblib_is_available()

 def test_feature_order_and_prediction(self):
    prepared = prepare_features(feature_frame())
    self.assertEqual(list(prepared.columns), FEATURES)
    result = predict_one_step(ConstantModel(), feature_frame())
    self.assertEqual(result["predictions_kw"], [123.0, 123.0])
    self.assertEqual(result["unit"], "kW")
    self.assertTrue(result["forecast_mode"].startswith("one-step-ahead"))


 def test_missing_features_and_non_finite_values_are_rejected(self):
    with self.assertRaisesRegex(ValueError, "Missing"):
        prepare_features(pd.DataFrame({FEATURES[0]: [1]}))
    frame = feature_frame(1)
    frame[FEATURES[0]] = np.nan
    with self.assertRaisesRegex(ValueError, "finite"):
        prepare_features(frame)


 def test_model_loading_reports_missing_artifact(self):
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        with self.assertRaises(FileNotFoundError):
            load_model(__import__('pathlib').Path(directory) / "not-present.pkl")


 def test_irregular_intervals_use_real_duration_and_exclude_large_gaps(self):
    times = pd.to_datetime([
        "2026-01-01 00:00", "2026-01-01 00:15", "2026-01-01 00:30",
        "2026-01-01 02:00",
    ])
    result = calculate_energy_from_power(times, [10, 10, 10, 10], max_gap="30min")
    self.assertAlmostEqual(result["energy_kwh"], 5.0)
    self.assertEqual(result["accepted_intervals"], 2)
    self.assertEqual(result["skipped_intervals"], 1)


 def test_energy_rejects_duplicate_and_negative_samples(self):
    t = pd.to_datetime(["2026-01-01 00:00", "2026-01-01 00:00"])
    with self.assertRaisesRegex(ValueError, "Duplicate"):
        calculate_energy_from_power(t, [1, 1])
    with self.assertRaisesRegex(ValueError, "non-negative"):
        calculate_energy_from_power(pd.date_range("2026-01-01", periods=2, freq="15min"), [1, -1])


if __name__ == "__main__":
    unittest.main()
