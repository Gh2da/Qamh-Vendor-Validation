
from pydantic import ValidationError
from src.schema import SupplierData


def test_supplier_schema():
    supplier = SupplierData(
        legal_name="Example Foods S.A.E.",
        tax_id="123456789",
        contact_email="example@gmail.com"
    )

    assert supplier.legal_name == "Example Foods S.A.E."
    assert supplier.tax_id == "123456789"
    assert supplier.contact_email == "example@gmail.com"

    assert supplier.cr_number is None
    assert supplier.iban is None
    assert supplier.conflicts == []
    assert supplier.suspicious_instructions == []

    print("Basic schema test passed!")


def test_schema_fields():
    expected_fields = {
        "legal_name", "trade_name", "tax_id", "cr_number",
        "cr_office", "category", "products", "street_address",
        "city", "governorate", "contact_name", "contact_role",
        "contact_mobile", "contact_email", "bank_name", "iban",
        "payment_terms", "conflicts", "suspicious_instructions"
    }

    actual_fields = set(SupplierData.model_fields.keys())

    assert actual_fields == expected_fields

    print("Schema fields test passed!")


def test_extra_fields_rejected():
    try:
        SupplierData(
            legal_name="Example Foods",
            unknown_field="Some value"
        )
        assert False, "Unknown fields should be rejected"

    except ValidationError:
        print("Extra fields test passed!")


if __name__ == "__main__":
    test_supplier_schema()
    test_schema_fields()
    test_extra_fields_rejected()
