import csv
import json
from pathlib import Path

from google.genai import types

from src.ai_extractor import extract_supplier_data
from src.decide import decide_supplier, write_decision
from src.llm_client import load_config
from src.lookup_tool import LOOKUP_TOOL_DECLARATION, lookup_vendor
from src.schema import SupplierData
from src.validators import normalize_iban, normalize_tax_id


ROOT = Path(__file__).resolve().parent.parent


def source_files() -> list[Path]:
    return sorted(
        (ROOT / "data" / "registrations").glob("*"),
        key=lambda path: path.name,
    )


def run_full() -> dict:
    config = load_config()
    LOG_PATH = ROOT / "logs" / "llm_calls.jsonl"
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text("", encoding="utf-8")
    for folder in ("approved", "rejected", "errors"):
        output_dir = ROOT / "out" / folder
        output_dir.mkdir(parents=True, exist_ok=True)
        for old_output in output_dir.glob("*.json"):
            old_output.unlink()
    approved_tax_ids: dict[str, str] = {}
    summary_rows = []
    total_requests = 0
    total_input = 0
    total_output = 0
    total_cost = 0.0

    for path in source_files():
        registration_id = path.stem
        try:
            supplier, usage, prompt_version = extract_supplier_data(
                str(path), return_usage=True)
            requests = usage["requests"]
            input_tokens = usage["input_tokens"]
            output_tokens = usage["output_tokens"]
            cost_usd = usage["cost_usd"]
        except Exception as error:
            (ROOT / "out" / "errors").mkdir(parents=True, exist_ok=True)
            error_file = ROOT / "out" / "errors" / f"{registration_id}.json"
            error_file.write_text(json.dumps({
                "registration_id": registration_id,
                "source_file": path.name,
                "error": str(error),
            }, indent=2), encoding="utf-8")
            summary_rows.append({
                "registration_id": registration_id,
                "source_file": path.name,
                "decision": "error",
                "reasons": "API_ERROR",
                "warnings": "",
                "matches": "",
                "requests": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "est_cost_usd": "0",
                "est_cost_egp": "0",
            })
            continue

        record = decide_supplier(
            registration_id, path.name, supplier, prompt_version,
            config["model"], approved_tax_ids, requests, input_tokens, output_tokens,
            cost_usd,
            [
                result
                for event in usage.get("tool_calls", [])
                for result in event.get("results", [])
            ] or lookup_vendor(
                tax_id=normalize_tax_id(supplier.tax_id) if supplier.tax_id else None,
                iban=normalize_iban(supplier.iban) if supplier.iban else None,
                name=supplier.legal_name,
            ),
        )
        tax_id = normalize_tax_id(supplier.tax_id) if supplier.tax_id else ""
        if tax_id in approved_tax_ids:
            for match in record["matches"]:
                if match["rule"] == "R10":
                    match["registration_id"] = approved_tax_ids[tax_id]
        write_decision(record, ROOT)
        if record["decision"] == "approved" and tax_id:
            approved_tax_ids[tax_id] = registration_id

        summary_rows.append({
            "registration_id": registration_id,
            "source_file": path.name,
            "decision": record["decision"],
            "reasons": "|".join(record["reasons"]),
            "warnings": "|".join(record["warnings"]),
            "matches": "|".join(json.dumps(match, sort_keys=True)
                                for match in record["matches"]),
            "requests": requests,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "est_cost_usd": f"{cost_usd:.8f}",
            "est_cost_egp": f"{cost_usd * config['egp_per_usd']:.8f}",
        })
        total_requests += requests
        total_input += input_tokens
        total_output += output_tokens
        total_cost += cost_usd

    summary_path = ROOT / "out" / "run_summary.csv"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "registration_id", "source_file", "decision", "reasons", "warnings",
        "matches", "requests", "input_tokens", "output_tokens",
        "est_cost_usd", "est_cost_egp",
    ]
    with summary_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(summary_rows)

    print(
        f"Requests: {total_requests} | input tokens: {total_input} | "
        f"output tokens: {total_output} | cost: ${total_cost:.8f} "
        f"(EGP {total_cost * config['egp_per_usd']:.4f})"
    )
    return {
        "requests": total_requests,
        "input_tokens": total_input,
        "output_tokens": total_output,
        "cost_usd": total_cost,
        "cost_egp": total_cost * config["egp_per_usd"],
    }


if __name__ == "__main__":
    run_full()
