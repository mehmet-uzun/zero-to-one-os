#!/usr/bin/env python3
"""Audit local document/record register metadata without opening evidence files.

Optional sections extend the register for electronic records and signatures:
``metadata.numbering_pattern`` (a regular expression every document ID must match),
``documents[].approval.signature`` (method and, for electronic signatures, the
signature manifestation), and ``electronic_systems[]`` (audit-trail, identity and
validation controls of the systems that hold controlled records).
"""

from __future__ import annotations

import re
from typing import Any

from _common import (
    Review,
    finish,
    guarded_main,
    load_json,
    require_root_object,
    standard_parser,
    valid_iso_datetime,
)

SIGNATURE_METHODS = {"handwritten", "electronic"}
AUDIT_TRAIL_CONTROLS = (
    "secure_from_user_modification",
    "computer_generated",
    "time_stamped",
    "retains_previous_values",
    "captures_user_identity",
)
IDENTITY_CONTROLS = (
    "unique_user_ids",
    "no_shared_accounts",
    "session_timeout",
    "lockout_after_failed_attempts",
)

DOCUMENT_STATUSES = {"draft", "in-review", "effective", "obsolete"}
RECORD_STATUSES = {"active", "archived", "disposed"}
EXTERNAL_STATUSES = {"current", "review-due", "superseded"}


def _core(
    review: Review,
    item: dict[str, Any],
    path: str,
    *,
    require_approved: bool,
) -> None:
    review.text(item, "owner", path, max_chars=200)
    review.evidence(item, path)
    review.approval(item, path, require_approved=require_approved)
    review.source_refs(item, path)


def _numbering_pattern(review: Review, metadata: dict[str, Any] | None) -> re.Pattern[str] | None:
    if not isinstance(metadata, dict):
        return None
    raw = metadata.get("numbering_pattern")
    if raw in (None, ""):
        return None
    if not isinstance(raw, str) or len(raw) > 200:
        review.add("PATTERN_INVALID", "metadata.numbering_pattern", "must be a regex of at most 200 characters")
        return None
    try:
        return re.compile(raw)
    except re.error as exc:
        review.add("PATTERN_INVALID", "metadata.numbering_pattern", f"invalid regular expression: {exc}")
        return None


def _electronic_systems(review: Review, data: dict[str, Any]) -> set[str]:
    raw = data.get("electronic_systems")
    if raw is None:
        return set()
    systems = review.list(raw, "electronic_systems", min_items=0) or []
    ids: set[str] = set()
    for index, value in enumerate(systems):
        path = f"electronic_systems[{index}]"
        item = review.object(value, path)
        if item is None:
            continue
        identifier = review.text(item, "id", path, max_chars=120)
        if identifier:
            ids.add(identifier)
        review.text(item, "name", path, max_chars=300)
        review.text(item, "intended_use", path, max_chars=1_000)
        review.text(item, "owner", path, max_chars=200)
        trail = review.object(item.get("audit_trail"), f"{path}.audit_trail")
        if trail is not None:
            for key in AUDIT_TRAIL_CONTROLS:
                if trail.get(key) is not True:
                    review.add(
                        "AUDIT_TRAIL_CONTROL",
                        f"{path}.audit_trail.{key}",
                        "must be true and supported by validation evidence",
                    )
        identity = review.object(item.get("identity_controls"), f"{path}.identity_controls")
        if identity is not None:
            for key in IDENTITY_CONTROLS:
                if identity.get(key) is not True:
                    review.add(
                        "IDENTITY_CONTROL",
                        f"{path}.identity_controls.{key}",
                        "must be true and supported by configuration evidence",
                    )
            components = identity.get("signature_components")
            if not (isinstance(components, int) and not isinstance(components, bool) and components >= 2):
                if identity.get("biometric_signature") is not True:
                    review.add(
                        "SIGNATURE_COMPONENTS",
                        f"{path}.identity_controls.signature_components",
                        "non-biometric electronic signatures need at least two distinct components",
                    )
        if item.get("validated") is not True:
            review.add("SYSTEM_NOT_VALIDATED", f"{path}.validated", "system validation for intended use is not recorded")
        review.evidence(item, path)
        review.approval(item, path, require_approved=True)
    review.unique_ids(systems, "electronic_systems")
    return ids


def _signature(
    review: Review,
    item: dict[str, Any],
    path: str,
    system_ids: set[str],
) -> None:
    approval = item.get("approval")
    if not isinstance(approval, dict) or approval.get("status") != "approved":
        return
    signature = approval.get("signature")
    if signature is None:
        return
    sig_path = f"{path}.approval.signature"
    sig = review.object(signature, sig_path)
    if sig is None:
        return
    method = review.choice(sig, "method", SIGNATURE_METHODS, sig_path)
    if method != "electronic":
        return
    manifestation = review.object(sig.get("manifestation"), f"{sig_path}.manifestation")
    if manifestation is not None:
        review.text(manifestation, "printed_name", f"{sig_path}.manifestation", max_chars=200)
        review.text(manifestation, "meaning", f"{sig_path}.manifestation", max_chars=200)
        if not valid_iso_datetime(manifestation.get("signed_at")):
            review.add(
                "SIGNATURE_TIMESTAMP",
                f"{sig_path}.manifestation.signed_at",
                "must be an ISO 8601 date-time with time zone",
            )
    system = sig.get("system_id")
    if not isinstance(system, str) or system not in system_ids:
        review.add(
            "SIGNATURE_SYSTEM",
            f"{sig_path}.system_id",
            "must reference an electronic_systems[] entry with audit-trail evidence",
        )


