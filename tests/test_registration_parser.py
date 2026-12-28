import pytest
import json
from src.registration_parser import (
    parse_email_registration,
    parse_json_registration
)


def test_parse_email_registration():
    supplier = parse_email_registration(
        "data/registrations/REG-001.txt"
    )

    assert supplier.legal_name == "El Nour Bakery Ingredients S.A.E."
    assert supplier.trade_name == "El Nour Ingredients"
    assert supplier.tax_id == "318-402-557"
    assert supplier.cr_number == "48213"
    assert supplier.contact_name == "Mahmoud Fathy"
    assert supplier.contact_role == "Sales Manager"
    assert supplier.contact_email == "m.fathy@elnour-ingredients.com"
    assert supplier.payment_terms == "60 days"
    assert supplier.city == "10th of Ramadan City"
    assert supplier.governorate == "Sharqia"

    print("Email registration parser test passed!")


def test_parse_json_registration():
    supplier = parse_json_registration(
        "data/registrations/REG-002.json"
    )

    assert supplier.legal_name == "Sharqia Corrugated Boxes Co."
    assert supplier.tax_id == "295817364"
    assert supplier.cr_number == "30914"
    assert supplier.cr_office == "Zagazig"
    assert supplier.category == "packaging"
    assert supplier.products == "corrugated cartons, 3 and 5 ply, printed up to 4 colours"
    assert supplier.bank_name == "Nile Capital Bank"
    assert supplier.iban == "EG900023505813695040102201171"
    assert supplier.contact_name == "Amira Saleh"
    assert supplier.trade_name is None
    assert supplier.street_address is None
    assert supplier.contact_role is None
    assert supplier.payment_terms is None

    print("JSON registration parser test passed!")


def test_missing_registration_file():
    with pytest.raises(FileNotFoundError):
        parse_email_registration("data/registrations/NOT-FOUND.txt")

    print("Missing registration file test passed!")


def test_invalid_json_file():
    with pytest.raises(json.JSONDecodeError):
        parse_json_registration("tests/fixtures/INVALID.json")
    print("Invalid JSON file test passed!")



if __name__ == "__main__":
    test_parse_email_registration()
    test_parse_json_registration()
    test_missing_registration_file()
    test_invalid_json_file()