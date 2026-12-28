
from src.schema import SupplierData
import re


CR_OFFICE_ALIASES = {
    "10th of ramadan": "10th of ramadan",
    "10th ramadan": "10th of ramadan",
    "6th of october": "6th of october",
    "6th october": "6th of october",
    "sadat city": "sadat city",
    "badr city": "badr city",
    "kafr el sheikh": "kafr el sheikh",
}


def normalize_tax_id(tax_id: str) -> str:
    """Remove spaces and dashes and convert Arabic-Indic digits."""
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    english_digits = "0123456789"

    translation_table = str.maketrans(
        arabic_digits,
        english_digits
    )

    tax_id = tax_id.translate(translation_table)

    return re.sub(r"[\s-]", "", tax_id)



# Required fields according to the project rules
REQUIRED_FIELDS = [
    "legal_name",
    "tax_id",
    "cr_number",
    "cr_office",
    "category",
    "city",
    "governorate",
    "contact_name",
    "contact_mobile",
    "contact_email",
    "bank_name",
    "iban",
]




VALID_CR_OFFICES = {
    "Cairo",
    "Giza",
    "Alexandria",
    "10th of Ramadan",
    "6th of October",
    "Obour",
    "Sadat City",
    "Badr City",
    "Mansoura",
    "Tanta",
    "Zagazig",
    "Ismailia",
    "Port Said",
    "Suez",
    "Damietta",
    "Fayoum",
    "Beni Suef",
    "Minya",
    "Assiut",
    "Sohag",
    "Kafr El Sheikh",
}



BANK_CODES = {
    "0011": "Delta Commercial Bank",
    "0023": "Nile Capital Bank",
    "0037": "Cairo Trade Bank",
    "0042": "Suez Union Bank",
    "0056": "Alexandria Gulf Bank",
    "0068": "Misr Heritage Bank",
}



FREE_EMAIL_DOMAINS = {
    "gmail.com",
    "yahoo.com",
    "hotmail.com",
    "outlook.com",
}


VALID_CATEGORIES = {
    "raw_materials",
    "packaging",
}


def normalize_cr_office(value: str | None) -> str:
    """Normalize a registry office extracted from prose or a portal value."""
    if not value:
        return ""

    office = re.sub(
        r"\b(registry|commercial register|registration|office)\b",
        " ",
        value,
        flags=re.IGNORECASE,
    )
    office = re.sub(r"[^\w\s]", " ", office)
    office = re.sub(r"\s+", " ", office).strip().casefold()
    return CR_OFFICE_ALIASES.get(office, office)


def normalize_bank_name(value: str | None) -> str:
    """Normalize a bank name while removing branch/location descriptions."""
    if not value:
        return ""

    if "," in value:
        value = value.split(",", 1)[0]
    if " - " in value:
        value = value.split(" - ", 1)[0]
    bank = re.sub(
        r"\s*,?\s*(?:[-,]\s*)?(?:branch|branche)\b.*$",
        "",
        value,
        flags=re.IGNORECASE,
    )
    bank = re.sub(r"\s+", " ", bank).strip().casefold()
    return bank


def validate_required_fields(supplier: SupplierData) -> list[str]:
    """
    Check that every required field has a value.

    Returns a list of missing-field error codes.
    """
    errors = []

    for field in REQUIRED_FIELDS:
        value = getattr(supplier, field)

        if value is None or not str(value).strip():
            errors.append(f"MISSING_FIELD: {field}")

    return errors


def validate_tax_id(supplier: SupplierData) -> list[str]:
    """Validate the supplier's tax registration number."""

    tax_id = supplier.tax_id

    # Missing values are handled by R1
    if not tax_id:
        return []

    normalized_tax_id = normalize_tax_id(tax_id)

    if not normalized_tax_id.isdigit() or len(normalized_tax_id) != 9:
        return ["TAX_ID_INVALID"]

    return []



def validate_commercial_register(supplier: SupplierData) -> list[str]:
    """Validate commercial register number and issuing office."""

    cr_number = supplier.cr_number
    cr_office = supplier.cr_office

    # Missing values are handled by R1
    if not cr_number or not cr_office:
        return []

    normalized_number = re.sub(r"\s", "", cr_number)

    number_is_valid = (
        normalized_number.isdigit()
        and 4 <= len(normalized_number) <= 6
    )

    normalized_office = normalize_cr_office(cr_office)
    office_is_valid = normalized_office in {
        office.casefold() for office in VALID_CR_OFFICES
    }

    if not number_is_valid or not office_is_valid:
        return ["CR_INVALID"]

    return []


