from src.vendor_lookup import (
    load_vendor_master,
    find_vendors_by_tax_id,
    check_existing_tax_id,
    find_vendors_by_iban,
    check_duplicate_iban,
    normalize_vendor_name,
    check_possible_duplicate_name,
)


def test_load_vendor_master():
    vendors = load_vendor_master()
    assert len(vendors) == 300
    print("Load vendor master test passed!")


def test_find_vendor_by_tax_id():
    vendors = load_vendor_master()
    matches = find_vendors_by_tax_id("712-331-211", vendors)

    assert len(matches) == 1
    assert matches[0]["vendor_id"] == "V-10001"
    print("Find vendor by tax ID test passed!")


def test_existing_tax_id_statuses():
    vendors = load_vendor_master()

    for status, expected_error in [
        ("active", "DUPLICATE_TAX_ID"),
        ("inactive", "REACTIVATE_EXISTING"),
        ("blocked", "VENDOR_BLOCKED"),
    ]:
        vendor = next(v for v in vendors if v["status"] == status)

        errors, matches = check_existing_tax_id(
            vendor["tax_id"], vendors
        )

        assert expected_error in errors
        assert vendor["vendor_id"] in matches

    print("Existing tax ID statuses test passed!")


def test_duplicate_iban():
    vendors = load_vendor_master()
    vendor = vendors[0]

    errors, matches = check_duplicate_iban(
        vendor["iban"], "999999999", vendors
    )

    assert errors == ["DUPLICATE_IBAN"]
    assert vendor["vendor_id"] in matches

    print("Duplicate IBAN test passed!")


def test_same_iban_and_tax_id():
    vendors = load_vendor_master()
    vendor = vendors[0]

    errors, matches = check_duplicate_iban(
        vendor["iban"], vendor["tax_id"], vendors
    )

    assert errors == []
    assert matches == []

    print("Same IBAN and tax ID test passed!")


def test_normalize_vendor_name():
    assert normalize_vendor_name("Saad Plastics S.A.E.") == "saad plastics"
    print("Normalize vendor name test passed!")


def test_possible_duplicate_name():
    vendors = load_vendor_master()

    errors, matches = check_possible_duplicate_name(
        "Saad Plastics", None, "999999999", vendors
    )

    assert "POSSIBLE_DUPLICATE_NAME" in errors
    assert "V-10001" in matches

    print("Possible duplicate name test passed!")


if __name__ == "__main__":
    test_load_vendor_master()
    test_find_vendor_by_tax_id()
    test_existing_tax_id_statuses()
    test_duplicate_iban()
    test_same_iban_and_tax_id()
    test_normalize_vendor_name()
    test_possible_duplicate_name()