"""Conditional plots for CCTS GEI and PAT SEC results."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt

from config import PLOTS_DIR

CCTS_PLOT_DIR = PLOTS_DIR / "ccts"
PAT_PLOT_DIR = PLOTS_DIR / "benchmarking"


def _write(fig: Any, path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output, dpi=160, bbox_inches="tight")
    return output


def plot_ccts_gei(result: dict[str, Any], path: str | Path | None = None):
    """Plot GEI against a verified target; return None if target/source is absent."""
    target = result.get("applicable_target_gei")
    if (result.get("source_notification") is None or not result.get("source_url")
            or not isinstance(target, (int, float))):
        return None
    fig, ax = plt.subplots(figsize=(8, 4.5))
    labels = ["Facility GEI", "CCTS target GEI"]
    values = [result["facility_gei"], target]
    ax.bar(labels, values, color=["#177e89", "#f4a261"])
    ax.set_ylabel(result.get("gei_unit", "GEI"))
    ax.set_title("Facility GEI and applicable CCTS target")
    ax.set_ylim(bottom=0)
    fig.suptitle(
        f"{result.get('applicable_entity', 'Entity unavailable')} | "
        f"{result.get('product', 'Product unavailable')} | FY {result.get('compliance_year', '—')}\n"
        f"Source: {result.get('source_notification')} | {result.get('verification_status', 'status unavailable')}",
        fontsize=9,
    )
    return _write(fig, path or CCTS_PLOT_DIR / "facility_gei_vs_target.png")


def plot_ccts_gap(result: dict[str, Any], path: str | Path | None = None):
    if result.get("source_notification") is None or not result.get("source_url"):
        return None
    gap_type = result.get("performance_gap_type")
    if gap_type not in {"estimated_surplus", "estimated_shortfall", "at_target"}:
        return None
    title = {
        "estimated_surplus": "Estimated performance surplus (indicative)",
        "estimated_shortfall": "Estimated performance shortfall (indicative)",
        "at_target": "Estimated performance gap (at target)",
    }[gap_type]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    value = result.get("estimated_performance_gap_tco2e", 0)
    ax.bar([title], [value], color="#2a9d8f" if gap_type == "estimated_surplus" else "#e76f51")
    ax.set_ylabel("Indicative tCO2e equivalent gap")
    ax.set_title(title)
    fig.suptitle(
        f"{result.get('applicable_entity')} | {result.get('product')} | FY {result.get('compliance_year')}\n"
        f"Source: {result.get('source_notification')} | {result.get('verification_status')}",
        fontsize=9,
    )
    return _write(fig, path or CCTS_PLOT_DIR / "estimated_emissions_gap.png")


def plot_ccts_scenario_history(history: list[dict[str, Any]], path: str | Path | None = None):
    records = [r for r in history if isinstance(r.get("facility_gei"), (int, float))]
    if not records:
        return None
    labels = [r.get("scenario_name") or f"Scenario {r.get('id')}" for r in records]
    values = [r["facility_gei"] for r in records]
    fig, ax = plt.subplots(figsize=(max(7, len(records) * 0.9), 4.5))
    ax.bar(labels, values, color="#457b9d")
    ax.set_ylabel("Facility GEI (tCO2e/tonne equivalent product)")
    ax.set_title("Historical scenario GEI comparison")
    ax.tick_params(axis="x", labelrotation=30)
    fig.suptitle("Scenario GEI values are indicative; targets are shown only in the verified target chart.", fontsize=9)
    return _write(fig, path or CCTS_PLOT_DIR / "historical_scenario_gei.png")


def plot_pat_sec(result: dict[str, Any], path: str | Path | None = None):
    if (result.get("benchmark_status") != "BENCHMARK_AVAILABLE"
            or result.get("baseline_sec") is None or result.get("target_sec") is None):
        return None
    labels, values = ["Facility SEC", "PAT baseline SEC", "PAT target SEC"], [
        result["facility_sec"], result["baseline_sec"], result["target_sec"],
    ]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(labels, values, color=["#177e89", "#8d99ae", "#f4a261"])
    ax.set_ylabel(f"PAT SEC ({result.get('sec_unit', 'energy/output')})")
    ax.set_title("PAT SEC comparison")
    ax.set_ylim(bottom=0)
    fig.suptitle(
        f"{result.get('designated_consumer')} | {result.get('subsector')} | "
        f"PAT Cycle {result.get('pat_cycle')} / {result.get('reporting_year')}\n"
        f"Source: {result.get('source_publication')} | {result.get('verification_status')}",
        fontsize=9,
    )
    return _write(fig, path or PAT_PLOT_DIR / "facility_sec_vs_pat_target.png")


def plot_pat_improvement(result: dict[str, Any], path: str | Path | None = None):
    if (result.get("benchmark_status") != "BENCHMARK_AVAILABLE"
            or result.get("percentage_energy_improvement_from_baseline") is None):
        return None
    fig, ax = plt.subplots(figsize=(7.5, 4))
    value = result["percentage_energy_improvement_from_baseline"]
    ax.bar(["Improvement from PAT baseline"], [value], color="#2a9d8f" if value >= 0 else "#e76f51")
    ax.set_ylabel("Percent (%)")
    ax.set_title("Energy-efficiency improvement relative to PAT baseline")
    fig.suptitle(f"PAT SEC only | {result.get('sec_unit')} | Source: {result.get('source_publication')}", fontsize=9)
    return _write(fig, path or PAT_PLOT_DIR / "energy_efficiency_improvement.png")


def plot_pat_scenario_history(history: list[dict[str, Any]], path: str | Path | None = None):
    records = []
    units = set()
    for row in history:
        sec = row.get("pat_sec")
        unit = (row.get("metadata") or {}).get("pat_sec_unit")
        if isinstance(sec, (int, float)) and unit:
            records.append(row)
            units.add(unit)
    if not records or len(units) != 1:
        return None
    labels = [r.get("scenario_name") or f"Scenario {r.get('id')}" for r in records]
    values = [r["pat_sec"] for r in records]
    fig, ax = plt.subplots(figsize=(max(7, len(records) * 0.9), 4.5))
    ax.bar(labels, values, color="#6d597a")
    ax.set_ylabel(f"PAT SEC ({next(iter(units))})")
    ax.set_title("Historical scenario PAT SEC comparison")
    ax.tick_params(axis="x", labelrotation=30)
    fig.suptitle("PAT SEC is displayed separately from CCTS GEI.", fontsize=9)
    return _write(fig, path or PAT_PLOT_DIR / "historical_scenario_sec.png")
