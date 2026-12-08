import unittest

from modules.ccts_compliance import calculate_ccts_gei
from modules.regulatory_mapping import map_regulatory_target


ENTITY = "JK Cement, Muddapur, Distt. Bagalkot, Karnataka-587122"
METHOD = "BEE Detailed Procedure for Compliance Mechanism under CCTS, 22 May 2026, sections 3.4 and Annexure II."


def matching_target(year="2025-26"):
    return map_regulatory_target(
        sector="Cement",
        entity_name=ENTITY,
        registration_number="CMTOE001KA",
        product="Portland Pozzolana Cement",
        production_unit="tonne",
        compliance_year=year,
    )


def calculate(**overrides):
    values = {
        "mapping_result": matching_target(),
        # Synthetic facility test data only; not observed or reported facility data.
        "emissions_components": {
            "direct_energy_tco2e": 3500,
            "indirect_energy_tco2e": 500,
            "process_tco2e": 250,
        },
        "emissions_verification_status": "verified",
        "equivalent_product_output": 10000,
        "product_unit": "tonne",
        "compliance_year": "2025-26",
        "methodology_reference": METHOD,
    }
    values.update(overrides)
    return calculate_ccts_gei(**values)


class CCTSComplianceTests(unittest.TestCase):
    def test_synthetic_valid_surplus(self):
        result = calculate()
        self.assertAlmostEqual(result["facility_gei"], 0.4)
        self.assertEqual(result["performance_gap_type"], "estimated_surplus")
        self.assertAlmostEqual(result["estimated_performance_gap_tco2e"], 440)
        self.assertEqual(result["excluded_process_emissions_tco2e"], 250)
        self.assertIsNone(result["certificate_quantity"])

    def test_synthetic_valid_shortfall(self):
        result = calculate(emissions_components={
            "direct_energy_tco2e": 4500,
            "indirect_energy_tco2e": 500,
            "process_tco2e": 100,
        })
        self.assertAlmostEqual(result["facility_gei"], 0.5)
        self.assertEqual(result["performance_gap_type"], "estimated_shortfall")
        self.assertAlmostEqual(result["estimated_performance_gap_tco2e"], 560)

    def test_process_emissions_are_not_counted_for_current_trajectory(self):
        first = calculate(emissions_components={"direct_energy_tco2e": 3500, "indirect_energy_tco2e": 500,
                                                "process_tco2e": 0})
        second = calculate(emissions_components={"direct_energy_tco2e": 3500, "indirect_energy_tco2e": 500,
                                                 "process_tco2e": 9000})
        self.assertEqual(first["facility_gei"], second["facility_gei"])

    def test_zero_production_rejected(self):
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            calculate(equivalent_product_output=0)

    def test_negative_energy_input_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            calculate(emissions_components={"direct_energy_tco2e": -1, "indirect_energy_tco2e": 1})

    def test_missing_boundary_component_rejected(self):
        with self.assertRaisesRegex(ValueError, "Missing applicable"):
            calculate(emissions_components={"direct_energy_tco2e": 10})

    def test_generic_scope_totals_are_not_a_boundary_proxy(self):
        with self.assertRaisesRegex(ValueError, "Missing applicable"):
            calculate(emissions_components={"scope1_tco2e": 10, "scope2_tco2e": 10})

    def test_unverified_input_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be marked verified"):
            calculate(emissions_verification_status="estimated")

    def test_target_unavailable_mapping_rejected(self):
        mapping = map_regulatory_target("Iron and Steel", "Example", None, "Crude Steel", "tonne", "2025-26")
        with self.assertRaisesRegex(ValueError, "VERIFIED_MATCH"):
            calculate(mapping_result=mapping)

    def test_wrong_compliance_year_rejected(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            calculate(compliance_year="2026-27")

    def test_wrong_product_output_unit_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be supplied in tonnes"):
            calculate(product_unit="kg")

    def test_wrong_target_unit_rejected(self):
        mapping = matching_target()
        mapping["matching_entity"]["gei_unit"] = "kgCO2e/tonne"
        with self.assertRaisesRegex(ValueError, "Unsupported target GEI unit"):
            calculate(mapping_result=mapping)

    def test_adjustment_not_implemented_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "adjustments are not implemented"):
            calculate(emissions_components={
                "direct_energy_tco2e": 3500,
                "indirect_energy_tco2e": 500,
                "exported_power_adjustment_tco2e": 10,
            })

    def test_methodology_reference_required(self):
        with self.assertRaisesRegex(ValueError, "methodology reference is required"):
            calculate(methodology_reference=" ")


if __name__ == "__main__":
    unittest.main()
