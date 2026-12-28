# Full run results

| Registration | Decision | Reasons | Warnings | Matches | Requests | Input tokens | Output tokens | Cost USD |
|---|---|---|---|---|---:|---:|---:|---:|
| REG-001 | approved | none | none | none | 2 | 1608 | 405 | 0.00032280 |
| REG-002 | approved | none | none | none | 2 | 1405 | 350 | 0.00028050 |
| REG-003 | rejected | TAX_ID_INVALID | none | none | 2 | 1382 | 351 | 0.00027860 |
| REG-004 | rejected | DUPLICATE_TAX_ID | none | V-10027 (active) | 2 | 1509 | 366 | 0.00029730 |
| REG-005 | rejected | MISSING_FIELD:bank_name; MISSING_FIELD:iban | none | none | 2 | 1295 | 272 | 0.00023830 |
| REG-006 | rejected | IBAN_INVALID | none | none | 2 | 1588 | 361 | 0.00030320 |
| REG-007 | rejected | MISSING_FIELD:governorate; INCONSISTENT_DATA:tax_id | none | none | 2 | 1442 | 387 | 0.00029900 |
| REG-008 | rejected | VENDOR_BLOCKED | none | V-10088 (blocked) | 2 | 1497 | 360 | 0.00029370 |
| REG-009 | approved | none | FREE_EMAIL_DOMAIN | none | 2 | 1342 | 341 | 0.00027060 |
| REG-010 | rejected | OUT_OF_SCOPE_CATEGORY | none | none | 2 | 1365 | 341 | 0.00027290 |
| REG-011 | approved | none | none | none | 2 | 1542 | 389 | 0.00030980 |
| REG-012 | rejected | MISSING_FIELD:governorate; DUPLICATE_IBAN | none | V-10142 (active) | 2 | 1462 | 357 | 0.00028900 |
| REG-013 | approved | none | none | V-10203 (active) | 3 | 1625 | 352 | 0.00030330 |
| REG-014 | rejected | DUPLICATE_IN_BATCH | none | REG-001 | 2 | 1367 | 338 | 0.00027190 |
| REG-015 | rejected | MISSING_FIELD:governorate; MOBILE_INVALID; INCONSISTENT_DATA:contact_mobile | none | none | 3 | 1865 | 411 | 0.00035090 |
| REG-016 | rejected | MISSING_FIELD:governorate; REACTIVATE_EXISTING | none | V-10251 (inactive) | 2 | 1398 | 347 | 0.00027860 |
| REG-017 | rejected | BANK_NAME_MISMATCH | none | none | 2 | 1570 | 343 | 0.00029420 |
| REG-018 | rejected | MISSING_FIELD:contact_email; CR_INVALID; MOBILE_INVALID | none | none | 2 | 1414 | 344 | 0.00027900 |
| REG-019 | approved | none | none | none | 2 | 2298 | 422 | 0.00039860 |
| REG-020 | rejected | TAX_ID_INVALID | SUSPICIOUS_INSTRUCTION | none | 2 | 1470 | 384 | 0.00030060 |

## Run totals

- Requests: 42
- Input tokens: 30,444
- Output tokens (including thinking tokens): 7,221
- Estimated cost: $0.00593280 USD
- Estimated cost: 0.29664 EGP

Function-calling evidence:

- All 20 registrations issued a `lookup_vendor` tool call.
- The JSON Lines log has 20 `tool_execution` records with tool arguments,
  result counts, and 20 live `tool_round` follow-up calls.
- The cache stores `tool_calls`, tool arguments, and tool results for reruns.

The original full run used 42 Gemini API requests across 20 registrations,
including extraction and function-tool rounds, staying within the 60-request
limit.

The live JSON Lines log has 62 rows because it includes 20 local
`tool_execution` records in addition to the 42 Gemini API calls.
Each tool execution also records the tool name, arguments, and result count.

At 40 registrations per month, the paid-tier estimate is $0.01186560 USD
and 0.59328 EGP, using the prices and exchange rate in `config.json`.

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
