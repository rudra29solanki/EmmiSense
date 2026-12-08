"""PAT SEC calculation and strict designated-consumer benchmark lookup."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from config import BENCHMARK_DIR

PAT_BENCHMARKS_PATH = BENCHMARK_DIR / "bee_pat_benchmarks.json"
OFFICIAL_STATUSES = {
    "officially_published_historical",
    "officially_published_historical_anonymized",
    "officially_notified_verified",
}


def _norm(value: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip() if isinstance(value, str) else ""


def _finite_nonnegative(value: Any, name: str, *, positive: bool = False) -> float:
    if value is None or isinstance(value, bool):
        raise ValueError(f"{name} must be a finite non-negative number.")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite non-negative number.") from exc
    if not math.isfinite(number) or number < 0 or (positive and number == 0):
        qualifier = "positive" if positive else "non-negative"
        raise ValueError(f"{name} must be finite and {qualifier}.")
    return number


def _read_records(path: str | Path | None) -> list[dict[str, Any]]:
    registry = Path(path) if path else PAT_BENCHMARKS_PATH
    try:
        data = json.loads(registry.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read PAT benchmark registry: {registry}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError("PAT benchmark registry must contain a records list.")
    return data["records"]


def _sec_unit(energy_unit: str, production_unit: str) -> str:
    if not isinstance(energy_unit, str) or not energy_unit.strip():
        raise ValueError("Energy unit is required.")
    if not isinstance(production_unit, str) or not production_unit.strip():
        raise ValueError("Production unit is required.")
    return f"{energy_unit.strip().casefold()}/{production_unit.strip().casefold()}"


def calculate_pat_benchmark(
    *,
    sector: str,
    subsector: str,
    designated_consumer: str | None,
    energy_consumption: float,
    annual_production: float,
    reporting_year: str,
    energy_unit: str,
    production_unit: str,
    pat_cycle: str,
    pat_normalized: bool = False,
    registry_path: str | Path | None = None,
) -> dict[str, Any]:
    """Calculate SEC and compare only to an exact DC/cycle/product source row.

    Benchmark values are never inferred from sector membership. An anonymized
    historical table row can be displayed as contextual evidence but is not a
    live designated-consumer mapping.
    """
    energy = _finite_nonnegative(energy_consumption, "Energy consumption")
    production = _finite_nonnegative(annual_production, "Annual production", positive=True)
    unit = _sec_unit(energy_unit, production_unit)
    facility_sec = energy / production
    rows = _read_records(registry_path)
    sector_rows = [row for row in rows if _norm(row.get("sector")) == _norm(sector)]

    result: dict[str, Any] = {
        "facility_sec": facility_sec,
        "sec_unit": unit,
        "sector": sector,
        "subsector": subsector,
        "designated_consumer": designated_consumer,
        "reporting_year": str(reporting_year),
        "pat_cycle": str(pat_cycle),
        "baseline_sec": None,
        "target_sec": None,
        "actual_sec": None,
        "difference_from_baseline": None,
        "difference_from_target": None,
        "percentage_energy_improvement_from_baseline": None,
        "estimated_energy_savings": None,
        "estimated_energy_savings_unit": None,
        "estimated_energy_gap_vs_target": None,
        "benchmark_status": None,
        "source_publication": None,
        "source_url": None,
        "verification_status": "facility_input_only",
        "metric_namespace": "PAT_SEC",
        "notes": ["PAT SEC is an energy-per-output metric. It is not CCTS GEI and is not combined with CCTS results."],
    }

    if not sector_rows:
        result["benchmark_status"] = "UNSUPPORTED_SECTOR"
        result["notes"].append("No PAT benchmark rows are loaded for this sector.")
        return result
    if not designated_consumer:
        result["benchmark_status"] = "TARGET_UNAVAILABLE"
        result["notes"].append("A designated-consumer identifier is required; no sector-only target is inferred.")
        return result

    cycle_rows = [row for row in sector_rows if str(row.get("pat_cycle")) == str(pat_cycle)]
    if not cycle_rows:
        result["benchmark_status"] = "PAT_CYCLE_UNAVAILABLE"
        result["notes"].append("No benchmark row is loaded for this PAT cycle.")
        return result
    exact_rows = [
        row for row in cycle_rows
        if _norm(row.get("designated_consumer")) == _norm(designated_consumer)
        and _norm(row.get("subsector")) == _norm(subsector)
    ]
    if not exact_rows:
        result["benchmark_status"] = "TARGET_UNAVAILABLE"
        result["notes"].append("No exact designated-consumer and subsector match is available in the registry.")
        return result
    if len(exact_rows) > 1:
        result["benchmark_status"] = "MULTIPLE_BENCHMARKS"
        result["notes"].append("Multiple PAT rows match; no row was selected.")
        return result

    benchmark = exact_rows[0]
    if str(benchmark.get("target_year")) != str(reporting_year):
        result["benchmark_status"] = "YEAR_NOT_APPLICABLE"
        result["notes"].append("The matched PAT benchmark is for a different target year.")
        return result
    if benchmark.get("verification_status") not in OFFICIAL_STATUSES or not benchmark.get("source_url"):
        result["benchmark_status"] = "SOURCE_UNVERIFIED"
        result["notes"].append("The source row is not verified as officially published.")
        return result
    if _norm(unit) != _norm(benchmark.get("sec_unit")):
        result["benchmark_status"] = "UNIT_MISMATCH"
        result["notes"].append(
            f"Facility SEC unit {unit} does not match source SEC unit {benchmark.get('sec_unit')}; no conversion is applied."
        )
        return result
    baseline, target, actual = (benchmark.get("baseline_sec"), benchmark.get("target_sec"), benchmark.get("actual_sec"))
    result.update({
        "source_publication": benchmark.get("source_publication"),
        "source_url": benchmark.get("source_url"),
        "verification_status": benchmark.get("verification_status"),
    })
    if baseline is None:
        result["benchmark_status"] = "BASELINE_UNAVAILABLE"
        return result
    if target is None:
        result["baseline_sec"] = baseline
        result["benchmark_status"] = "TARGET_UNAVAILABLE"
        return result

    if benchmark.get("mapping_eligible") is False:
        result["benchmark_status"] = "HISTORICAL_CONTEXT_ONLY"
        result["verification_status"] = benchmark.get("verification_status")
        result["source_publication"] = benchmark.get("source_publication")
        result["source_url"] = benchmark.get("source_url")
        result["notes"].append(
            "This source row is anonymized and cannot be mapped to a real designated consumer; its SEC values are withheld from facility comparison."
        )
        return result

    result.update({
        "baseline_sec": float(baseline),
        "target_sec": float(target),
        "actual_sec": None if actual is None else float(actual),
        "difference_from_baseline": facility_sec - float(baseline),
        "difference_from_target": facility_sec - float(target),
        "percentage_energy_improvement_from_baseline": ((float(baseline) - facility_sec) / float(baseline) * 100)
        if float(baseline) > 0 else None,
        "benchmark_status": "BENCHMARK_AVAILABLE",
    })
    if actual is not None:
        result["actual_sec"] = float(actual)
    if pat_normalized:
        result["estimated_energy_savings"] = max(0.0, (float(target) - facility_sec) * production)
        result["estimated_energy_savings_unit"] = energy_unit.strip()
        result["estimated_energy_gap_vs_target"] = max(0.0, (facility_sec - float(target)) * production)
        result["notes"].append(
            "Energy savings/gap is estimated only because the caller declared the facility SEC PAT-normalized; it is not ESCert issuance or a verified savings claim."
        )
    else:
        result["notes"].append(
            "Savings are not estimated because facility normalization to the PAT cycle method was not declared."
        )
    return result
