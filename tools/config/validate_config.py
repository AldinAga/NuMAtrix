"""Check the configuration in config/ against its JSON Schemas and look for secrets.

Usage: pip install jsonschema && python tools/config/validate_config.py
"""
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
CHANGE_CLASSES = {"standard", "approval", "locked"}
SECRET_NAME = re.compile(r"password|passwd|lozinka|api_?key|token|^pin$|_pin$|Pin$|secret$", re.I)


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def schema_errors(schema: dict, document: dict) -> list[str]:
    return [f"/{'/'.join(map(str, e.absolute_path))}: {e.message}"
            for e in sorted(Draft202012Validator(schema).iter_errors(document), key=lambda e: list(map(str, e.absolute_path)))]


def secret_names(node, path="") -> list[str]:
    """Settings whose name says that they hold a secret. Only secret:// references are allowed, under other names."""
    if isinstance(node, dict):
        return [f"{path}/{k}: looks like a secret" for k in node if SECRET_NAME.search(k)] + \
               [e for k, v in node.items() for e in secret_names(v, f"{path}/{k}")]
    if isinstance(node, list):
        return [e for i, v in enumerate(node) for e in secret_names(v, f"{path}/{i}")]
    return []


def annotation_errors(schema: dict) -> list[str]:
    """The change policy trusts x-change, so a typing error there must not pass silently."""
    errors = []

    def walk(node, path):
        if isinstance(node, dict):
            if "x-change" in node and node["x-change"] not in CHANGE_CLASSES:
                errors.append(f"{path}: unknown x-change {node['x-change']}")
            for key, value in node.items():
                walk(value, f"{path}/{key}")

    walk(schema, "")
    for pointer in schema.get("x-required-for-activation", []):
        node = schema
        for key in pointer.strip("/").split("/"):
            node = node.get("properties", {}).get(key, {})
        if not node:
            errors.append(f"x-required-for-activation: {pointer} does not exist")
    return errors


def check(root: Path) -> list[str]:
    schemas = {kind: load(root / f"config/schemas/{kind}.schema.json") for kind in ("branding", "company")}
    errors = [f"company.schema.json {e}" for e in annotation_errors(schemas["company"])]
    for schema in schemas.values():
        Draft202012Validator.check_schema(schema)
    for kind, schema in schemas.items():
        for path in [root / f"config/defaults/{kind}.json", *sorted((root / "config/company-profiles").glob(f"*/{kind}.json"))]:
            document = load(path)
            name = path.relative_to(root).as_posix()
            errors += [f"{name} {e}" for e in schema_errors(schema, document) + secret_names(document)]
            if path.parent.parent.name == "company-profiles" and path.parent.name != document.get({"branding": "profileId", "company": "companyId"}[kind]):
                errors.append(f"{name}: id differs from the folder name")
    return errors


if __name__ == "__main__":
    found = check(ROOT)
    for error in found:
        print("ERROR", error)
    print(f"{len(found)} configuration errors")
    sys.exit(1 if found else 0)
