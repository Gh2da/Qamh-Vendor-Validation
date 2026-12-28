
from pathlib import Path

from google.genai import types

from src.llm_client import LLMClient
from src.lookup_tool import lookup_vendor
from src.schema import SupplierData


PROMPT_VERSION = "extract_v2"
MODEL_NAME = "gemini-3.5-flash-lite"


def extract_supplier_data(file_path: str, return_usage: bool = False):
    """Extract supplier information from a registration document using Gemini."""

    content = Path(file_path).read_text(encoding="utf-8")
    prompt_path = Path(__file__).resolve().parent.parent / "prompts" / f"{PROMPT_VERSION}.txt"
    prompt_template = prompt_path.read_text(encoding="utf-8")
    prompt = f"{prompt_template}\n\nRegistration document:\n\n{content}"

    schema = SupplierData.model_json_schema()
    schema.pop("additionalProperties", None)
    tool = types.Tool(function_declarations=[
        types.FunctionDeclaration(
            name="lookup_vendor",
            description="Search the existing vendor master by tax ID, IBAN, or supplier name.",
            parameters={
                "type": "object",
                "properties": {
                    "tax_id": {"type": "string"},
                    "iban": {"type": "string"},
                    "name": {"type": "string"},
                },
            },
        )
    ])

    client = LLMClient()
    registration_id = Path(file_path).stem
    response, input_tokens, output_tokens = client.generate(
        prompt,
        registration_id=registration_id,
        step="extract",
        prompt_version=PROMPT_VERSION,
        tools=[tool],
        tool_functions={"lookup_vendor": lookup_vendor},
        max_tool_rounds=3,
        response_schema=schema,
    )
    supplier = SupplierData.model_validate_json(response)

    if not return_usage:
        return supplier
    cost_usd = (
        input_tokens * client.config["prices_per_million"]["input_usd"]
        + output_tokens * client.config["prices_per_million"]["output_usd"]
    ) / 1_000_000
    return supplier, {
        "requests": client.last_request_count,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": cost_usd,
        "tool_calls": client.last_tool_calls,
    }, PROMPT_VERSION
