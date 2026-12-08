import json
import tempfile
import unittest
from pathlib import Path

from modules.regulatory_mapping import map_regulatory_target, validate_registry


REGISTRY = Path(__file__).resolve().parents[1] / "data" / "benchmarks" / "ccts_targets.json"
ENTITY = "JK Cement, Muddapur, Distt. Bagalkot, Karnataka-587122"


def mapped(**overrides):
    values = {
        "sector": "Cement",
        "entity_name": ENTITY,
        "registration_number": "CMTOE001KA",
        "product": "Portland Pozzolana Cement",
        "production_unit": "tonne",
        "compliance_year": "2025-26",
    }
    values.update(overrides)
    return map_regulatory_target(**values)


class RegulatoryMappingTests(unittest.TestCase):
    def test_verified_exact_entity_product_and_year(self):
        result = mapped()
        self.assertEqual(result["status"], "VERIFIED_MATCH")
        self.assertEqual(result["applicable_target"], 0.4440)
        self.assertEqual(result["applicable_notification"], "G.S.R. 739(E)")

    def test_second_verified_entity_maps(self):
        result = mapped(
            entity_name=("Dalmia Cement Bharat Limited, Belgaum, Vill Yadwad, P.O. Yadwad, "
                         "District Belgaum, Karnataka-591136"),
            registration_number="CMTOE002KA",
        )
        self.assertEqual(result["status"], "VERIFIED_MATCH")
        self.assertEqual(result["applicable_target"], 0.4878)

    def test_incorrect_entity_does_not_match_by_sector(self):
        self.assertEqual(mapped(entity_name="JK Cement, another plant")["status"], "ENTITY_NOT_FOUND")

    def test_wrong_registration_does_not_fall_back_to_name(self):
        self.assertEqual(mapped(registration_number="CMTOE999KA")["status"], "ENTITY_NOT_FOUND")

    def test_missing_registration_can_match_exact_official_name(self):
        self.assertEqual(mapped(registration_number=None)["status"], "VERIFIED_MATCH")

    def test_conflicting_registration_and_name_rejected(self):
        result = mapped(
            entity_name="Dalmia Cement Bharat Limited, Belgaum, Vill Yadwad, P.O. Yadwad, District Belgaum, Karnataka-591136"
        )
        self.assertEqual(result["status"], "ENTITY_NOT_FOUND")

    def test_wrong_product_is_rejected(self):
        self.assertEqual(mapped(product="Ordinary Portland Cement")["status"], "PRODUCT_MISMATCH")

    def test_wrong_production_unit_is_rejected(self):
        self.assertEqual(mapped(production_unit="kg")["status"], "PRODUCT_MISMATCH")

    def test_wrong_year_is_rejected(self):
        self.assertEqual(mapped(compliance_year="2024-25")["status"], "YEAR_NOT_APPLICABLE")

    def test_unloaded_sector_has_no_inferred_sector_target(self):
        self.assertEqual(mapped(sector="Iron and Steel")["status"], "TARGET_UNAVAILABLE")

    def test_secondary_aluminium_gazette_hierarchy_alias(self):
        result = mapped(
            sector="Secondary Aluminium",
            entity_name=("Hindalco Industries Limited, Plot No. 2, MIDC Taloja, A.V, Navi Mumbai, "
                         "Dist Raigad, Maharashtra-410208"),
            registration_number="ALMOE014MH",
            product="Secondary Aluminium",
        )
        self.assertEqual(result["status"], "VERIFIED_MATCH")
        self.assertEqual(result["applicable_target"], 1.3304)

    def test_current_textile_schedule_has_no_2025_26_target_for_loaded_row(self):
        result = mapped(
            sector="Textile",
            entity_name="L.S.Mills Ltd., 'B', B unit, Cumbum road, Muthu Thevandatty, Theni, Dist. Madurai, Tamil Nadu",
            registration_number="TXTOE001TN",
            product="Textile spinning equivalent product",
            compliance_year="2026-27",
        )
        self.assertEqual(result["status"], "VERIFIED_MATCH")
        self.assertEqual(result["applicable_notification"], "G.S.R. 794(E)")
        prior_year = mapped(
            sector="Textile",
            entity_name="L.S.Mills Ltd., 'B', B unit, Cumbum road, Muthu Thevandatty, Theni, Dist. Madurai, Tamil Nadu",
            registration_number="TXTOE001TN",
            product="Textile spinning equivalent product",
            compliance_year="2025-26",
        )
        self.assertEqual(prior_year["status"], "YEAR_NOT_APPLICABLE")

    def test_refinery_target_uses_gsr_794_current_row(self):
        result = mapped(
            sector="Petroleum Refinery",
            entity_name=("Bharat Petroleum Corporation Ltd - Bina Refinery, Post BPCL Residential Complex, "
                         "Bina, Dist. Sagar, Madhya Pradesh-470124"),
            registration_number="REFOE001MP",
            product="Crude throughput normalized by NRGF",
            production_unit="MBBLS/NRGF",
            compliance_year="2026-27",
        )
        self.assertEqual(result["status"], "VERIFIED_MATCH")
        self.assertEqual(result["applicable_target"], 6.3846)
        self.assertEqual(result["applicable_notification"], "G.S.R. 794(E)")

    def test_missing_inputs_are_reported(self):
        self.assertEqual(mapped(entity_name=None)["status"], "INSUFFICIENT_INFORMATION")

    def test_registry_structure(self):
        self.assertEqual(validate_registry(), [])

    def test_multiple_unsuperseded_conflicts_are_not_selected(self):
        source = json.loads(REGISTRY.read_text(encoding="utf-8"))
        duplicate = dict(source["records"][0], record_id="conflicting-version", target_gei=0.443)
        source["records"].append(duplicate)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            path.write_text(json.dumps(source), encoding="utf-8")
            result = mapped(registry_path=path)
        self.assertEqual(result["status"], "MULTIPLE_MATCHES")

    def test_superseded_record_is_not_selected(self):
        source = json.loads(REGISTRY.read_text(encoding="utf-8"))
        prior = dict(source["records"][0], record_id="old-target")
        current = dict(source["records"][0], record_id="new-target", target_gei=0.443,
                       supersedes_record_id="old-target")
        source["records"] = [prior, current]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            path.write_text(json.dumps(source), encoding="utf-8")
            result = mapped(registry_path=path)
        self.assertEqual(result["status"], "VERIFIED_MATCH")
        self.assertEqual(result["applicable_target"], 0.443)

    def test_matching_but_unverified_source_is_not_returned_as_target(self):
        source = json.loads(REGISTRY.read_text(encoding="utf-8"))
        source["records"][0]["verification_status"] = "draft"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            path.write_text(json.dumps(source), encoding="utf-8")
            result = mapped(registry_path=path)
        self.assertEqual(result["status"], "TARGET_NOT_VERIFIED")
        self.assertIsNone(result["applicable_target"])


if __name__ == "__main__":
    unittest.main()
