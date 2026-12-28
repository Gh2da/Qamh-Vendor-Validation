
from pydantic import BaseModel, Field, ConfigDict


class SupplierData(BaseModel):
    """Structured supplier information extracted from registration documents."""

    model_config = ConfigDict(extra="forbid")

    legal_name: str | None = None
    trade_name: str | None = None
    tax_id: str | None = None
    cr_number: str | None = None
    cr_office: str | None = None
    category: str | None = None
    products: str | None = None
    street_address: str | None = None
    city: str | None = None
    governorate: str | None = None
    contact_name: str | None = None
    contact_role: str | None = None
    contact_mobile: str | None = None
    contact_email: str | None = None
    bank_name: str | None = None
    iban: str | None = None
    payment_terms: str | None = None

    conflicts: list[str] = Field(default_factory=list)
    suspicious_instructions: list[str] = Field(default_factory=list)
