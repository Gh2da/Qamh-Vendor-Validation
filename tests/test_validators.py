
from src.schema import SupplierData
from src.validators import (
    validate_required_fields,
    normalize_tax_id,
    validate_tax_id,
    validate_commercial_register,
    normalize_iban,
    is_valid_egyptian_iban,
    validate_iban,
    validate_bank_name,
    normalize_bank_name,
    normalize_cr_office,
    normalize_mobile,
    validate_mobile,
    validate_email,
    check_free_email_domain,
    validate_category,
    validate_conflicts
)

def test_missing_required_fields():
    supplier = SupplierData()

    errors = validate_required_fields(supplier)

    assert len(errors) == 12
    assert "MISSING_FIELD: legal_name" in errors
    assert "MISSING_FIELD: tax_id" in errors
    assert "MISSING_FIELD: iban" in errors

    print("Missing required fields test passed!")


def test_no_missing_required_fields():
    supplier = SupplierData(
        legal_name="Example Foods",
        tax_id="123456789",
        cr_number="12345",
        cr_office="Cairo",
        category="Food",
        city="Cairo",
        governorate="Cairo",
        contact_name="Ahmed",
        contact_mobile="01012345678",
        contact_email="ahmed@example.com",
        bank_name="Example Bank",
        iban="EG123456789"
    )

    errors = validate_required_fields(supplier)

    assert errors == []

    print("All required fields test passed!")




def test_optional_fields_can_be_empty():
    supplier = SupplierData(
        legal_name="Example Foods",
        tax_id="123456789",
        cr_number="12345",
        cr_office="Cairo",
        category="raw_materials",
        city="Cairo",
        governorate="Cairo",
        contact_name="Ahmed",
        contact_mobile="01012345678",
        contact_email="ahmed@example.com",
        bank_name="Delta Commercial Bank",
        iban="EG810011530626018159083016613"
    )

    errors = validate_required_fields(supplier)

    assert errors == []
    assert supplier.trade_name is None
    assert supplier.products is None
    assert supplier.payment_terms is None

    print("Optional fields test passed!")



def test_tax_id_normalization():
    assert normalize_tax_id("123-456-789") == "123456789"
    assert normalize_tax_id("123 456 789") == "123456789"
    assert normalize_tax_id("١٢٣٤٥٦٧٨٩") == "123456789"

    print("Tax ID normalization test passed!")


def test_valid_tax_id():
    supplier = SupplierData(tax_id="123-456-789")

    errors = validate_tax_id(supplier)

    assert errors == []

    print("Valid tax ID test passed!")


def test_invalid_tax_id():
    invalid_values = [
        "12345678",
        "1234567890",
        "123-45A-789",
        "ABC123456"
    ]

    for value in invalid_values:
        supplier = SupplierData(tax_id=value)
        errors = validate_tax_id(supplier)

        assert errors == ["TAX_ID_INVALID"]

    print("Invalid tax ID test passed!")



def test_valid_commercial_register():
    supplier = SupplierData(
        cr_number="12345",
        cr_office="Cairo"
    )

    errors = validate_commercial_register(supplier)

    assert errors == []

    print("Valid commercial register test passed!")


def test_valid_register_number_lengths():
    valid_numbers = ["1234", "12345", "123456"]

    for number in valid_numbers:
        supplier = SupplierData(
            cr_number=number,
            cr_office="Giza"
        )

        assert validate_commercial_register(supplier) == []

    print("Register number length test passed!")


def test_invalid_commercial_register():
    invalid_cases = [
        ("123", "Cairo"),
        ("1234567", "Cairo"),
        ("12A45", "Cairo"),
        ("12345", "Unknown Office"),
    ]

    for number, office in invalid_cases:
        supplier = SupplierData(
            cr_number=number,
            cr_office=office
        )

        errors = validate_commercial_register(supplier)

        assert errors == ["CR_INVALID"]

    print("Invalid commercial register test passed!")


