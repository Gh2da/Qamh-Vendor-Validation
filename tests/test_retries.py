import types
import uuid
import json

from src.llm_client import LLMClient


class FakeError(Exception):
    def __init__(self, code):
        super().__init__(f"fake {code}")
        self.status_code = code


class FakeModels:
    def __init__(self):
        self.calls = 0

    def generate_content(self, **kwargs):
        self.calls += 1
        if self.calls < 3:
            raise FakeError(500)
        return types.SimpleNamespace(
            text='{"ok": true}',
            usage_metadata=types.SimpleNamespace(
                prompt_token_count=10,
                candidates_token_count=5,
                thoughts_token_count=0,
            ),
        )


class StatusSequenceModels:
    def __init__(self, statuses):
        self.statuses = list(statuses)
        self.calls = 0

    def generate_content(self, **kwargs):
        self.calls += 1
        status = self.statuses.pop(0)
        if status is not None:
            raise FakeError(status)
        return types.SimpleNamespace(
            text='{"ok": true}',
            usage_metadata=types.SimpleNamespace(
                prompt_token_count=10,
                candidates_token_count=5,
                thoughts_token_count=0,
            ),
        )


def test_retry_succeeds_after_two_failures(monkeypatch):
    config = {
        "model": "test-model",
        "timeout_seconds": 1,
        "requests_per_minute": 1000,
        "retry": {"attempts": 4, "backoff_seconds": [0, 0, 0]},
        "prices_per_million": {"input_usd": 0.1, "output_usd": 0.4},
        "egp_per_usd": 50,
    }
    fake_models = FakeModels()

    monkeypatch.setattr(
        "src.llm_client.genai.Client",
        lambda: types.SimpleNamespace(models=fake_models)
    )

    client = LLMClient(config)

    response, input_tokens, output_tokens = client.generate(
        "test prompt",
        registration_id="TEST",
        prompt_version=f"retry-test-{uuid.uuid4()}",
        response_schema={"type": "object"},
    )

    assert fake_models.calls == 3
    assert response == '{"ok": true}'
    assert input_tokens == 10
    assert output_tokens == 5


def test_429_is_retried(monkeypatch):
    monkeypatch.setattr("src.llm_client.time.sleep", lambda _: None)
    config = {
        "model": "test-model",
        "timeout_seconds": 1,
        "requests_per_minute": 1000,
        "retry": {"attempts": 4, "backoff_seconds": [0, 0, 0]},
        "prices_per_million": {"input_usd": 0.1, "output_usd": 0.4},
        "egp_per_usd": 50,
    }
    fake_models = StatusSequenceModels([429, 429, None])

    monkeypatch.setattr(
        "src.llm_client.genai.Client",
        lambda: types.SimpleNamespace(models=fake_models)
    )

    client = LLMClient(config)

    client.generate(
        "test prompt",
        registration_id="TEST-429",
        prompt_version=f"retry-429-{uuid.uuid4()}",
        response_schema={"type": "object"},
    )

    assert fake_models.calls == 3
    assert client.last_request_count == 3


def test_400_is_not_retried(monkeypatch):
    monkeypatch.setattr("src.llm_client.time.sleep", lambda _: None)
    config = {
        "model": "test-model",
        "timeout_seconds": 1,
        "requests_per_minute": 1000,
        "retry": {"attempts": 4, "backoff_seconds": [0, 0, 0]},
        "prices_per_million": {"input_usd": 0.1, "output_usd": 0.4},
        "egp_per_usd": 50,
    }
    fake_models = StatusSequenceModels([400])

    monkeypatch.setattr(
        "src.llm_client.genai.Client",
        lambda: types.SimpleNamespace(models=fake_models)
    )

    client = LLMClient(config)

    try:
        client.generate(
            "test prompt",
            registration_id="TEST-400",
            prompt_version=f"retry-400-{uuid.uuid4()}",
            response_schema={"type": "object"},
        )
        assert False, "400 should raise"
    except FakeError:
        pass

    assert fake_models.calls == 1


def test_cache_preserves_tool_call_step_and_metadata(tmp_path, monkeypatch):
    config = {
        "model": "test-model",
        "timeout_seconds": 1,
        "requests_per_minute": 1000,
        "retry": {"attempts": 4, "backoff_seconds": [0, 0, 0]},
        "prices_per_million": {"input_usd": 0.1, "output_usd": 0.4},
        "egp_per_usd": 50,
    }
    monkeypatch.setattr(
        "src.llm_client.genai.Client",
        lambda: types.SimpleNamespace(models=None)
    )

    client = LLMClient(config)

    monkeypatch.setattr("src.llm_client.LOG_PATH", tmp_path / "llm_calls.jsonl")
    monkeypatch.setattr("src.llm_client.CACHE_DIR", tmp_path / "cache")
    client.CACHE_DIR = tmp_path / "cache"

    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    prompt = f"tool-cache-{uuid.uuid4()}"
    cache_file = cache_dir / f"{client._cache_key(prompt, 'extract_v2')}.json"
    cache_file.write_text(json.dumps({
        "response": '{"ok": true}',
        "input_tokens": 100,
        "output_tokens": 20,
        "request_count": 2,
        "calls": [
            {"step": "extract", "input_tokens": 80, "output_tokens": 10,
             "latency_ms": 100, "attempt": 1},
            {"step": "tool_execution", "tool_name": "lookup_vendor",
             "tool_args": {"tax_id": "123456789"},
             "tool_result_count": 1},
            {"step": "tool_round", "input_tokens": 20, "output_tokens": 10,
             "latency_ms": 100, "attempt": 1},
        ],
        "tool_calls": [{
            "tool_name": "lookup_vendor",
            "arguments": {"tax_id": "123456789"},
            "result_count": 1,
            "results": [{"vendor_id": "V-1"}],
        }],
    }), encoding="utf-8")

    response, input_tokens, output_tokens = client.generate(
        prompt,
        registration_id="REG-TEST",
        prompt_version="extract_v2",
    )

    assert response == '{"ok": true}'
    assert client.last_request_count == 2
    assert client.last_tool_calls[0]["tool_name"] == "lookup_vendor"
    rows = [
        json.loads(line)
        for line in (tmp_path / "llm_calls.jsonl").read_text(
            encoding="utf-8").splitlines()
    ]
    tool_rows = [row for row in rows if row["step"] == "tool_execution"]
    assert len(tool_rows) == 1
    assert tool_rows[0]["tool_name"] == "lookup_vendor"
    assert tool_rows[0]["tool_args"] == {"tax_id": "123456789"}
    assert tool_rows[0]["tool_result_count"] == 1
