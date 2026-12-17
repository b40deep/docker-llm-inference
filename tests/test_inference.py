import asyncio

from app.config import Settings
from app.llm_proxy import TRANSIENT_STATUS_CODES, _build_upstream_request, _upstream_url, infer


def test_inference_uses_safe_demo_without_endpoint():
    response = asyncio.run(infer("Explain a proxy.", Settings(app_password="test", llm_endpoint_url="")))
    assert "Demo response" in response
    assert "Explain a proxy." in response


def test_azure_openai_request_uses_api_key_and_deployment_url_payload():
    settings = Settings(
        app_password="test",
        llm_provider="azure_openai",
        llm_endpoint_url=(
            "https://example.openai.azure.com/openai/deployments/chat/chat/completions?api-version=2024-10-21"
        ),
        llm_api_key="secret",
    )

    headers, payload = _build_upstream_request(settings, "Hello")

    assert headers == {"Content-Type": "application/json", "api-key": "secret"}
    assert payload == {"messages": [{"role": "user", "content": "Hello"}], "stream": False}


def test_azure_openai_v1_base_url_targets_chat_completions():
    settings = Settings(
        app_password="test",
        llm_provider="azure_openai_v1",
        llm_endpoint_url="https://example.services.ai.azure.com/openai/v1",
    )

    assert _upstream_url(settings) == "https://example.services.ai.azure.com/openai/v1/chat/completions"


def test_azure_openai_v1_request_includes_model():
    settings = Settings(
        app_password="test",
        llm_provider="azure_openai_v1",
        llm_endpoint_url="https://example.services.ai.azure.com/openai/v1",
        llm_api_key="secret",
        llm_model="gpt-6-astra",
    )

    headers, payload = _build_upstream_request(settings, "Hello")

    assert headers == {"Content-Type": "application/json", "api-key": "secret"}
    assert payload == {
        "model": "gpt-6-astra",
        "messages": [{"role": "user", "content": "Hello"}],
        "stream": False,
    }


def test_request_includes_prior_search_context_before_current_prompt():
    settings = Settings(app_password="test", llm_model="model")
    history = [
        {"role": "user", "content": "Earlier search"},
        {"role": "assistant", "content": "Earlier response"},
    ]

    _, payload = _build_upstream_request(settings, "Current search", history)

    assert payload["messages"] == [
        *history,
        {"role": "user", "content": "Current search"},
    ]


def test_request_includes_attached_document_before_current_prompt():
    settings = Settings(app_password="test", llm_model="model")

    _, payload = _build_upstream_request(
        settings,
        "Summarize this.",
        document_context=("notes.txt", "A useful note."),
    )

    assert payload["messages"] == [
        {
            "role": "user",
            "content": "[Attached file: notes.txt]\n\nA useful note.\n\n---\n\nUser prompt: Summarize this.",
        }
    ]


def test_transient_statuses_include_common_retry_candidates():
    assert {408, 429, 500, 502, 503, 504} <= TRANSIENT_STATUS_CODES
