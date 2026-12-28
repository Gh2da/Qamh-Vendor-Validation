from src.vendor_lookup import (
    load_vendor_master,
    find_vendors_by_tax_id,
    find_vendors_by_iban,
    normalize_vendor_name,
)
from difflib import SequenceMatcher


def lookup_vendor(tax_id: str | None = None, iban: str | None = None,
                  name: str | None = None) -> list[dict]:
    """Look up a supplier by normalized tax ID, IBAN, or name."""
    vendors = load_vendor_master()
    matches: dict[str, dict] = {}

    if tax_id:
        for vendor in find_vendors_by_tax_id(tax_id, vendors):
            matches[vendor["vendor_id"]] = vendor
    if iban:
        for vendor in find_vendors_by_iban(iban, vendors):
            matches[vendor["vendor_id"]] = vendor
    if name:
        normalized_name = normalize_vendor_name(name)
        for vendor in vendors:
            for candidate in (vendor["legal_name"], vendor["trade_name"]):
                if not candidate:
                    continue
                candidate_name = normalize_vendor_name(candidate)
                if normalized_name == candidate_name or SequenceMatcher(
                        None, normalized_name, candidate_name).ratio() >= 0.90:
                    matches[vendor["vendor_id"]] = vendor
                    break

    return [
        {
            "vendor_id": vendor["vendor_id"],
            "legal_name": vendor["legal_name"],
            "status": vendor["status"],
        }
        for vendor in matches.values()
    ]


LOOKUP_TOOL_DECLARATION = {
    "name": "lookup_vendor",
    "description": "Search the existing vendor master by tax ID, IBAN, or supplier name.",
    "parameters": {
        "type": "object",
        "properties": {
            "tax_id": {"type": "string"},
            "iban": {"type": "string"},
            "name": {"type": "string"},
        },
    },
}
