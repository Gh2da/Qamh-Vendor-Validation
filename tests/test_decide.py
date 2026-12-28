from src.decide import decide_supplier
from src.schema import SupplierData


def valid_supplier(**overrides) -> SupplierData:
    values = {
        "legal_name": "Nile Test Foods S.A.E.",
        "tax_id": "123456789",
        "cr_number": "12345",
        "cr_office": "Cairo",
        "category": "raw_materials",
        "city": "Cairo",
        "governorate": "Cairo",
        "contact_name": "Test Contact",
        "contact_mobile": "01012345678",
        "contact_email": "test@example.com",
        "bank_name": "Cairo Trade Bank",
        "iban": "EG890037745802566906358338660",
    }
    values.update(overrides)
    return SupplierData(**values)


def test_duplicate_in_batch_uses_earlier_registration_id():
    record = decide_supplier(
        "REG-002",
        "REG-002.txt",
        valid_supplier(),
        "extract_v2",
        "test-model",
        {"123456789": "REG-001"},
    )

    assert "DUPLICATE_IN_BATCH" in record["reasons"]
    assert {"rule": "R10", "registration_id": "REG-001"} in record["matches"]
