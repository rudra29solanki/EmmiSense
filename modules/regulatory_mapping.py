"""Conservative mapping from a facility declaration to a verified CCTS target.

The registry is intentionally a partial verified extract. This module never
infers an obligation from a sector name or from fuzzy company-name similarity.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Any

from config import BENCHMARK_DIR

CCTS_TARGETS_PATH = BENCHMARK_DIR / "ccts_targets.json"
VERIFIED_STATUS = "officially_notified_verified"
SUPPORTED_STATUSES = {
    "VERIFIED_MATCH",
    "MULTIPLE_MATCHES",
    "ENTITY_NOT_FOUND",
    "PRODUCT_MISMATCH",
    "YEAR_NOT_APPLICABLE",
    "TARGET_NOT_VERIFIED",
    "INSUFFICIENT_INFORMATION",
    "TARGET_UNAVAILABLE",
}


def _normal(value: str | None) -> str:
    """Normalize for strict equality; this does not perform fuzzy matching."""
    if not isinstance(value, str):
        return ""
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _sector_matches(record: dict[str, Any], sector: str | None) -> bool:
    requested = _normal(sector)
    registered = _normal(record.get("sector"))
    if requested == registered:
        return True
    # The Gazette places Secondary Aluminium under the Aluminium sector;
    # accept the common UI shorthand while retaining the official hierarchy.
    return (
        requested == "secondary aluminium"
        and registered == "aluminium"
        and _normal(record.get("subsector")) == "secondary aluminium"
    )


def _load_records(path: str | Path | None = None) -> list[dict[str, Any]]:
    registry_path = Path(path) if path else CCTS_TARGETS_PATH
    try:
        data = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read CCTS target registry: {registry_path}") from exc
    records = data.get("records") if isinstance(data, dict) else None
    if not isinstance(records, list):
        raise ValueError("CCTS target registry must contain a records list.")
    return records


def _response(status: str, explanation: str, **values: Any) -> dict[str, Any]:
    if status not in SUPPORTED_STATUSES:
        raise ValueError(f"Unknown mapping status: {status}")
    return {
        "status": status,
        "confidence": "high" if status == "VERIFIED_MATCH" else "none",
        "explanation": explanation,
        "matching_entity": None,
        "matching_product": None,
        "applicable_target": None,
        "applicable_notification": None,
        "source_url": None,
        **values,
    }


def map_regulatory_target(
    sector: str | None,
    entity_name: str | None,
    registration_number: str | None,
    product: str | None,
    production_unit: str | None,
    compliance_year: str | int | None,
    *,
    registry_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return a verified, exact entity/product/year match or a fail-closed status.

    A registration number, when supplied, must match the official row exactly.
    Entity and product names use normalized exact equality only. The function
    discards any record explicitly superseded by another loaded record before
    deciding whether the remaining result is unique.
    """
    if not all((sector, entity_name, product, production_unit, compliance_year)):
        return _response(
            "INSUFFICIENT_INFORMATION",
            "Sector, entity name, product, production unit and compliance year are required.",
        )

    records = _load_records(registry_path)
    sector_rows = [r for r in records if _sector_matches(r, sector)]
    if not sector_rows:
        return _response(
            "TARGET_UNAVAILABLE",
            "No verified target rows are loaded for this sector; sector membership alone cannot establish an obligation.",
        )

    # Remove historical versions only where a later loaded row explicitly says
    # which record it supersedes. No dates or row ordering are used as guesses.
    superseded = {r.get("supersedes_record_id") for r in sector_rows if r.get("supersedes_record_id")}
    current_rows = [r for r in sector_rows if r.get("record_id") not in superseded]
    year_rows = [r for r in current_rows if str(r.get("compliance_year")) == str(compliance_year)]
    if not year_rows:
        return _response(
            "YEAR_NOT_APPLICABLE",
            "No loaded target row applies to this compliance year.",
        )

    if registration_number:
        entity_rows = [
            r for r in year_rows
            if str(r.get("entity_registration_identifier") or "").casefold()
            == str(registration_number).strip().casefold()
        ]
    else:
        entity_rows = [r for r in year_rows if _normal(r.get("entity_name")) == _normal(entity_name)]

    if not entity_rows:
        return _response(
            "ENTITY_NOT_FOUND",
            "No exact registered entity match exists in the verified rows for this sector and year.",
        )

    # Registration and name are both asserted when both are supplied; never
    # let a valid identifier silently override a conflicting facility name.
    entity_name_rows = [r for r in entity_rows if _normal(r.get("entity_name")) == _normal(entity_name)]
    if registration_number and not entity_name_rows:
        return _response(
            "ENTITY_NOT_FOUND",
            "The supplied registration number resolves to a row whose official entity name differs from the supplied name.",
        )
    entity_rows = entity_name_rows

    product_rows = [r for r in entity_rows if _normal(r.get("product")) == _normal(product)]
    if not product_rows:
        return _response(
            "PRODUCT_MISMATCH",
            "The entity is present, but the supplied product does not exactly match its scheduled equivalent product.",
        )

    unit_rows = [
        r for r in product_rows
        if _normal(r.get("applicable_production_unit")) == _normal(production_unit)
    ]
    if not unit_rows:
        return _response(
            "PRODUCT_MISMATCH",
            "The product matches, but its production unit differs from the schedule unit.",
        )

    if len(unit_rows) > 1:
        return _response(
            "MULTIPLE_MATCHES",
            "More than one unsuperseded verified record matches the supplied entity, product, unit and year.",
            candidates=unit_rows,
        )

    record = unit_rows[0]
    if record.get("verification_status") != VERIFIED_STATUS or not record.get("source_url"):
        return _response(
            "TARGET_NOT_VERIFIED",
            "A matching row exists but its source is not marked as verified and official; it cannot be used as a target.",
            matching_entity=record.get("entity_name"),
            matching_product=record.get("product"),
        )

    return _response(
        "VERIFIED_MATCH",
        "Exact entity, product, production unit and compliance-year match found in a verified final Gazette row.",
        confidence="high",
        matching_entity=record,
        matching_product=record.get("product"),
        applicable_target=record.get("target_gei"),
        applicable_notification=record.get("notification_number"),
        source_url=record.get("source_url"),
    )


def validate_registry(path: str | Path | None = None) -> list[str]:
    """Return structural issues in the loaded registry (empty means valid)."""
    records = _load_records(path)
    required = (
        "record_id", "sector", "subsector", "entity_name", "product",
        "target_gei", "gei_unit", "baseline_year", "compliance_year",
        "applicable_production_unit", "notification_number", "notification_date",
        "effective_date", "source_document", "source_url", "verification_status",
    )
    issues: list[str] = []
    ids: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            issues.append(f"records[{index}] is not an object")
            continue
        missing = [field for field in required if record.get(field) in (None, "")]
        if missing:
            issues.append(f"records[{index}] missing: {', '.join(missing)}")
        record_id = record.get("record_id")
        if record_id in ids:
            issues.append(f"duplicate record_id: {record_id}")
        ids.add(record_id)
        target = record.get("target_gei")
        if (isinstance(target, bool) or not isinstance(target, (int, float))
                or not math.isfinite(target) or target < 0):
            issues.append(f"records[{index}] target_gei must be a finite non-negative number")
    for record in records:
        ref = record.get("supersedes_record_id")
        if ref and ref not in ids:
            issues.append(f"{record.get('record_id')} supersedes unknown record_id {ref}")
    return issues
