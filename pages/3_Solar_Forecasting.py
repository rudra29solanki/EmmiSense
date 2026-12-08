from __future__ import annotations

from datetime import date, datetime, time, timedelta

import streamlit as st

from components.solar import (build_one_step_frame, forecast_one_step, load_evaluation_plot,
                              load_solar_assets, local_shap_contributions)
from components.state import initialize
from components.ui import page_header

initialize(st)
page_header(st, "Solar forecasting", "One-step-ahead XGBoost inference requires weather and eight recent observed AC-power readings.", "ANALYTICS · RENEWABLES")
try:
    model, metadata, metrics, feature_names = load_solar_assets()
except (OSError, ValueError, ImportError) as exc:
    st.error(f"Solar model unavailable: {exc}")
    st.stop()

st.markdown(f"**Model:** `{metadata['model_type']}` · **Target:** `{metadata['target_variable']}` ({metadata['target_unit']}) · **Dataset:** `{metadata['dataset_identifier']}`")
st.caption("User-input one-step forecast only; no live telemetry connection and no recursive multi-step forecasting.")
current_metrics = metrics["xgboost"]
linear_metrics = metrics["linear_regression_baseline"]
kpis = st.columns(3)
kpis[0].metric("Held-out MAE", f"{current_metrics['mae_kw']:.2f} kW")
kpis[1].metric("Held-out RMSE", f"{current_metrics['rmse_kw']:.2f} kW")
kpis[2].metric("Held-out R²", f"{current_metrics['r2']:.5f}")
with st.expander("Training and historical context"):
    st.write(f"Training date (UTC): {metadata['training_date_utc']}")
    st.write(f"Chronological split: {metadata['train_test_split']['train_samples']:,} training rows / {metadata['train_test_split']['test_samples']:,} test rows")
    st.write(f"Linear Regression baseline: MAE {linear_metrics['mae_kw']:.2f} kW · RMSE {linear_metrics['rmse_kw']:.2f} kW · R² {linear_metrics['r2']:.5f}")
    st.info("Previously reported historical XGBoost metrics were MAE 309.97 kW, RMSE 588.74 kW, R² 0.9946. This run recorded MAE 295.15 kW, RMSE 570.88 kW, R² 0.99488; historical values remain unchanged.")

st.subheader("One-step forecast")
st.info("Enter weather values for the forecast timestamp and the eight most recent measured AC-power observations in chronological order, each 15 minutes apart. The latest reading becomes POWER_LAG_1. Weather units must match the source model input conventions; the original dataset does not declare them.")
with st.form("solar_one_step"):
    left, right = st.columns(2)
    with left:
        forecast_date = st.date_input("Forecast date", value=date.today())
        forecast_time = st.time_input("Forecast time", value=time(12, 0))
        ambient = st.number_input("Ambient temperature input (source unit unspecified)", value=None, placeholder="Enter observed/forecast value")
        module_temp = st.number_input("Module temperature input (source unit unspecified)", value=None, placeholder="Enter observed/forecast value")
        irradiation = st.number_input("Irradiation input (source unit unspecified)", min_value=0.0, value=None, placeholder="Enter observed/forecast value")
    with right:
        latest_date = st.date_input("Timestamp of most recent measured power reading", value=date.today())
        latest_time = st.time_input("Time of most recent measured power reading", value=time(11, 45))
        power_inputs = []
        for offset in range(8, 0, -1):
            power_inputs.append(st.number_input(f"Observed AC power {offset} samples before forecast (kW)", min_value=0.0, value=None, placeholder="Enter measured kW", key=f"solar_power_lag_input_{offset}"))
        cadence_confirmed = st.checkbox("These are eight consecutive 15-minute measured observations, with no missing intervals")
    submitted = st.form_submit_button("Run one-step model inference", type="primary")

if submitted:
    st.session_state["solar_result"] = None
    if ambient is None or module_temp is None or irradiation is None or any(v is None for v in power_inputs):
        st.error("Provide all three weather readings and all eight observed power values.")
    elif not cadence_confirmed:
        st.error("Confirm the lag readings are consecutive 15-minute observations before forecasting.")
    else:
        timestamp = datetime.combine(forecast_date, forecast_time)
        latest_observation = datetime.combine(latest_date, latest_time)
        if timestamp - latest_observation != timedelta(minutes=15):
            st.error("For one-step inference, the forecast timestamp must be exactly 15 minutes after the latest measured power timestamp.")
        else:
            try:
                feature_frame = build_one_step_frame(timestamp, ambient, module_temp, irradiation, power_inputs)
                prediction = forecast_one_step(model, feature_frame, feature_names)
                base_value, contributions = local_shap_contributions(model, feature_frame)
                st.session_state["solar_result"] = {
                    **prediction, "forecast_timestamp": timestamp.isoformat(), "base_value_kw": base_value,
                    "feature_contributions": contributions.to_dict(), "feature_values": feature_frame.iloc[0].to_dict(),
                    "input_assumptions": {"weather_values_user_supplied": True,
                                          "lag_values_user_supplied_observations": 8,
                                          "latest_observation_timestamp": latest_observation.isoformat(),
                                          "forecast_interval_minutes": 15, "lag_interval_minutes": 15,
                                          "forecast_mode": "one-step ahead"},
                }
                st.success("One-step inference completed using the saved XGBoost artifact.")
            except (ValueError, TypeError, ImportError) as exc:
                st.error(f"Unable to calculate this forecast: {exc}")

result = st.session_state.get("solar_result")
if result:
    st.metric("Predicted AC power", f"{result['prediction_kw']:,.2f} kW", help="Model prediction for the entered timestamp; not an energy total.")
    st.caption(f"Forecast timestamp: {result['forecast_timestamp']} · inputs are user-supplied")
    st.markdown(f"**Local explanation:** expected model output {result['base_value_kw']:.2f} kW plus signed feature contributions.")
    st.bar_chart(result["feature_contributions"], horizontal=True)
    st.dataframe([{"Feature": name, "Input value": result["feature_values"][name],
                   "SHAP contribution (kW)": result["feature_contributions"][name]} for name in feature_names],
                 hide_index=True, use_container_width=True)

st.subheader("Offline held-out evaluation")
st.caption("These plots summarize the saved historical test partition; they are evaluation outputs, not live forecasts for your facility.")
for label, filename in (("Actual vs predicted", "actual_vs_predicted.png"),
                        ("Prediction error", "prediction_error.png"),
                        ("Baseline and XGBoost comparison", "model_comparison.png"),
                        ("Global SHAP summary", "shap_summary.png")):
    plot_path = load_evaluation_plot(filename)
    if plot_path:
        with st.expander(label, expanded=label == "Actual vs predicted"):
            st.image(str(plot_path), use_container_width=True)
    else:
        st.info(f"{label} visualization is unavailable.")