def validate(data: dict[str, Any]) -> tuple[Review, dict[str, int]]:
    review = Review()

    metadata = review.object(data.get("metadata"), "metadata")
    if metadata is not None:
        review.controlled_item(metadata, "metadata", require_approved=True)
        review.text(metadata, "register_id", "metadata", max_chars=120)
        review.date(metadata, "review_date", "metadata")
    pattern = _numbering_pattern(review, metadata)
    system_ids = _electronic_systems(review, data)

    documents = review.list(data.get("documents"), "documents", min_items=1) or []
    document_ids: set[str] = set()
    for index, value in enumerate(documents):
        path = f"documents[{index}]"
        item = review.object(value, path)
        if item is None:
            continue
        identifier = review.text(item, "id", path, max_chars=120)
        if identifier:
            document_ids.add(identifier)
            if pattern is not None and not pattern.fullmatch(identifier):
                review.add(
                    "NUMBERING_MISMATCH",
                    f"{path}.id",
                    "document ID does not match metadata.numbering_pattern",
                )
        review.text(item, "title", path, max_chars=300)
        review.text(item, "document_type", path, max_chars=120)
        review.text(item, "revision", path, max_chars=80)
        status = review.choice(item, "status", DOCUMENT_STATUSES, path)
        review.text(item, "change_summary", path, max_chars=2_000)
        review.text(item, "training_impact", path, max_chars=1_000)
        _core(review, item, path, require_approved=status == "effective")
        _signature(review, item, path, system_ids)
        if status == "effective":
            review.date(item, "effective_date", path)
        if status == "obsolete":
            review.text(item, "disposition", path, max_chars=500)
            review.date(item, "obsolete_date", path)
    review.unique_ids(documents, "documents")

    for index, value in enumerate(documents):
        if not isinstance(value, dict):
            continue
        supersedes = value.get("supersedes")
        if supersedes in (None, ""):
            continue
        if not isinstance(supersedes, str) or supersedes not in document_ids:
            review.add(
                "REFERENCE_MISSING",
                f"documents[{index}].supersedes",
                "must reference another document id in this register",
            )

    records = review.list(data.get("records"), "records", min_items=1) or []
    for index, value in enumerate(records):
        path = f"records[{index}]"
        item = review.object(value, path)
        if item is None:
            continue
        review.text(item, "id", path, max_chars=120)
        review.text(item, "record_type", path, max_chars=200)
        status = review.choice(item, "status", RECORD_STATUSES, path)
        review.text(item, "retention_period", path, max_chars=300)
        review.text(item, "retention_basis", path, max_chars=1_000)
        review.text(item, "storage_and_integrity_controls", path, max_chars=2_000)
        review.text(item, "retrieval_method", path, max_chars=1_000)
        review.text(item, "disposition_method", path, max_chars=1_000)
        _core(review, item, path, require_approved=True)
        if status == "disposed":
            review.date(item, "disposition_date", path)
            review.text(item, "disposition_authorized_by", path, max_chars=200)
    review.unique_ids(records, "records")

    external = (
        review.list(
            data.get("external_sources"),
            "external_sources",
            min_items=1,
        )
        or []
    )
    for index, value in enumerate(external):
        path = f"external_sources[{index}]"
        item = review.object(value, path)
        if item is None:
            continue
        review.text(item, "id", path, max_chars=120)
        review.text(item, "title", path, max_chars=300)
        review.text(item, "publisher", path, max_chars=200)
        review.text(item, "version_or_date", path, max_chars=120)
        status = review.choice(item, "status", EXTERNAL_STATUSES, path)
        review.date(item, "last_currency_review", path)
        _core(review, item, path, require_approved=status == "current")
        if status != "current":
            review.add(
                "SOURCE_NOT_CURRENT",
                f"{path}.status",
                "source requires documented impact assessment or replacement",
            )
    review.unique_ids(external, "external_sources")

    return review, {
        "documents": len(documents),
        "electronic_systems": len(system_ids),
        "external_sources": len(external),
        "records": len(records),
    }


def main() -> int:
    parser = standard_parser(
        "Audit a bounded local document, record, and external-source register.",
        "Path to the local document-register JSON file",
    )
    args = parser.parse_args()
    data = require_root_object(load_json(args.input))
    review, metrics = validate(data)
    return finish("audit_document_records", review, args, metrics=metrics)


if __name__ == "__main__":
    guarded_main(main)