def normalize_iban(iban: str) -> str:
    """Remove spaces and convert IBAN letters to uppercase."""
    return re.sub(r"\s", "", iban).upper()


def normalize_mobile(mobile: str) -> str:
    mobile = re.sub(r"[\s-]", "", mobile)

    if mobile.startswith("+20"):
        return mobile

    if mobile.startswith("0020"):
        return "+" + mobile[2:]

    if mobile.startswith("0"):
        return "+20" + mobile[1:]

    return mobile


def validate_mobile(supplier: SupplierData) -> list[str]:
    """Validate Egyptian mobile phone numbers."""

    mobile = supplier.contact_mobile

    # Missing values are handled by R1
    if not mobile:
        return []

    normalized_mobile = normalize_mobile(mobile)

    # Valid format: +20 followed by 10 digits
    if re.fullmatch(r"\+20(10|11|12|15)\d{8}", normalized_mobile):
        return []

    return ["MOBILE_INVALID"]


def is_valid_egyptian_iban(iban: str) -> bool:
    """Check Egyptian IBAN format and Modulo 97 checksum."""

    normalized = normalize_iban(iban)

    # Egyptian IBAN must contain exactly 29 characters
    if len(normalized) != 29:
        return False

    # It must start with EG
    if not normalized.startswith("EG"):
        return False

    # Remaining 27 characters must be digits
    if not normalized[2:].isdigit():
        return False

    # Move the first 4 characters to the end
    rearranged = normalized[4:] + normalized[:4]

    # Convert letters to numbers: E = 14, G = 16
    rearranged = rearranged.replace("E", "14").replace("G", "16")

    # Apply Modulo 97
    remainder = 0

    for digit in rearranged:
        remainder = (remainder * 10 + int(digit)) % 97

    return remainder == 1



def validate_iban(supplier: SupplierData) -> list[str]:
    """Validate Egyptian IBAN."""

    if not supplier.iban:
        return []

    if not is_valid_egyptian_iban(supplier.iban):
        return ["IBAN_INVALID"]

    return []



def get_bank_code(iban: str) -> str:
    """Extract the bank code from an Egyptian IBAN."""
    normalized = normalize_iban(iban)
    return normalized[4:8]


def validate_bank_name(supplier: SupplierData) -> list[str]:
    if not supplier.iban or not supplier.bank_name:
        return []

    if not is_valid_egyptian_iban(supplier.iban):
        return []

    bank_code = get_bank_code(supplier.iban)
    expected_bank = BANK_CODES.get(bank_code)

    if expected_bank is None:
        return ["BANK_NAME_MISMATCH"]

    if normalize_bank_name(supplier.bank_name) != normalize_bank_name(expected_bank):
        return ["BANK_NAME_MISMATCH"]

    return []


def validate_email(supplier: SupplierData) -> list[str]:
    """Validate supplier email format."""

    email = supplier.contact_email

    # Missing values are handled by R1
    if not email:
        return []

    if email.count("@") != 1:
        return ["EMAIL_INVALID"]

    name, domain = email.split("@")

    if not name or not domain or "." not in domain:
        return ["EMAIL_INVALID"]

    if domain.startswith(".") or domain.endswith("."):
        return ["EMAIL_INVALID"]

    return []


def check_free_email_domain(supplier: SupplierData) -> list[str]:
    """Return a warning if the supplier uses a free email domain."""

    email = supplier.contact_email

    if not email:
        return []

    domain = email.split("@")[-1].strip().casefold()

    if domain in FREE_EMAIL_DOMAINS:
        return ["FREE_EMAIL_DOMAIN"]

    return []



def validate_category(supplier: SupplierData) -> list[str]:
    """Check whether the supplier category is within project scope."""

    category = supplier.category

    # Missing values are handled by R1
    if not category:
        return []

    if category.strip().casefold() not in VALID_CATEGORIES:
        return ["OUT_OF_SCOPE_CATEGORY"]

    return []


def validate_conflicts(supplier: SupplierData) -> list[str]:
    """Check whether the supplier has unresolved data conflicts."""

    if not supplier.conflicts:
        return []

    reasons = []
    for conflict in supplier.conflicts:
        field = str(conflict).split(":", 1)[0].strip()
        field = re.sub(r"\s+", "_", field).casefold()
        reasons.append(f"INCONSISTENT_DATA:{field or 'unknown'}")
    return list(dict.fromkeys(reasons))