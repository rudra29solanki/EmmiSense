import unittest

from modules.emissions import (
    calculate_avoided_emissions,
    calculate_scope_1,
    calculate_scope_2,
    calculate_total_emissions,
    convert_emissions,
)


class EmissionsTests(unittest.TestCase):
 def test_scope_1_and_mass_unit_conversion(self):
    result = calculate_scope_1("diesel", 10, "L", 2.5, "kg CO2e/L")
    self.assertEqual(result["emissions"], 25)
    self.assertEqual(convert_emissions(2500, "kg CO2e", "t CO2e"), 2.5)


 def test_scope_2_and_total(self):
    result = calculate_scope_2(1000, 0.7, "kg CO2e/kWh")
    self.assertEqual(result["emissions"], 700)
    total = calculate_total_emissions(25, result["emissions"])
    self.assertEqual(total["total"], 725)
    self.assertEqual(total["total_tco2e"], 0.725)


 def test_tonnes_factor_is_returned_as_kg(self):
    self.assertEqual(calculate_scope_1("fuel", 2, "tonnes", 1, "t CO2e/tonne")["emissions"], 2000)


 def test_rejects_invalid_inputs(self):
    for quantity, factor in [(-1, 1), (1, -1), (float("nan"), 1)]:
        with self.assertRaises(ValueError):
            calculate_scope_1("diesel", quantity, "L", factor, "kg CO2e/L")


 def test_rejects_missing_factor_and_incompatible_units(self):
    with self.assertRaisesRegex(ValueError, "required"):
        calculate_scope_2(100, None, "kg CO2e/kWh")
    with self.assertRaisesRegex(ValueError, "Incompatible"):
        calculate_scope_1("diesel", 1, "kg", 2, "kg CO2e/L")
    with self.assertRaisesRegex(ValueError, "Consumption unit"):
        calculate_scope_1("diesel", 1, None, 2, "kg CO2e/L")


 def test_avoided_emissions_is_an_estimate(self):
    result = calculate_avoided_emissions(100, 0.7, "kg CO2e/kWh")
    self.assertAlmostEqual(result["tco2e"], 0.07)
    self.assertTrue(any("does not establish carbon-credit issuance" in item for item in result["assumptions"]))


if __name__ == "__main__":
    unittest.main()