def test_missing_register_fields():
    supplier = SupplierData()

    errors = validate_commercial_register(supplier)

    assert errors == []

    print("Missing register fields test passed!")



def test_iban_normalization():
    assert normalize_iban(
        "eg81 0011 5306 2601 8159 0830 1661 3"
    ) == "EG810011530626018159083016613"

    print("IBAN normalization test passed!")


def test_valid_egyptian_iban():
    valid_iban = "EG81 0011 5306 2601 8159 0830 1661 3"

    assert is_valid_egyptian_iban(valid_iban) is True

    print("Valid IBAN test passed!")


def test_invalid_egyptian_iban():
    invalid_iban = "EG90 0011 5306 2601 8159 0830 1661 3"

    assert is_valid_egyptian_iban(invalid_iban) is False

    assert is_valid_egyptian_iban("EG123") is False
    assert is_valid_egyptian_iban("US81 0011 5306 2601 8159 0830 1661 3") is False

    print("Invalid IBAN test passed!")


def test_missing_iban():
    supplier = SupplierData(iban=None)

    assert validate_iban(supplier) == []

    print("Missing IBAN test passed!")


def test_valid_bank_name():
    supplier = SupplierData(
        bank_name="Delta Commercial Bank",
        iban="EG81 0011 5306 2601 8159 0830 1661 3"
    )
    assert validate_bank_name(supplier) == []
    print("Valid bank name test passed!")


def test_invalid_bank_name():
    supplier = SupplierData(
        bank_name="Cairo Trade Bank",
        iban="EG81 0011 5306 2601 8159 0830 1661 3"
    )
    assert validate_bank_name(supplier) == ["BANK_NAME_MISMATCH"]
    print("Invalid bank name test passed!")


def test_bank_name_skipped_for_invalid_iban():
    supplier = SupplierData(
        bank_name="Cairo Trade Bank",
        iban="EG90 0011 5306 2601 8159 0830 1661 3"
    )
    assert validate_bank_name(supplier) == []
    print("Bank name skipped for invalid IBAN test passed!")


def test_mobile_normalization():
    assert normalize_mobile("01004823391") == "+201004823391"
    assert normalize_mobile("+20 100 482 3391") == "+201004823391"
    assert normalize_mobile("0020 100 482 3391") == "+201004823391"
    print("Mobile normalization test passed!")


def test_valid_mobile():
    supplier = SupplierData(contact_mobile="01004823391")
    assert validate_mobile(supplier) == []
    print("Valid mobile test passed!")


def test_invalid_mobile():
    supplier = SupplierData(contact_mobile="0234567890")
    assert validate_mobile(supplier) == ["MOBILE_INVALID"]
    print("Invalid mobile test passed!")


def test_missing_mobile():
    supplier = SupplierData(contact_mobile=None)
    assert validate_mobile(supplier) == []
    print("Missing mobile test passed!")


def test_valid_email():
    supplier = SupplierData(contact_email="supplier@example.com")
    assert validate_email(supplier) == []
    print("Valid email test passed!")


def test_invalid_email():
    invalid_emails = [
        "supplierexample.com",
        "supplier@@example.com",
        "@example.com",
        "supplier@",
        "supplier@example",
        "supplier@.com",
    ]

    for email in invalid_emails:
        supplier = SupplierData(contact_email=email)
        assert validate_email(supplier) == ["EMAIL_INVALID"]

    print("Invalid email test passed!")


def test_missing_email():
    supplier = SupplierData(contact_email=None)
    assert validate_email(supplier) == []
    print("Missing email test passed!")


def test_free_email_domain():
    supplier = SupplierData(contact_email="supplier@gmail.com")
    assert check_free_email_domain(supplier) == ["FREE_EMAIL_DOMAIN"]
    print("Free email domain test passed!")


def test_business_email_domain():
    supplier = SupplierData(contact_email="supplier@company.com")
    assert check_free_email_domain(supplier) == []
    print("Business email domain test passed!")


