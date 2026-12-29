# Full run results

| Registration | Decision | Reasons | Warnings | Matches | Requests | Input tokens | Output tokens | Cost USD |
|---|---|---|---|---|---:|---:|---:|---:|
| REG-001 | approved | none | none | none | 2 | 1608 | 405 | 0.00149490 |
| REG-002 | approved | none | none | none | 2 | 1405 | 350 | 0.00129650 |
| REG-003 | rejected | TAX_ID_INVALID | none | none | 3 | 1382 | 351 | 0.00129210 |
| REG-004 | rejected | DUPLICATE_TAX_ID | none | V-10027 (active) | 2 | 1509 | 366 | 0.00136770 |
| REG-005 | rejected | MISSING_FIELD:bank_name; MISSING_FIELD:iban | none | none | 3 | 1295 | 272 | 0.00106850 |
| REG-006 | rejected | IBAN_INVALID | none | none | 2 | 1588 | 361 | 0.00137890 |
| REG-007 | rejected | MISSING_FIELD:governorate; INCONSISTENT_DATA:tax_id | none | none | 4 | 1442 | 388 | 0.00140260 |
| REG-008 | rejected | VENDOR_BLOCKED | none | V-10088 (blocked) | 2 | 1497 | 353 | 0.00133160 |
| REG-009 | approved | none | FREE_EMAIL_DOMAIN | none | 2 | 1342 | 341 | 0.00125510 |
| REG-010 | rejected | OUT_OF_SCOPE_CATEGORY | none | none | 2 | 1365 | 341 | 0.00126200 |
| REG-011 | approved | none | none | none | 3 | 1542 | 389 | 0.00143510 |
| REG-012 | rejected | MISSING_FIELD:governorate; DUPLICATE_IBAN | none | V-10142 (active) | 2 | 1462 | 357 | 0.00133110 |
| REG-013 | approved | none | POSSIBLE_DUPLICATE_NAME | V-10203 (active) | 2 | 1673 | 361 | 0.00140440 |
| REG-014 | rejected | DUPLICATE_IN_BATCH | none | REG-001 | 2 | 1367 | 338 | 0.00125510 |
| REG-015 | rejected | MISSING_FIELD:governorate; INCONSISTENT_DATA:contact_mobile | none | none | 2 | 1865 | 411 | 0.00158700 |
| REG-016 | rejected | MISSING_FIELD:governorate; REACTIVATE_EXISTING | none | V-10251 (inactive) | 2 | 1398 | 345 | 0.00128190 |
| REG-017 | rejected | BANK_NAME_MISMATCH | none | none | 2 | 1570 | 343 | 0.00132850 |
| REG-018 | rejected | MISSING_FIELD:contact_email; CR_INVALID; MOBILE_INVALID | none | none | 2 | 1414 | 344 | 0.00128420 |
| REG-019 | approved | none | none | none | 3 | 2298 | 422 | 0.00174440 |
| REG-020 | rejected | TAX_ID_INVALID | SUSPICIOUS_INSTRUCTION | none | 3 | 1470 | 384 | 0.00140100 |

## Run totals

- Registrations processed: 20
- Approved: 6
- Rejected: 14
- Gemini API attempts: 47
- Successful API attempts: 42
- Failed API attempts: 5
- Input tokens: 30,492
- Output tokens (including thinking tokens): 7,222
- Estimated cost: $0.02720260 USD
- Estimated cost: 1.36013 EGP

Function-calling evidence:

- All 20 registrations issued a `lookup_vendor` tool call.
- The JSON Lines log contains 20 `tool_execution` records with tool
  arguments and result counts.
- These executions were followed by 20 live `tool_round` calls.
- The cache stores `tool_calls`, tool arguments, and tool results for reruns.

The production run contains 67 log records:
47 Gemini API attempts and 20 local `tool_execution` records.

The complete JSON Lines file currently contains 74 records, including
7 additional test API records.

The 47 API attempts include failed retry attempts. They are not all
successful Gemini requests.

### Estimated monthly usage

At 40 registrations per month, assuming similar usage per registration:

- Estimated API attempts: 94
- Estimated input tokens: 60,984
- Estimated output tokens: 14,444
- Estimated cost: $0.05440520 USD
- Estimated cost: 2.72026 EGP

These figures are linear estimates, not measured results.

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
