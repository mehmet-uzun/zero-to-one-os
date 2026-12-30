#!/usr/bin/env python3
"""Tests for audit_claim_citations.py: python3 test_audit_claim_citations.py

Characterization of the template audit plus the rule that a claim may call a
figure "validated" only with two or more independent sources.
"""
from __future__ import annotations

import csv
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audit_claim_citations as ac  # noqa: E402

ASSETS = os.path.join(HERE, "..", "assets")


def rows(name: str) -> list[dict]:
    with open(os.path.join(ASSETS, name), encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def claims_with(text: str, source_ids: str) -> list[dict]:
    claims = rows("claims_ledger_template.csv")
    claims[0] = dict(claims[0], claim_text=text, source_ids=source_ids)
    return claims


def extra_source(source_id: str, publisher: str, producer: str | None = None) -> dict:
    base = dict(rows("source_ledger_template.csv")[0])
    base.update(source_id=source_id, publisher=publisher)
    if producer is not None:
        base["original_producer"] = producer
    return base


class CharacterizationTests(unittest.TestCase):
    def test_template_passes(self):
        report = ac.audit(rows("claims_ledger_template.csv"), rows("source_ledger_template.csv"))
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["claim_count"], 3)
        self.assertEqual(report["errors"], [])

    def test_missing_source_is_an_error(self):
        report = ac.audit(claims_with("A count.", "S-999"), rows("source_ledger_template.csv"))
        self.assertFalse(report["valid"])


class ValidatedWordTests(unittest.TestCase):
    def test_single_source_cannot_be_validated(self):
        report = ac.audit(
            claims_with("The establishment count is validated.", "S-001"),
            rows("source_ledger_template.csv"),
        )
        self.assertFalse(report["valid"])
        self.assertTrue(any("validated" in e for e in report["errors"]))

    def test_turkish_word_is_covered(self):
        report = ac.audit(
            claims_with("Kurum sayisi doğrulanmış bir rakamdir.", "S-001"),
            rows("source_ledger_template.csv"),
        )
        self.assertFalse(report["valid"])

    def test_same_publisher_counts_once(self):
        report = ac.audit(
            claims_with("The count is validated by two tables.", "S-001;S-002"),
            rows("source_ledger_template.csv"),
        )
        self.assertFalse(report["valid"])
        self.assertTrue(any("independent" in e for e in report["errors"]))

    def test_two_independent_publishers_pass(self):
        sources = rows("source_ledger_template.csv") + [extra_source("S-010", "Other Statistics Office")]
        report = ac.audit(claims_with("The count is validated.", "S-001;S-010"), sources)
        self.assertTrue(report["valid"], report["errors"])

    def test_shared_original_producer_counts_once(self):
        sources = rows("source_ledger_template.csv") + [
            extra_source("S-010", "Aggregator A", producer="Census Office"),
            extra_source("S-011", "Aggregator B", producer="Census Office"),
        ]
        report = ac.audit(claims_with("The count is validated.", "S-010;S-011"), sources)
        self.assertFalse(report["valid"])

    def test_negation_and_unvalidated_are_allowed(self):
        for text in ("This figure is not validated.", "An unvalidated estimate."):
            report = ac.audit(claims_with(text, "S-001"), rows("source_ledger_template.csv"))
            self.assertTrue(report["valid"], (text, report["errors"]))


if __name__ == "__main__":
    unittest.main()
