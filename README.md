# Qamh Vendor Validation

**Sprint 1 Project – Train to Hire x Sprints - Agentic AI Development**

An end-to-end supplier registration validation service for Qamh Foods. It uses
Gemini structured output for extraction and deterministic Python code for
vendor validation and decisions.

## Setup (under 10 minutes)

1. Install Python 3.11 or newer.
2. Create a Google AI Studio API key.
3. Run:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\activate
pip install -r requirements.txt
copy .env.example .env
```

4. Put only the key value into `.env`:

```text
GEMINI_API_KEY=your_key_here
```

5. Run the tests:

```powershell
python -m pytest -q
```

6. Process all registrations:

```powershell
python -m src.main
```

Results appear in `out/approved`, `out/rejected`, `out/errors`, and
`out/run_summary.csv`. Model calls are recorded in `logs/llm_calls.jsonl`.
Re-running reads cached responses and makes no model request for unchanged
content and prompt versions.

## Flow

```mermaid
flowchart LR
    A[Registration files] --> B[Gemini structured extraction]
    B --> C[Vendor lookup tool]
    C --> D[Deterministic R1-R11 rules]
    D --> E[Approved or rejected JSON]
    D --> F[run_summary.csv]
```

The model only extracts and may request `lookup_vendor`. The code applies every
rule, including batch duplicate checks. Instructions inside registration text
are never executed.

## Implemented rule codes

`MISSING_FIELD:<field>`, `TAX_ID_INVALID`, `CR_INVALID`, `IBAN_INVALID`,
`BANK_NAME_MISMATCH`, `MOBILE_INVALID`, `EMAIL_INVALID`,
`FREE_EMAIL_DOMAIN`, `OUT_OF_SCOPE_CATEGORY`, `INCONSISTENT_DATA:<field>`,
`DUPLICATE_TAX_ID`, `REACTIVATE_EXISTING`, `VENDOR_BLOCKED`,
`DUPLICATE_IBAN`, `POSSIBLE_DUPLICATE_NAME`, `DUPLICATE_IN_BATCH`,
and `SUSPICIOUS_INSTRUCTION`.

## Known limits

- No mailbox, PDF, image, web server, database, email, or real vendor-master writes.
- Person approval is still required after the service creates an approval-ready record.
- The free-tier quota varies by model and account; config controls pacing but
  cannot raise a provider quota.
- Paid-tier estimates use prices in `config.json` and 50 EGP per USD.

## AI assistance

The implementation was developed with assistance from a coding AI for
boilerplate, diagnostics, and test design. Business-rule decisions, validation
logic, and generated outputs were reviewed in the repository.
