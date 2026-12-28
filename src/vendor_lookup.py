import csv
import re
from pathlib import Path
from src.validators import (
    normalize_tax_id,
    normalize_iban
)
from difflib import SequenceMatcher


def load_vendor_master() -> list[dict]:
    """Load all existing vendors from the master CSV file."""

    project_root = Path(__file__).resolve().parent.parent
    file_path = project_root / "data" / "vendor_master.csv"

    with open(file_path, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        vendors = list(reader)

    return vendors


def find_vendors_by_tax_id(
    tax_id: str,
    vendors: list[dict]
) -> list[dict]:
    """Find all vendors matching the normalized tax ID."""

    normalized_tax_id = normalize_tax_id(tax_id)

    matches = []

    for vendor in vendors:
        vendor_tax_id = normalize_tax_id(vendor["tax_id"])

        if vendor_tax_id == normalized_tax_id:
            matches.append(vendor)

    return matches


def check_existing_tax_id(
    tax_id: str,
    vendors: list[dict]
) -> tuple[list[str], list[str]]:
    """Check whether a tax ID belongs to an existing vendor."""

    matches = find_vendors_by_tax_id(tax_id, vendors)

    errors = []
    matched_vendor_ids = []

    for vendor in matches:
        status = vendor["status"].strip().casefold()

        matched_vendor_ids.append(vendor["vendor_id"])

        if status == "active":
            errors.append("DUPLICATE_TAX_ID")

        elif status == "inactive":
            errors.append("REACTIVATE_EXISTING")

        elif status == "blocked":
            errors.append("VENDOR_BLOCKED")

    return errors, matched_vendor_ids


def find_vendors_by_iban(
    iban: str,
    vendors: list[dict]
) -> list[dict]:
    """Find all vendors matching the normalized IBAN."""

    normalized_iban = normalize_iban(iban)

    matches = []

    for vendor in vendors:
        vendor_iban = normalize_iban(vendor["iban"])

        if vendor_iban == normalized_iban:
            matches.append(vendor)

    return matches


def check_duplicate_iban(
    iban: str,
    tax_id: str,
    vendors: list[dict]
) -> tuple[list[str], list[str]]:
    """Check whether an IBAN belongs to a vendor with a different tax ID."""

    normalized_tax_id = normalize_tax_id(tax_id)
    matches = find_vendors_by_iban(iban, vendors)

    errors = []
    matched_vendor_ids = []

    for vendor in matches:
        vendor_tax_id = normalize_tax_id(vendor["tax_id"])

        if vendor_tax_id != normalized_tax_id:
            errors.append("DUPLICATE_IBAN")
            matched_vendor_ids.append(vendor["vendor_id"])

    return errors, matched_vendor_ids


def normalize_vendor_name(name: str) -> str:
    """Normalize a vendor name for similarity matching."""

    name = name.lower()

    # Remove S.A.E. before replacing punctuation
    name = re.sub(r"\bs\s*\.?\s*a\s*\.?\s*e\.?\b", " ", name)

    # Replace punctuation and hyphens with spaces
    name = re.sub(r"[^\w\s]", " ", name)
    name = name.replace("_", " ")

    removable_words = {
        "sae", "llc", "co", "company",
        "trading", "for", "el", "al",
        "and"
    }

    words = name.split()

    words = [
        word for word in words
        if word not in removable_words
    ]

    return " ".join(words)


def check_possible_duplicate_name(
    legal_name: str,
    trade_name: str | None,
    tax_id: str,
    vendors: list[dict]
) -> tuple[list[str], list[str]]:
    """Find vendors with similar names but different tax IDs."""

    normalized_tax_id = normalize_tax_id(tax_id)

    supplier_names = [
        normalize_vendor_name(name)
        for name in [legal_name, trade_name]
        if name and name.strip()
    ]

    errors = []
    matched_vendor_ids = []

    for vendor in vendors:
        vendor_tax_id = normalize_tax_id(vendor["tax_id"])

        # Skip vendors with the same tax ID
        if vendor_tax_id == normalized_tax_id:
            continue

        vendor_names = [
            normalize_vendor_name(name)
            for name in [vendor["legal_name"], vendor["trade_name"]]
            if name and name.strip()
        ]

        is_similar = False

        for supplier_name in supplier_names:
            for vendor_name in vendor_names:
                similarity = SequenceMatcher(
                    None,
                    supplier_name,
                    vendor_name
                ).ratio()

                if similarity >= 0.90:
                    is_similar = True
                    break

            if is_similar:
                break

        if is_similar:
            errors.append("POSSIBLE_DUPLICATE_NAME")
            matched_vendor_ids.append(vendor["vendor_id"])

    return errors, matched_vendor_ids