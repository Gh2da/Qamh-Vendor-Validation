# Full run results

| Registration | Decision | Reasons | Warnings | Matches | Requests | Input tokens | Output tokens | Cost USD |
|---|---|---|---|---|---:|---:|---:|---:|
| REG-001 | rejected | CR_INVALID; BANK_NAME_MISMATCH | none | none | 1 | 726 | 322 | 0.00020140 |
| REG-002 | rejected | BANK_NAME_MISMATCH | none | none | 1 | 630 | 278 | 0.00017420 |
| REG-003 | rejected | TAX_ID_INVALID | none | none | 1 | 619 | 280 | 0.00017390 |
| REG-004 | rejected | DUPLICATE_TAX_ID | none | V-10027 (active) | 1 | 661 | 288 | 0.00018130 |
| REG-005 | rejected | MISSING_FIELD:bank_name; MISSING_FIELD:iban | none | none | 1 | 597 | 244 | 0.00015730 |
| REG-006 | rejected | IBAN_INVALID | none | none | 1 | 722 | 290 | 0.00018820 |
| REG-007 | rejected | MISSING_FIELD:governorate; INCONSISTENT_DATA:tax_id... | none | none | 1 | 649 | 316 | 0.00019130 |
| REG-008 | rejected | VENDOR_BLOCKED | none | V-10088 (blocked) | 1 | 661 | 282 | 0.00017890 |
| REG-009 | approved | none | FREE_EMAIL_DOMAIN | none | 1 | 599 | 270 | 0.00016790 |
| REG-010 | rejected | OUT_OF_SCOPE_CATEGORY | none | none | 1 | 608 | 265 | 0.00016680 |
| REG-011 | rejected | CR_INVALID | none | none | 1 | 695 | 310 | 0.00019350 |
| REG-012 | rejected | MISSING_FIELD:governorate; DUPLICATE_IBAN | none | V-10142 (active) | 1 | 635 | 278 | 0.00017470 |
| REG-013 | approved | none | none | V-10203 (active) | 1 | 743 | 286 | 0.00018870 |
| REG-014 | approved | none | none | none | 1 | 612 | 268 | 0.00016840 |
| REG-015 | rejected | MISSING_FIELD:governorate; MOBILE_INVALID; INCONSISTENT_DATA:contact_mobile... | none | none | 1 | 855 | 325 | 0.00021550 |
| REG-016 | rejected | MISSING_FIELD:governorate; REACTIVATE_EXISTING | none | V-10251 (inactive) | 1 | 612 | 275 | 0.00017120 |
| REG-017 | rejected | BANK_NAME_MISMATCH | none | none | 1 | 713 | 272 | 0.00018010 |
| REG-018 | rejected | MISSING_FIELD:contact_email; CR_INVALID; MOBILE_INVALID | none | none | 1 | 634 | 271 | 0.00017180 |
| REG-019 | approved | none | none | none | 1 | 1069 | 340 | 0.00024290 |
| REG-020 | rejected | TAX_ID_INVALID | SUSPICIOUS_INSTRUCTION | none | 1 | 662 | 345 | 0.00020420 |

## Run totals

- Requests: 20
- Input tokens: 13,702
- Output tokens (including thinking tokens): 5,805
- Estimated cost: $0.00369220 USD
- Estimated cost: 0.18461 EGP

At 40 registrations per month, the paid-tier estimate is $0.00738440 USD
and 0.36922 EGP, using the prices and exchange rate in `config.json`.

## Prompt changes

1. **Forwarded-employee fields** - The prompt now explicitly excludes names,
   phones, and emails under `@qamhfoods.com.eg`, preventing Qamh employee
   details from being extracted as supplier contact details.
2. **Later corrections** - The prompt now instructs the model to prefer an
   explicit later correction and suppress a conflict for that value, matching
   the correction rule in `validation_rules.md`.
3. **Suspicious instructions** - `extract_v2.txt` explicitly defines approval,
   check-bypass, and rule-ignore sentences as data and requires recording them
   in `suspicious_instructions`; deterministic code then emits
   `SUSPICIOUS_INSTRUCTION` as a warning.
