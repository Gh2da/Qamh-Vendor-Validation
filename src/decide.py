import json
from datetime import datetime, timezone
from pathlib import Path

from src.lookup_tool import lookup_vendor
from src.schema import SupplierData
from src.validators import (
    normalize_iban,
    normalize_mobile,
    normalize_tax_id,
    validate_required_fields,
    validate_tax_id,
    validate_commercial_register,
    validate_iban,
    validate_bank_name,
    validate_mobile,
    validate_email,
    check_free_email_domain,
    validate_category,
    validate_conflicts,
)
from src.vendor_lookup import (
    check_existing_tax_id,
    check_duplicate_iban,
    check_possible_duplicate_name,
)


ROOT = Path(__file__).resolve().parent.parent


def exact_reason(reason: str) -> str:
    if reason.startswith("MISSING_FIELD: "):
        return "MISSING_FIELD:" + reason.split(":", 1)[1].strip()
    if reason.startswith("INCONSISTENT_DATA: "):
        return "INCONSISTENT_DATA:" + reason.split(":", 1)[1].strip()
    return reason


def normalize_supplier(supplier: SupplierData) -> dict:
    return {
        "legal_name": supplier.legal_name,
        "trade_name": supplier.trade_name,
        "tax_id": normalize_tax_id(supplier.tax_id) if supplier.tax_id else None,
        "cr_number": "".join(supplier.cr_number.split()) if supplier.cr_number else None,
        "cr_office": supplier.cr_office,
        "category": supplier.category,
        "products": supplier.products,
        "street_address": supplier.street_address,
        "city": supplier.city,
        "governorate": supplier.governorate,
        "contact_name": supplier.contact_name,
        "contact_role": supplier.contact_role,
        "contact_mobile": normalize_mobile(supplier.contact_mobile)
        if supplier.contact_mobile else None,
        "contact_email": supplier.contact_email,
        "bank_name": supplier.bank_name,
        "iban": normalize_iban(supplier.iban) if supplier.iban else None,
        "payment_terms": supplier.payment_terms,
    }


def decide_supplier(registration_id: str, source_file: str,
                    supplier: SupplierData, prompt_version: str,
                    model: str, approved_tax_ids: set[str],
                    requests: int = 0, input_tokens: int = 0,
                    output_tokens: int = 0, cost_usd: float = 0.0) -> dict:
    from src.vendor_lookup import load_vendor_master

    vendors = load_vendor_master()
    reasons = []
    warnings = []
    matches = []

    reasons.extend(validate_required_fields(supplier))
    reasons.extend(validate_tax_id(supplier))
    reasons.extend(validate_commercial_register(supplier))
    reasons.extend(validate_iban(supplier))
    reasons.extend(validate_bank_name(supplier))
    reasons.extend(validate_mobile(supplier))
    reasons.extend(validate_email(supplier))
    warnings.extend(check_free_email_domain(supplier))
    reasons.extend(validate_category(supplier))
    reasons.extend(validate_conflicts(supplier))

    tax_id = normalize_tax_id(supplier.tax_id) if supplier.tax_id else ""
    iban = normalize_iban(supplier.iban) if supplier.iban else ""
    if tax_id:
        tax_errors, tax_matches = check_existing_tax_id(tax_id, vendors)
        reasons.extend(tax_errors)
        tax_results = lookup_vendor(tax_id=tax_id)
        by_id = {row["vendor_id"]: row for row in tax_results}
        for error in tax_errors:
            rule = {
                "DUPLICATE_TAX_ID": "R9a",
                "REACTIVATE_EXISTING": "R9b",
                "VENDOR_BLOCKED": "R9c",
            }.get(error)
            for vendor in check_existing_tax_id(tax_id, vendors)[1]:
                if vendor:
                    row = by_id.get(vendor)
                    status = row["status"] if row else next(
                        (v["status"] for v in vendors if v["vendor_id"] == vendor),
                        None,
                    )
                    matches.append({"rule": rule, "vendor_id": vendor, "status": status})

    if iban and tax_id:
        iban_errors, iban_matches = check_duplicate_iban(iban, tax_id, vendors)
        reasons.extend(iban_errors)
        for vendor_id in dict.fromkeys(iban_matches):
            status = next((v["status"] for v in vendors if v["vendor_id"] == vendor_id), None)
            matches.append({"rule": "R9d", "vendor_id": vendor_id, "status": status})

    if supplier.legal_name and tax_id:
        name_errors, name_matches = check_possible_duplicate_name(
            supplier.legal_name, supplier.trade_name, tax_id, vendors)
        warnings.extend(name_errors)
        for vendor_id in dict.fromkeys(name_matches):
            status = next((v["status"] for v in vendors if v["vendor_id"] == vendor_id), None)
            matches.append({"rule": "R9e", "vendor_id": vendor_id, "status": status})

    if tax_id and tax_id in approved_tax_ids:
        reasons.append("DUPLICATE_IN_BATCH")
        matches.append({"rule": "R10", "registration_id":
                        approved_tax_ids_by_registration(tax_id, approved_tax_ids)})

    if supplier.suspicious_instructions:
        warnings.append("SUSPICIOUS_INSTRUCTION")

    # Preserve every code once while retaining first-seen order.
    reasons = list(dict.fromkeys(exact_reason(reason) for reason in reasons))
    warnings = list(dict.fromkeys(warnings))

    decision = "rejected" if reasons else "approved"
    record = {
        "registration_id": registration_id,
        "source_file": source_file,
        "decision": decision,
        "reasons": reasons,
        "warnings": warnings,
        "matches": matches,
        "supplier": normalize_supplier(supplier),
        "prompt_version": prompt_version,
        "model": model,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }
    return record


def approved_tax_ids_by_registration(tax_id: str, approved_tax_ids: set[str]) -> str:
    # Replaced by the main loop; retained only for backward-compatible callers.
    return "REG-000"


def write_decision(record: dict, base_dir: Path | None = None) -> Path:
    base_dir = base_dir or ROOT
    folder = "approved" if record["decision"] == "approved" else "rejected"
    output_dir = base_dir / "out" / folder
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{record['registration_id']}.json"
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False),
                    encoding="utf-8")
    return path
