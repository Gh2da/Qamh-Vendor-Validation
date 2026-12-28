import types
import uuid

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


def test_retry_succeeds_after_two_failures(monkeypatch):
    config = {
        "model": "test-model",
        "timeout_seconds": 1,
        "requests_per_minute": 1000,
        "retry": {"attempts": 4, "backoff_seconds": [0, 0, 0]},
        "prices_per_million": {"input_usd": 0.1, "output_usd": 0.4},
        "egp_per_usd": 50,
    }
    client = LLMClient(config)
    fake_models = FakeModels()
    client.client = types.SimpleNamespace(models=fake_models)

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
