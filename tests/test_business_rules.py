"""Portable fixtures and revision hashes shared by the framework and workbench."""

import hashlib
import json

import pytest

from schema_subset import _validate
from terp_spec import spec_dir


def load(name):
    return json.loads((spec_dir() / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["rules-declaration", "rules-examples", "rules-approvals"])
def test_rule_contract_fixtures(name):
    schema = load(f"{name}.schema.json")
    for case in load(f"{name}.fixtures.json"):
        errors = _validate(case["document"], schema, "root")
        if case["valid"]:
            assert not errors, (case["name"], errors)
        else:
            assert any(case["errorContains"] in error for error in errors), (case["name"], errors)


def test_quote_fixture_revisions_and_approvals_agree():
    revisions = {}
    for subject, file, field in [
        ("rule", "rules-declaration", "rules"), ("example", "rules-examples", "examples")
    ]:
        for case in load(f"{file}.fixtures.json"):
            if not case["valid"]:
                continue
            seen = set()
            records = case["document"][field]
            for record in records:
                payload = dict(record)
                digest = payload.pop("contentHash")
                envelope = {"schemaVersion": 1, "subject": subject, "record": payload}
                encoded = json.dumps(envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                assert digest == "sha256:" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()
                assert record["id"] not in seen
                seen.add(record["id"])
                revisions[subject, record["id"]] = digest
                if subject == "example":
                    assert ("rule", record["ruleId"]) in revisions
            if subject == "rule":
                bound = {r["id"]: r["contentHash"] for r in records}
                for record in records:
                    for dep, digest in record["dependencies"].items():
                        assert bound[dep] == digest

    for case in load("rules-approvals.fixtures.json"):
        if case["valid"]:
            for approval in case["document"]["approvals"]:
                assert approval["contentHash"] == revisions[approval["subject"], approval["id"]]
