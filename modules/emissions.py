"""Validated, unit-aware emissions calculations. Results are returned in kg CO2e."""
from __future__ import annotations

import math
from typing import Any


_UNIT_ALIASES = {
    "l": "L", "liter": "L", "litre": "L", "liters": "L", "litres": "L",
    "kg": "kg", "kilogram": "kg", "kilograms": "kg",
    "t": "tonne", "tonne": "tonne", "tonnes": "tonne", "metric ton": "tonne",
    "m3": "m3", "nm3": "m3", "cubic meter": "m3", "cubic metre": "m3",
    "kwh": "kWh", "kw h": "kWh",
}


def _finite_nonnegative(value: Any, name: str) -> float:
    if value is None or isinstance(value, bool):
        raise ValueError(f"{name} is required and must be a finite number.")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number.") from exc
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{name} must be finite and non-negative.")
    return number


def _factor_mass_unit(unit: str) -> tuple[float, str]:
    """Return kg per factor mass unit and the factor denominator unit."""
    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("Emission factor unit is required.")
    normalized = unit.lower().replace("co₂e", "co2e").replace(" ", "")
    normalized = normalized.replace("co2eq", "co2e").replace("co2e/", "co2e/")
    for mass, multiplier in (("kgco2e/", 1.0), ("tco2e/", 1000.0), ("tonneco2e/", 1000.0)):
        if normalized.startswith(mass):
            denominator = normalized[len(mass):]
            break
    else:
        raise ValueError("Factor unit must be kg CO2e/unit or t CO2e/unit.")
    denominator = denominator.replace("per", "")
    # A separator after CO2e is mandatory; common whitespace/slash forms are accepted.
    canonical = _UNIT_ALIASES.get(denominator, _UNIT_ALIASES.get(denominator.lower()))
    if canonical is None:
        raise ValueError(f"Unsupported denominator unit in factor unit: {unit!r}.")
    return multiplier, canonical


def convert_emissions(value: float, from_unit: str, to_unit: str) -> float:
    """Convert an emissions quantity between kg CO2e and t CO2e."""
    amount = _finite_nonnegative(value, "Emissions")
    units = {"kgco2e": 1.0, "kg co2e": 1.0, "tco2e": 1000.0,
             "tonneco2e": 1000.0, "t co2e": 1000.0, "tonnesco2e": 1000.0}
    source = "".join(from_unit.lower().split())
    target = "".join(to_unit.lower().split())
    if source not in units or target not in units:
        raise ValueError("Supported emissions units are kg CO2e and t CO2e.")
    return amount * units[source] / units[target]


def _calculate(consumption: float, factor: float, factor_unit: str,
               consumption_unit: str, label: str) -> dict[str, Any]:
    qty = _finite_nonnegative(consumption, f"{label} consumption")
    factor_value = _finite_nonnegative(factor, "Emission factor")
    mass_multiplier, denominator = _factor_mass_unit(factor_unit)
    if not isinstance(consumption_unit, str) or not consumption_unit.strip():
        raise ValueError("Consumption unit is required.")
    unit_key = consumption_unit.strip().lower()
    canonical_input = _UNIT_ALIASES.get(unit_key)
    if canonical_input is None or canonical_input != denominator:
        raise ValueError(
            f"Incompatible units: consumption is {consumption_unit!r}, "
            f"but factor denominator is {denominator!r}."
        )
    return {
        "emissions": qty * factor_value * mass_multiplier,
        "unit": "kg CO2e",
        "assumptions": [
            f"{label} consumption expressed in {canonical_input}.",
            f"Emission factor applied as {factor_unit}.",
            "This calculation does not verify the factor's source or regulatory applicability.",
        ],
    }


def calculate_scope_1(fuel_type: str, fuel_consumption: float,
                      consumption_unit: str, emission_factor: float | None,
                      emission_factor_unit: str | None) -> dict[str, Any]:
    if not isinstance(fuel_type, str) or not fuel_type.strip():
        raise ValueError("Fuel type is required.")
    if emission_factor is None or emission_factor_unit is None:
        raise ValueError("A documented Scope 1 emission factor and unit are required.")
    result = _calculate(fuel_consumption, emission_factor, emission_factor_unit,
                        consumption_unit, "Scope 1")
    result["fuel_type"] = fuel_type.strip()
    return result


def calculate_scope_2(electricity_kwh: float, grid_emission_factor: float | None,
                      grid_emission_factor_unit: str | None) -> dict[str, Any]:
    if grid_emission_factor is None or grid_emission_factor_unit is None:
        raise ValueError("A documented grid emission factor and unit are required.")
    result = _calculate(electricity_kwh, grid_emission_factor,
                        grid_emission_factor_unit, "kWh", "Scope 2")
    result["electricity_consumption_kwh"] = float(electricity_kwh)
    return result


def calculate_total_emissions(scope_1_kg_co2e: float,
                             scope_2_kg_co2e: float) -> dict[str, Any]:
    scope_1 = _finite_nonnegative(scope_1_kg_co2e, "Scope 1 emissions")
    scope_2 = _finite_nonnegative(scope_2_kg_co2e, "Scope 2 emissions")
    return {
        "scope_1": scope_1, "scope_2": scope_2,
        "total": scope_1 + scope_2, "unit": "kg CO2e",
        "total_tco2e": convert_emissions(scope_1 + scope_2, "kg CO2e", "t CO2e"),
        "assumptions": ["Scope 1 and Scope 2 inputs are in kg CO2e.",
                        "Scopes are added without offsets or avoided emissions."],
    }


def calculate_avoided_emissions(energy_kwh: float, grid_factor: float | None,
                                grid_factor_unit: str | None) -> dict[str, Any]:
    """Estimate avoided emissions; not a carbon-credit issuance calculation."""
    if grid_factor is None or grid_factor_unit is None:
        raise ValueError("A documented grid emission factor and unit are required.")
    result = _calculate(energy_kwh, grid_factor, grid_factor_unit, "kWh", "Avoided emissions")
    result["tco2e"] = convert_emissions(result["emissions"], "kg CO2e", "t CO2e")
    result["assumptions"].extend([
        "Renewable generation displaces grid electricity one-for-one.",
        "This is an estimate and does not establish carbon-credit issuance.",
    ])
    return result
