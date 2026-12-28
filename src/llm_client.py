import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.schema import SupplierData


ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
LOG_PATH = ROOT / "logs" / "llm_calls.jsonl"
CACHE_DIR = ROOT / "out" / "cache"


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def _status_code(error: Exception) -> int | None:
    for attr in ("status_code", "code", "status"):
        value = getattr(error, attr, None)
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
    response = getattr(error, "response", None)
    return getattr(response, "status_code", None)


def _is_retryable_status(code: int | None) -> bool:
    return code == 429 or code is not None and code >= 500


class LLMClient:
    def __init__(self, config: dict | None = None):
        load_dotenv()
        self.config = config or load_config()
        self.model = self.config["model"]
        self.timeout = self.config["timeout_seconds"]
        self.rpm = self.config["requests_per_minute"]
        self.attempts = self.config["retry"]["attempts"]
        self.backoffs = self.config["retry"]["backoff_seconds"]
        self._last_call = 0.0
        self.last_request_count = 0
        self.last_tool_calls: list[dict] = []
        self.client = genai.Client()

    def _pace(self) -> None:
        interval = 60.0 / max(self.rpm, 1)
        wait = interval - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.monotonic()

    def _cache_key(self, content: str, prompt_version: str) -> str:
        payload = f"{prompt_version}\0{content}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def _usage(self, response: Any) -> tuple[int, int]:
        usage = getattr(response, "usage_metadata", None)
        if usage is None:
            return 0, 0
        input_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
        output_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
        output_tokens += int(getattr(usage, "thoughts_token_count", 0) or 0)
        return input_tokens, output_tokens

    def _cost(self, input_tokens: int, output_tokens: int) -> float:
        prices = self.config["prices_per_million"]
        return (input_tokens * prices["input_usd"] +
                output_tokens * prices["output_usd"]) / 1_000_000

    def _log(self, registration_id: str, step: str, input_tokens: int,
             output_tokens: int, latency_ms: int, attempt: int, status: str,
             cache_hit: bool, cost_override: float | None = None,
             tool_name: str | None = None, tool_args: dict | None = None,
             tool_result_count: int | None = None) -> float:
        cost = (self._cost(input_tokens, output_tokens)
                if cost_override is None else cost_override)
        row = {
            "time": datetime.now(timezone.utc).isoformat(),
            "registration_id": registration_id,
            "step": step,
            "model": self.model,
            "step": step,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "latency_ms": latency_ms,
            "attempt": attempt,
            "status": status,
            "cache_hit": cache_hit,
            "estimated_cost_usd": cost,
            "estimated_cost_egp": cost * self.config["egp_per_usd"],
        }
        if tool_name is not None:
            row["tool_name"] = tool_name
            row["tool_args"] = tool_args or {}
            row["tool_result_count"] = tool_result_count
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
        return cost

    def generate(self, prompt: str, registration_id: str = "REG-000",
                 step: str = "extract", prompt_version: str = "extract_v2",
                 tools: list[Any] | None = None,
                 tool_functions: dict[str, Callable] | None = None,
                 max_tool_rounds: int = 3,
                 response_schema: dict | None = None) -> tuple[Any, int, int]:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_key = self._cache_key(prompt, prompt_version)
        cache_file = CACHE_DIR / f"{cache_key}.json"
        if cache_file.exists():
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            self.last_tool_calls = cached.get("tool_calls", [])
            input_tokens = int(cached.get("input_tokens", 0))
            output_tokens = int(cached.get("output_tokens", 0))
            cached_calls = cached.get("calls")
            if cached_calls:
                for call in cached_calls:
                    call_step = call.get("step")
                    if not call_step:
                        call_step = "extract" if call is cached_calls[0] else "tool_round"
                    self._log(
                        registration_id,
                        call_step,
                        int(call.get("input_tokens", 0)),
                        int(call.get("output_tokens", 0)),
                        int(call.get("latency_ms", 0)),
                        int(call.get("attempt", 1)),
                        "cache_hit",
                        True,
                        0.0,
                        call.get("tool_name"),
                        call.get("tool_args"),
                        call.get("tool_result_count"),
                    )
            else:
                self._log(registration_id, step, input_tokens, output_tokens, 0, 1,
                          "cache_hit", True, 0.0)
            self.last_request_count = len(cached.get("calls", [1]))
            if "request_count" in cached:
                self.last_request_count = int(cached["request_count"])
            else:
                self.last_request_count = sum(
                    1 for call in cached.get("calls", [])
                    if call.get("step") not in ("tool_execution",)
                ) or 1
            return cached["response"], input_tokens, output_tokens

        self._pace()
        started = time.monotonic()
        contents: list[Any] = [prompt]
        last_response = None
        input_tokens = output_tokens = 0
        call_records = []
        self.last_tool_calls = []
        for attempt in range(1, self.attempts + 1):
            try:
                config = types.GenerateContentConfig(
                    response_mime_type="application/json" if response_schema else None,
                    response_json_schema=response_schema,
                    tools=tools,
                    http_options=types.HttpOptions(timeout=self.timeout * 1000),
                )
                last_response = self.client.models.generate_content(
                    model=self.model, contents=contents, config=config)
                input_tokens, output_tokens = self._usage(last_response)
                latency = int((time.monotonic() - started) * 1000)
                self._log(registration_id, step, input_tokens, output_tokens,
                          latency, attempt, "success", False)
                call_records.append({
                    "step": step,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "latency_ms": latency,
                    "attempt": attempt,
                })
                break
            except Exception as error:
                code = _status_code(error)
                latency = int((time.monotonic() - started) * 1000)
                status = f"error_{code or 'unknown'}"
                self._log(registration_id, step, 0, 0, latency, attempt,
                          status, False)
                call_records.append({
                    "step": step,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "latency_ms": latency,
                    "attempt": attempt,
                    "status": status,
                })
                self._last_call = time.monotonic()
                if code is not None and not _is_retryable_status(code):
                    raise
                if attempt >= self.attempts:
                    raise
                time.sleep(self.backoffs[min(attempt - 1, len(self.backoffs) - 1)])
                self._pace()
        self._last_call = time.monotonic()

        for _ in range(max_tool_rounds):
            calls = getattr(last_response, "function_calls", None)
            if not calls or not tool_functions:
                break
            function_parts = []
            for call in calls:
                function_name = call.name
                function = tool_functions.get(function_name)
                result = function(**dict(call.args)) if function else {"error": "unknown tool"}
                tool_args = dict(call.args)
                tool_result_count = len(result) if isinstance(result, list) else 1
                tool_event = {
                    "tool_name": function_name,
                    "arguments": tool_args,
                    "result_count": tool_result_count,
                    "results": result if isinstance(result, list) else [],
                }
                self.last_tool_calls.append(tool_event)
                call_records.append({
                    "step": "tool_execution",
                    "tool_name": function_name,
                    "tool_args": tool_args,
                    "tool_result_count": tool_result_count,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "latency_ms": 0,
                    "attempt": 1,
                })
                self._log(registration_id, "tool_execution", 0, 0, 0, 1,
                          "success", False, tool_name=function_name,
                          tool_args=tool_args,
                          tool_result_count=tool_result_count)
                function_parts.append(types.Part.from_function_response(
                    name=function_name, response={"result": result}))
            candidates = getattr(last_response, "candidates", None)
            model_content = candidates[0].content if candidates else types.Content(
                role="model",
                parts=[types.Part(function_call=call) for call in calls],
            )
            contents = [
                types.Content(role="user", parts=[types.Part(text=prompt)]),
                model_content,
                types.Content(role="user", parts=function_parts),
            ]
            self._pace()
            tool_started = time.monotonic()
            for tool_attempt in range(1, self.attempts + 1):
                try:
                    last_response = self.client.models.generate_content(
                        model=self.model,
                        contents=contents,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json" if response_schema else None,
                            response_json_schema=response_schema,
                            tools=tools,
                            http_options=types.HttpOptions(timeout=self.timeout * 1000),
                        ),
                    )
                    call_input, call_output = self._usage(last_response)
                    input_tokens += call_input
                    output_tokens += call_output
                    tool_latency = int((time.monotonic() - tool_started) * 1000)
                    self._log(registration_id, "tool_round", call_input, call_output,
                              tool_latency, tool_attempt, "success", False)
                    call_records.append({
                        "step": "tool_round",
                        "input_tokens": call_input,
                        "output_tokens": call_output,
                        "latency_ms": tool_latency,
                        "attempt": tool_attempt,
                    })
                    break
                except Exception as error:
                    code = _status_code(error)
                    tool_latency = int((time.monotonic() - tool_started) * 1000)
                    status = f"error_{code or 'unknown'}"
                    self._log(registration_id, "tool_round", 0, 0, tool_latency,
                              tool_attempt, status, False)
                    call_records.append({
                        "step": "tool_round",
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "latency_ms": tool_latency,
                        "attempt": tool_attempt,
                        "status": status,
                    })
                    self._last_call = time.monotonic()
                    if code is not None and not _is_retryable_status(code):
                        raise
                    if tool_attempt >= self.attempts:
                        raise
                    time.sleep(self.backoffs[min(tool_attempt - 1,
                                                 len(self.backoffs) - 1)])
                    self._pace()

        if not getattr(last_response, "text", None):
            raise ValueError("Gemini returned an empty response.")
        latency = int((time.monotonic() - started) * 1000)
        self.last_request_count = sum(
            1 for call in call_records
            if call.get("step") != "tool_execution"
        )
        cache_file.write_text(json.dumps({
            "response": last_response.text,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "request_count": sum(
                1 for call in call_records
                if call.get("step") != "tool_execution"
            ),
            "calls": call_records,
            "tool_calls": self.last_tool_calls,
        }), encoding="utf-8")
        return last_response.text, input_tokens, output_tokens


def call_with_retry(client, prompt: str, *args, **kwargs):
    """Compatibility wrapper for retry tests and callers."""
    return client.generate(prompt, *args, **kwargs)