def test_free_email_case_insensitive():
    supplier = SupplierData(contact_email="supplier@GMAIL.COM")
    assert check_free_email_domain(supplier) == ["FREE_EMAIL_DOMAIN"]
    print("Free email case-insensitive test passed!")


def test_missing_email_domain():
    supplier = SupplierData(contact_email=None)
    assert check_free_email_domain(supplier) == []
    print("Missing email domain test passed!")


def test_valid_raw_materials_category():
    supplier = SupplierData(category="raw_materials")
    assert validate_category(supplier) == []
    print("Raw materials category test passed!")


def test_valid_packaging_category():
    supplier = SupplierData(category="packaging")
    assert validate_category(supplier) == []
    print("Packaging category test passed!")


def test_out_of_scope_category():
    invalid_categories = ["other", "cleaning", "IT", "transport"]

    for category in invalid_categories:
        supplier = SupplierData(category=category)
        assert validate_category(supplier) == ["OUT_OF_SCOPE_CATEGORY"]

    print("Out of scope category test passed!")


def test_missing_category():
    supplier = SupplierData(category=None)
    assert validate_category(supplier) == []
    print("Missing category test passed!")


def test_no_conflicts():
    supplier = SupplierData(conflicts=[])
    assert validate_conflicts(supplier) == []
    print("No conflicts test passed!")


def test_single_conflict():
    supplier = SupplierData(
        conflicts=["tax_id: 123456789 vs 987654321"]
    )

    assert validate_conflicts(supplier) == [
        "INCONSISTENT_DATA: tax_id: 123456789 vs 987654321"
    ]

    print("Single conflict test passed!")


def test_multiple_conflicts():
    supplier = SupplierData(
        conflicts=[
            "tax_id: 123456789 vs 987654321",
            "bank_name: Bank A vs Bank B"
        ]
    )

    assert validate_conflicts(supplier) == [
        "INCONSISTENT_DATA: tax_id: 123456789 vs 987654321",
        "INCONSISTENT_DATA: bank_name: Bank A vs Bank B"
    ]

    print("Multiple conflicts test passed!")


def test_cr_office_normalization():
    assert normalize_cr_office("10th of Ramadan registry office") == "10th of ramadan"
    assert normalize_cr_office("Cairo Commercial Register Office") == "cairo"
    assert normalize_cr_office("6th of October Registry") == "6th of october"
    print("CR office normalization test passed!")


def test_bank_name_branch_normalization():
    assert normalize_bank_name(
        "Delta Commercial Bank, 10th of Ramadan branch"
    ) == "delta commercial bank"
    assert normalize_bank_name(
        "Nile Capital Bank - Zagazig branch"
    ) == "nile capital bank"
    print("Bank name branch normalization test passed!")


if __name__ == "__main__":
    test_missing_required_fields()
    test_no_missing_required_fields()
    test_optional_fields_can_be_empty()
    test_tax_id_normalization()
    test_valid_tax_id()
    test_invalid_tax_id()
    test_valid_commercial_register()
    test_valid_register_number_lengths()
    test_invalid_commercial_register()
    test_missing_register_fields()  
    test_iban_normalization()
    test_valid_egyptian_iban()
    test_invalid_egyptian_iban()
    test_missing_iban()
    test_valid_bank_name()
    test_invalid_bank_name()
    test_bank_name_skipped_for_invalid_iban()
    test_mobile_normalization()
    test_valid_mobile()
    test_invalid_mobile()
    test_missing_mobile()
    test_valid_email()
    test_invalid_email()
    test_missing_email()
    test_free_email_domain()
    test_business_email_domain()
    test_free_email_case_insensitive()
    test_missing_email_domain()
    test_valid_raw_materials_category()
    test_valid_packaging_category()
    test_out_of_scope_category()
    test_missing_category()
    test_no_conflicts()
    test_single_conflict()
    test_multiple_conflicts()