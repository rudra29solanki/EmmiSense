"""SQLite scenario persistence with native numeric values and JSON-safe metadata."""
from __future__ import annotations

import json
import math
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import DATABASE_DIR

DEFAULT_DB_PATH = DATABASE_DIR / "emmisense.db"
NUMERIC_FIELDS = (
    "predicted_solar_kwh", "predicted_solar_kw", "actual_solar_kwh", "avoided_tco2e",
    "indicative_value_inr", "scope_1_kg_co2e", "scope_2_kg_co2e",
    "total_emissions_kg_co2e", "facility_gei",
    "production_quantity", "fuel_consumption", "electricity_kwh", "solar_capacity_kw",
    "renewable_generation_kwh", "ccts_target_gei",
    "ccts_gei_difference", "ccts_estimated_performance_gap_tco2e",
    "pat_sec", "pat_baseline_sec", "pat_target_sec",
    "pat_difference_from_target", "pat_estimated_energy_savings",
    "pat_estimated_energy_gap",
)


def _native(value: Any) -> Any:
    """Convert NumPy scalars and missing values into SQLite/JSON native values."""
    if value is None:
        return None
    if hasattr(value, "item") and callable(value.item):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _native(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_native(v) for v in value]
    return str(value)


def _connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def _managed_connection(db_path: str | Path | None = None):
    connection = _connect(db_path)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def create_database(db_path: str | Path | None = None) -> Path:
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    with _managed_connection(path) as connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS scenarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            scenario_name TEXT,
            predicted_solar_kwh REAL,
            predicted_solar_kw REAL,
            actual_solar_kwh REAL,
            avoided_tco2e REAL,
            indicative_value_inr REAL,
            scope_1_kg_co2e REAL,
            scope_2_kg_co2e REAL,
            total_emissions_kg_co2e REAL,
            facility_gei REAL,
            production_quantity REAL,
            fuel_consumption REAL,
            electricity_kwh REAL,
            solar_capacity_kw REAL,
            renewable_generation_kwh REAL,
            ccts_target_gei REAL,
            ccts_gei_difference REAL,
            ccts_estimated_performance_gap_tco2e REAL,
            pat_sec REAL,
            pat_baseline_sec REAL,
            pat_target_sec REAL,
            pat_difference_from_target REAL,
            pat_estimated_energy_savings REAL,
            pat_estimated_energy_gap REAL,
            metadata_json TEXT NOT NULL DEFAULT '{}'
        )""")
        # Add new columns to a pre-existing notebook schema without removing its rows.
        existing = {row[1] for row in connection.execute("PRAGMA table_info(scenarios)")}
        additions = {
            "scenario_name": "TEXT", "predicted_solar_kwh": "REAL",
            "predicted_solar_kw": "REAL",
            "actual_solar_kwh": "REAL", "avoided_tco2e": "REAL",
            "indicative_value_inr": "REAL", "scope_1_kg_co2e": "REAL",
            "scope_2_kg_co2e": "REAL", "total_emissions_kg_co2e": "REAL",
            "facility_gei": "REAL", "production_quantity": "REAL",
            "fuel_consumption": "REAL", "electricity_kwh": "REAL",
            "solar_capacity_kw": "REAL", "renewable_generation_kwh": "REAL",
            "ccts_target_gei": "REAL", "ccts_gei_difference": "REAL",
            "ccts_estimated_performance_gap_tco2e": "REAL",
            "pat_sec": "REAL", "pat_baseline_sec": "REAL", "pat_target_sec": "REAL",
            "pat_difference_from_target": "REAL", "pat_estimated_energy_savings": "REAL",
            "pat_estimated_energy_gap": "REAL", "metadata_json": "TEXT NOT NULL DEFAULT '{}'",
        }
        for column, declaration in additions.items():
            if column not in existing:
                connection.execute(f"ALTER TABLE scenarios ADD COLUMN {column} {declaration}")
    return path


def save_scenario(scenario: dict[str, Any], db_path: str | Path | None = None) -> int:
    if not isinstance(scenario, dict):
        raise TypeError("Scenario must be a dictionary.")
    path = create_database(db_path)
    native = _native(scenario)
    created_at = native.get("created_at") or datetime.now(timezone.utc).isoformat()
    if not isinstance(created_at, str):
        created_at = str(created_at)
    numeric: dict[str, float | int | None] = {}
    for field in NUMERIC_FIELDS:
        value = native.get(field)
        if value is None:
            numeric[field] = None
        elif isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} must be a number or None.")
        elif not math.isfinite(float(value)):
            numeric[field] = None
        else:
            numeric[field] = value
    metadata = {k: v for k, v in native.items()
                if k not in set(NUMERIC_FIELDS) | {"id", "created_at", "scenario_name"}}
    columns = ["created_at", "scenario_name", *NUMERIC_FIELDS, "metadata_json"]
    values = [created_at, native.get("scenario_name"),
              *(numeric[field] for field in NUMERIC_FIELDS),
              json.dumps(metadata, ensure_ascii=False, allow_nan=False)]
    with _managed_connection(path) as connection:
        cursor = connection.execute(
            f"INSERT INTO scenarios ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            values,
        )
        return int(cursor.lastrowid)


def get_scenario_history(db_path: str | Path | None = None, limit: int | None = None) -> list[dict[str, Any]]:
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    if not path.exists():
        return []
    query = "SELECT * FROM scenarios ORDER BY created_at DESC, id DESC"
    params: tuple[Any, ...] = ()
    if limit is not None:
        if isinstance(limit, bool) or int(limit) < 0:
            raise ValueError("limit must be a non-negative integer or None.")
        query += " LIMIT ?"
        params = (int(limit),)
    with _managed_connection(path) as connection:
        rows = connection.execute(query, params).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
        results.append(item)
    return results


def get_scenario(scenario_id: int, db_path: str | Path | None = None) -> dict[str, Any] | None:
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    if not path.exists():
        return None
    with _managed_connection(path) as connection:
        row = connection.execute("SELECT * FROM scenarios WHERE id = ?", (int(scenario_id),)).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["metadata"] = json.loads(result.pop("metadata_json") or "{}")
    return result


def compare_scenarios(first_id: int, second_id: int,
                      db_path: str | Path | None = None) -> dict[str, Any]:
    first, second = get_scenario(first_id, db_path), get_scenario(second_id, db_path)
    if first is None or second is None:
        raise KeyError("Both scenario IDs must exist.")
    differences = {}
    unit_fields = {
        "facility_gei": "ccts_gei_unit",
        "production_quantity": "production_unit",
        "fuel_consumption": "fuel_unit",
        "ccts_target_gei": "ccts_gei_unit",
        "ccts_gei_difference": "ccts_gei_unit",
        "ccts_estimated_performance_gap_tco2e": "ccts_gap_unit",
        "pat_sec": "pat_sec_unit",
        "pat_baseline_sec": "pat_sec_unit",
        "pat_target_sec": "pat_sec_unit",
        "pat_difference_from_target": "pat_sec_unit",
        "pat_estimated_energy_savings": "pat_energy_unit",
        "pat_estimated_energy_gap": "pat_energy_unit",
    }
    first_metadata, second_metadata = first.get("metadata", {}), second.get("metadata", {})
    for field in NUMERIC_FIELDS:
        a, b = first.get(field), second.get(field)
        unit_field = unit_fields.get(field)
        if unit_field:
            unit_a, unit_b = first_metadata.get(unit_field), second_metadata.get(unit_field)
            if (unit_a or unit_b) and unit_a != unit_b:
                differences[field] = None
                continue
        differences[field] = None if a is None or b is None else b - a
    return {"first": first, "second": second, "second_minus_first": differences}
