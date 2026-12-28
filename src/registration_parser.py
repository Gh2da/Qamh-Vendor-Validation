import re
import json
from pathlib import Path
from src.schema import SupplierData
from src.validators import get_bank_code, BANK_CODES

def parse_email_registration(file_path: str) -> SupplierData:
    """Extract supplier information from an email registration file."""

    content = Path(file_path).read_text(encoding="utf-8")

    data = {}

    # Extract legal name
    match = re.search(r"Legal name:\s*(.+)", content, re.IGNORECASE)
    if match:
        data["legal_name"] = match.group(1).strip()


    # Extract trade name
    match = re.search(r"Trade name:\s*(.+)", content, re.IGNORECASE)
    if match:
        data["trade_name"] = match.group(1).strip()

    # Extract tax registration number
    match = re.search(
        r"Tax registration number:\s*([\d\-]+)",
        content,
        re.IGNORECASE
    )
    if match:
        data["tax_id"] = match.group(1).strip()

    # Extract commercial register number and office
    match = re.search(
        r"Commercial register:\s*No\.\s*(\d+),\s*(.+)",
        content,
        re.IGNORECASE
    )
    if match:
        data["cr_number"] = match.group(1).strip()
        data["cr_office"] = match.group(2).strip()


    # Extract main products
    match = re.search(
        r"Main products:\s*(.+)",
        content,
        re.IGNORECASE
    )
    if match:
        data["products"] = match.group(1).strip()

    # Extract street address
    match = re.search(
        r"Address:\s*(.+)",
        content,
        re.IGNORECASE
    )
    if match:
        data["street_address"] = match.group(1).strip()


    # Extract city and governorate from address
    if data.get("street_address"):
        address_parts = [
            part.strip()
            for part in data["street_address"].split(",")
        ]

        if len(address_parts) >= 3:
            data["city"] = address_parts[-2]
            data["governorate"] = address_parts[-1]

    # Extract contact person and role
    match = re.search(
        r"Contact person:\s*(.+?),\s*(.+)",
        content,
        re.IGNORECASE
    )
    if match:
        data["contact_name"] = match.group(1).strip()
        data["contact_role"] = match.group(2).strip()

    # Extract mobile number
    match = re.search(
        r"Mobile:\s*(.+)",
        content,
        re.IGNORECASE
    )
    if match:
        data["contact_mobile"] = match.group(1).strip()

    # Extract contact email
    match = re.search(
        r"Email:\s*([^\s]+)",
        content,
        re.IGNORECASE
    )
    if match:
        data["contact_email"] = match.group(1).strip()


    # Extract IBAN
    match = re.search(
        r"IBAN:\s*([A-Z0-9 ]+)",
        content,
        re.IGNORECASE
    )
    if match:
        data["iban"] = match.group(1).strip()


    # Extract bank name using IBAN bank code
    if data.get("iban"):
        bank_code = get_bank_code(data["iban"])
        data["bank_name"] = BANK_CODES.get(bank_code)


    # Extract requested payment terms
    match = re.search(
        r"Requested payment terms:\s*(.+)",
        content,
        re.IGNORECASE
    )
    if match:
        data["payment_terms"] = match.group(1).strip()



    return SupplierData(**data)


def parse_json_registration(file_path: str) -> SupplierData:
    """Extract supplier information from an old JSON registration form."""

    content = json.loads(
        Path(file_path).read_text(encoding="utf-8")
    )

    data = {}

    data["legal_name"] = content.get("company")
    data["tax_id"] = content.get("TaxNo")
    # Extract commercial register number and office
    cr_match = re.search(
        r"CR\s*(\d+)\s*/\s*(.+)",
        content.get("cr", ""),
        re.IGNORECASE
    )

    if cr_match:
        data["cr_number"] = cr_match.group(1).strip()
        data["cr_office"] = cr_match.group(2).strip()


    # Extract category and products
    supply = content.get("type_of_supply", "")

    category_match = re.match(
        r"(Packaging|Raw Materials)\s*-\s*(.*)",
        supply,
        re.IGNORECASE
    )

    if category_match:
        category = category_match.group(1).lower().replace(" ", "_")
        data["category"] = category
        data["products"] = category_match.group(2).strip()


    # Extract bank name and IBAN
    bank_details = content.get("bank_details", "")

    iban_match = re.search(
        r"IBAN\s*(EG[A-Z0-9 ]+)",
        bank_details,
        re.IGNORECASE
    )

    if iban_match:
        data["iban"] = iban_match.group(1).strip()

        bank_name = re.search(
            r"^(.*?)\s*-\s*.*?branch",
            bank_details,
            re.IGNORECASE
        )

        if bank_name:
            data["bank_name"] = bank_name.group(1).strip()


    data["city"] = content.get("city")
    data["governorate"] = content.get("governorate")
    data["contact_name"] = content.get("contact_person")
    data["contact_mobile"] = content.get("mobile")
    data["contact_email"] = content.get("email")

    return SupplierData(**data)