"""Indicative CCTS GEI comparison for targets with a verified mapping.

This is a scenario comparison tool. It is not the statutory reporting system,
an accredited verification, or a carbon-credit certificate calculator.
"""
from __future__ import annotations

import math
from typing import Any

SUPPORTED_COMPLIANCE_YEARS = {"2025-26", "2026-27"}
VERIFIED_TARGET_STATUS = "officially_notified_verified"
REQUIRED_EMISSION_COMPONENTS = ("direct_energy_tco2e", "indirect_energy_tco2e")


def _number(value: Any, name: str) -> float:
    if value is None or isinstance(value, bool):
        raise ValueError(f"{name} is required and must be a finite non-negative number.")
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite non-negative number.") from exc
    if not math.isfinite(parsed) or parsed < 0:
        raise ValueError(f"{name} must be a finite non-negative number.")
    return parsed


def calculate_ccts_gei(
    *,
    mapping_result: dict[str, Any],
    emissions_components: dict[str, float],
    emissions_verification_status: str,
    equivalent_product_output: float,
    product_unit: str,
    compliance_year: str,
    methodology_reference: str,
) -> dict[str, Any]:
    """Calculate an indicative GEI and intensity gap from CCTS-boundary inputs.

    For the verified 2025-26 and 2026-27 Cement targets, BEE's procedure says
    the 2024-27 trajectory uses direct energy and indirect energy emissions;
    non-energy process emissions are excluded from the target-period basis.
    Generic Scope 1/Scope 2 totals are intentionally not accepted as a proxy.
    """
    if not isinstance(mapping_result, dict) or mapping_result.get("status") != "VERIFIED_MATCH":
        raise ValueError("A VERIFIED_MATCH regulatory mapping is required.")
    target = mapping_result.get("matching_entity")
    if not isinstance(target, dict) or target.get("verification_status") != VERIFIED_TARGET_STATUS:
        raise ValueError("The mapped regulatory row is not a verified final target.")
    if target.get("sector") != "Cement":
        raise ValueError("This demonstration calculator is currently implemented only for Cement targets.")
    if str(target.get("compliance_year")) != str(compliance_year):
        raise ValueError("Compliance year does not match the mapped target record.")
    if compliance_year not in SUPPORTED_COMPLIANCE_YEARS:
        raise ValueError("No verified methodology implementation is available for this compliance year.")
    if target.get("gei_unit") != "tCO2e/tonne equivalent product":
        raise ValueError("Unsupported target GEI unit; no implicit conversion is applied.")
    if product_unit.strip().casefold() not in {"tonne", "tonnes", "t"}:
        raise ValueError("Cement equivalent-product output must be supplied in tonnes.")
    if emissions_verification_status != "verified":
        raise ValueError("Emissions must be marked verified before a CCTS-boundary comparison.")
    if not isinstance(methodology_reference, str) or not methodology_reference.strip():
        raise ValueError("A methodology reference is required.")
    if not isinstance(emissions_components, dict):
        raise TypeError("emissions_components must be a mapping of CCTS methodology components.")
    missing = [key for key in REQUIRED_EMISSION_COMPONENTS if key not in emissions_components]
    if missing:
        raise ValueError(f"Missing applicable CCTS emission components: {', '.join(missing)}.")

    direct = _number(emissions_components["direct_energy_tco2e"], "Direct energy emissions")
    indirect = _number(emissions_components["indirect_energy_tco2e"], "Indirect energy emissions")
    process = _number(emissions_components.get("process_tco2e", 0), "Process emissions")
    if any(_number(v, "Unverified emissions adjustment") != 0 for v in (
        emissions_components.get("exported_power_adjustment_tco2e", 0),
        emissions_components.get("ccus_adjustment_tco2e", 0),
    )):
        raise ValueError(
            "Non-zero exported-power/CCUS adjustments are not implemented pending a resolved, verified boundary treatment."
        )
    output = _number(equivalent_product_output, "Equivalent product output")
    if output <= 0:
        raise ValueError("Equivalent product output must be greater than zero.")
    target_gei = _number(target.get("target_gei"), "Target GEI")
    if target_gei <= 0:
        raise ValueError("Target GEI must be greater than zero for percentage comparison.")

    applicable_emissions = direct + indirect
    achieved_gei = applicable_emissions / output
    difference = achieved_gei - target_gei
    signed_gap = (target_gei - achieved_gei) * output
    if signed_gap > 0:
        performance = "estimated_surplus"
    elif signed_gap < 0:
        performance = "estimated_shortfall"
    else:
        performance = "at_target"

    return {
        "facility_gei": achieved_gei,
        "gei_unit": target["gei_unit"],
        "applicable_target_gei": target_gei,
        "gei_difference_achieved_minus_target": difference,
        "percentage_difference_from_target": (difference / target_gei) * 100,
        "estimated_performance_gap_tco2e": abs(signed_gap),
        "performance_gap_type": performance,
        "equivalent_product_output": output,
        "product_unit": "tonne",
        "total_applicable_emissions_tco2e": applicable_emissions,
        "included_components_tco2e": {
            "direct_energy": direct,
            "indirect_energy": indirect,
        },
        "excluded_process_emissions_tco2e": process,
        "compliance_year": str(compliance_year),
        "applicable_entity": target.get("entity_name"),
        "entity_registration_identifier": target.get("entity_registration_identifier"),
        "product": target.get("product"),
        "source_notification": target.get("notification_number"),
        "source_url": target.get("source_url"),
        "methodology_reference": methodology_reference.strip(),
        "verification_status": "verified_inputs_indicative_comparison_not_independently_verified",
        "calculation_assumptions": [
            "Direct energy emissions and indirect imported energy emissions are supplied as CCTS-boundary values, not generic Scope 1/Scope 2 totals.",
            "The target belongs to the 2024-27 trajectory. BEE's 22 May 2026 detailed procedure applies direct energy and indirect energy emissions for this trajectory; non-energy process emissions are excluded from this period's target basis.",
            "Cement equivalent output is measured in schedule-aligned tonnes; output conversion and product-mix equivalence are the user's verified inputs.",
            "Estimated performance gap is an indicative emissions-intensity gap only. It does not calculate certificate quantity, issuance, holdings, trading or legal compliance.",
        ],
        "certificate_quantity": None,
        "certificate_status": "not_calculated",
    }
