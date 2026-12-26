import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/config"))

from jsonschema import Draft202012Validator  # noqa: E402

from validate_config import annotation_errors, check, load, schema_errors, secret_names  # noqa: E402

BRANDING = load(ROOT / "config/schemas/branding.schema.json")
COMPANY = load(ROOT / "config/schemas/company.schema.json")
PROFILE = load(ROOT / "config/company-profiles/numanovic/company.json")


class ConfigurationTests(unittest.TestCase):
    def refuse(self, schema, base, path, value):
        document = copy.deepcopy(base)
        *parents, last = path.split("/")
        node = document
        for key in parents:
            node = node.setdefault(key, {})
        node[last] = value
        self.assertTrue(schema_errors(schema, document), json.dumps(document))

    def test_repository_configuration_is_valid(self):
        self.assertEqual(check(ROOT), [])

    def test_shared_cases_mean_what_they_say(self):
        """The same file is run against the evaluator of the prototype."""
        for case in load(ROOT / "tools/config/tests/schema-cases.json"):
            for expected, documents in ((True, case["valid"]), (False, case["invalid"])):
                for document in documents:
                    with self.subTest(case=case["name"], document=document):
                        self.assertEqual(Draft202012Validator(case["schema"]).is_valid(document), expected)

    def test_bad_branding_is_refused(self):
        base = {"schemaVersion": 1, "profileId": "demo"}
        self.assertEqual(schema_errors(BRANDING, base), [])
        for path, value in [("palette/primary", "purple"), ("assets/icon", "../secret.svg"), ("assets/icon", "x/run.exe"),
                            ("website", "http://example.com"), ("vatRate", 20), ("schemaVersion", 2)]:
            with self.subTest(path=path, value=value):
                self.refuse(BRANDING, base, path, value)

    def test_bad_company_is_refused(self):
        for path, value in [("regional/functionalCurrency", "dinar"), ("operational/inventoryValuation", "guess"),
                            ("integrations/fiscalization/credential", "1234"), ("integrations/fiscalization/pin", "1234"),
                            ("operational/warehousePolicy/allowNegativeStock", "yes"), ("regional/fiscalYearStart", "13-01")]:
            with self.subTest(path=path):
                self.refuse(COMPANY, PROFILE, path, value)

    def test_secret_reference_is_allowed_but_secret_is_not(self):
        document = {**PROFILE, "integrations": {"eInvoicing": {"environment": "sandbox", "credential": "secret://numanovic/sef-sandbox"}}}
        self.assertEqual(schema_errors(COMPANY, document), [])
        self.assertEqual(len(secret_names({"a": [{"apiKey": "x"}], "smartCardPin": "1", "pricingPolicy": "x"})), 2)

    def test_wrong_change_class_is_reported(self):
        broken = copy.deepcopy(COMPANY)
        broken["properties"]["identity"]["x-change"] = "aproval"
        broken["x-required-for-activation"].append("/identity/nothing")
        self.assertEqual(len(annotation_errors(broken)), 2)


if __name__ == "__main__":
    unittest.main()
