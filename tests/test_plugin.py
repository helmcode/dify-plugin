"""Offline tests (HTTP mocked) and, with `-m live`, a few real calls to Helmcode."""

import io
import json
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests
import yaml
from dify_plugin.entities.model import AIModelEntity, FetchFrom, ModelPropertyKey
from dify_plugin.entities.model.message import (
    ImagePromptMessageContent,
    PromptMessageTool,
    TextPromptMessageContent,
    UserPromptMessage,
)
from dify_plugin.errors.model import (
    CredentialsValidateFailedError,
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeConnectionError,
    InvokeError,
    InvokeRateLimitError,
    InvokeServerUnavailableError,
)

from models.common import API_BASE_URL, prepare_credentials
from models.llm.llm import HelmcodeLargeLanguageModel
from models.rerank.rerank import HelmcodeRerankModel
from models.speech2text.speech2text import HelmcodeSpeech2TextModel
from models.text_embedding.text_embedding import HelmcodeTextEmbeddingModel
from models.tts.tts import HelmcodeText2SpeechModel
from provider.helmcode import HelmcodeModelProvider

ROOT = Path(__file__).resolve().parent.parent
MODEL_FILES = sorted(p for p in (ROOT / "models").glob("*/*.yaml") if p.name != "_position.yaml")
LLM_POST = "dify_plugin.interfaces.model.openai_compatible.llm.requests.post"
PROVIDER_GET = "provider.helmcode.requests.get"


def load(path: Path) -> AIModelEntity:
    return AIModelEntity(**yaml.safe_load(path.read_text(encoding="utf-8")), fetch_from=FetchFrom.PREDEFINED_MODEL)


def schemas(kind: str) -> list[AIModelEntity]:
    return [load(p) for p in MODEL_FILES if p.parent.name == kind]


def gpt2_estimate(self, text: str) -> int:
    # The SDK's GPT-2 tokenizer downloads a file on first use; tests don't need it.
    return len(text) // 4


@pytest.fixture(autouse=True)
def _no_tokenizer_download():
    with patch("dify_plugin.interfaces.model.ai_model.AIModel._get_num_tokens_by_gpt2", gpt2_estimate):
        yield


# ---------- files ----------


@pytest.mark.parametrize("path", MODEL_FILES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_model_files_are_valid(path):
    assert load(path).model == path.stem


def test_position_lists_every_language_model():
    position = yaml.safe_load((ROOT / "models/llm/_position.yaml").read_text())
    assert sorted(position) == sorted(s.model for s in schemas("llm"))


def test_no_model_declares_a_price():
    # Plans are billed per key; see README. A price added later must be a decision.
    assert all(s.pricing is None for kind in ("llm", "text_embedding", "rerank") for s in schemas(kind))


def test_manifest_and_provider_point_to_real_files():
    manifest = yaml.safe_load((ROOT / "manifest.yaml").read_text(encoding="utf-8"))
    assert manifest["author"] == manifest["name"] == "helmcode"
    assert (ROOT / manifest["privacy"]).is_file()
    assert (ROOT / "_assets" / manifest["icon"]).is_file()
    assert (ROOT / "_assets" / manifest["icon_dark"]).is_file()
    provider = yaml.safe_load((ROOT / manifest["plugins"]["models"][0]).read_text(encoding="utf-8"))
    for source in [provider["extra"]["python"]["provider_source"], *provider["extra"]["python"]["model_sources"]]:
        assert (ROOT / source).is_file()
    assert manifest["network"]["domains"] == ["api.helmcode.com"]


# ---------- behaviour, HTTP mocked ----------


def test_the_api_key_only_ever_goes_to_helmcode():
    assert API_BASE_URL == "https://api.helmcode.com/v1"
    stray = {"api_key": "sk-secret", "endpoint_url": "https://other.example/v1"}
    assert prepare_credentials(stray)["endpoint_url"] == API_BASE_URL
    provider = HelmcodeModelProvider.__new__(HelmcodeModelProvider)
    with patch(PROVIDER_GET, return_value=MagicMock(status_code=200)) as get:
        provider.validate_provider_credentials(stray)
    assert get.call_args.args[0] == f"{API_BASE_URL}/models"


def test_a_language_model_added_by_name_gets_a_chat_schema_from_its_form():
    model = HelmcodeLargeLanguageModel(schemas("llm"))
    form = {
        "api_key": "sk-secret",
        "context_size": "262144",
        "max_tokens_to_sample": "65536",
        "vision_support": "support",
    }
    schema = model.get_model_schema("qwen5-next", form)
    assert schema.fetch_from == FetchFrom.CUSTOMIZABLE_MODEL
    assert schema.model_properties[ModelPropertyKey.MODE] == "chat"
    assert schema.model_properties[ModelPropertyKey.CONTEXT_SIZE] == 262144
    assert next(r for r in schema.parameter_rules if r.name == "max_tokens").max == 65536
    features = {f.value for f in schema.features}
    assert {"multi-tool-call", "stream-tool-call", "vision"} <= features
    # A shipped model keeps its own file, whatever the form says.
    assert model.get_model_schema("gemma4", form).fetch_from == FetchFrom.PREDEFINED_MODEL


def test_the_setup_form_asks_only_for_the_api_key():
    provider = yaml.safe_load((ROOT / "provider/helmcode.yaml").read_text(encoding="utf-8"))
    fields = provider["provider_credential_schema"]["credential_form_schemas"]
    assert [field["variable"] for field in fields] == ["api_key"]
    by_name = provider["model_credential_schema"]["credential_form_schemas"]
    assert "endpoint_url" not in [field["variable"] for field in by_name]


def test_provider_validation_calls_models_and_reports_a_bad_key_without_echoing_it():
    provider = HelmcodeModelProvider.__new__(HelmcodeModelProvider)
    with patch(PROVIDER_GET, return_value=MagicMock(status_code=200)) as get:
        provider.validate_provider_credentials({"api_key": "sk-secret"})
    assert get.call_args.args[0] == "https://api.helmcode.com/v1/models"
    assert get.call_args.kwargs["headers"] == {"Authorization": "Bearer sk-secret"}
    rejected = MagicMock(status_code=401, text="sk-secret is invalid")
    with patch(PROVIDER_GET, return_value=rejected), pytest.raises(CredentialsValidateFailedError) as error:
        provider.validate_provider_credentials({"api_key": "sk-secret"})
    assert "sk-secret" not in str(error.value)
    with pytest.raises(CredentialsValidateFailedError):
        provider.validate_provider_credentials({"api_key": " "})


def test_chat_request_goes_to_helmcode_with_tools_and_without_the_dify_user():
    response = MagicMock(status_code=200)
    response.json.return_value = {
        "id": "1",
        "object": "chat.completion",
        "model": "qwen3.6",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4},
    }
    tool = PromptMessageTool(name="get_weather", description="Get weather", parameters={"type": "object"})
    model = HelmcodeLargeLanguageModel(schemas("llm"))
    with patch(LLM_POST, return_value=response) as post:
        result = model._invoke(
            "qwen3.6",
            {"api_key": "sk-secret"},
            [UserPromptMessage(content="Hello")],
            {"reasoning_effort": "none", "max_tokens": 16},
            tools=[tool],
            stream=False,
            user="dify-end-user-1",
        )
    body = post.call_args.kwargs.get("json") or json.loads(post.call_args.kwargs["data"])
    assert post.call_args.args[0] == "https://api.helmcode.com/v1/chat/completions"
    assert body["model"] == "qwen3.6"
    assert body["reasoning_effort"] == "none"
    assert body["tools"][0]["function"]["name"] == "get_weather"
    assert "user" not in body
    assert "stream_options" not in body
    assert result.message.content == "ok"
    assert result.usage.total_tokens == 4


# ---------- errors: Dify shows typed errors as plain text and anything else as JSON with a traceback ----------

ADD_ON = "This API key does not include SOTA models, so it cannot use glm5.3."


def http_response(status: int, message: str) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response.url = "https://api.helmcode.com/v1/test"
    response._content = json.dumps({"error": {"message": message, "code": str(status)}}).encode()
    return response


def chat_error(response) -> InvokeError:
    model = HelmcodeLargeLanguageModel(schemas("llm"))
    with patch(LLM_POST, return_value=response), pytest.raises(InvokeError) as error:
        list(model.invoke("glm5.3", {"api_key": "sk-secret"}, [UserPromptMessage(content="Hello")], {}))
    return error.value


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (400, InvokeBadRequestError),
        (401, InvokeAuthorizationError),
        (402, InvokeBadRequestError),
        (403, InvokeBadRequestError),
        (429, InvokeRateLimitError),
    ],
)
def test_chat_error_is_typed_and_shows_only_the_api_message(status, expected):
    error = chat_error(http_response(status, ADD_ON))
    assert type(error) is expected
    assert str(error) == f"[Helmcode] {ADD_ON}"


def test_server_error_does_not_show_internal_details():
    error = chat_error(http_response(500, "handler() missing 1 required argument"))
    assert type(error) is InvokeServerUnavailableError
    assert str(error) == "[Helmcode] The service is temporarily unavailable (HTTP 500). Try again in a moment."


def test_error_without_a_json_body_does_not_show_the_body():
    response = http_response(404, "")
    response._content = b"<html>not found</html>"
    assert str(chat_error(response)) == "[Helmcode] The request failed (HTTP 404)."


@pytest.mark.parametrize(
    ("code", "expected", "text"),
    [
        ("429", InvokeRateLimitError, "Too many requests."),
        ("500", InvokeServerUnavailableError, "temporarily unavailable (HTTP 500)"),
        (None, InvokeServerUnavailableError, "temporarily unavailable. Try again"),
    ],
)
def test_error_in_the_middle_of_a_stream_is_typed(code, expected, text):
    response = MagicMock(status_code=200, encoding="utf-8")
    event = {"error": {"message": "Too many requests.", "code": code}}
    response.iter_lines.return_value = iter([f"data: {json.dumps(event)}"])
    error = chat_error(response)
    assert type(error) is expected
    assert text in str(error)


def test_network_failure_is_a_connection_error():
    model = HelmcodeLargeLanguageModel(schemas("llm"))
    with patch(LLM_POST, side_effect=requests.ReadTimeout("read timed out")), pytest.raises(InvokeConnectionError):
        list(model.invoke("qwen3.6", {"api_key": "sk-secret"}, [UserPromptMessage(content="Hello")], {}))


@pytest.mark.parametrize(
    ("kind", "model_class", "call"),
    [
        ("text_embedding", HelmcodeTextEmbeddingModel, lambda m, c: m.invoke("qwen3-embedding", c, ["text"])),
        ("rerank", HelmcodeRerankModel, lambda m, c: m.invoke("rerank", c, "query", ["doc"])),
        ("speech2text", HelmcodeSpeech2TextModel, lambda m, c: m.invoke("whisper", c, io.BytesIO(b"audio"))),
        ("tts", HelmcodeText2SpeechModel, lambda m, c: list(m.invoke("kokoro", "tenant", c, "Hello", "af_heart"))),
    ],
)
def test_other_model_types_show_only_the_api_message(kind, model_class, call):
    model = model_class(schemas(kind))
    with (
        patch("requests.sessions.Session.request", return_value=http_response(402, ADD_ON)),
        pytest.raises(InvokeBadRequestError) as error,
    ):
        call(model, {"api_key": "sk-secret"})
    assert str(error.value) == f"[Helmcode] {ADD_ON}"


# ---------- live: real calls, few and small ----------

live = pytest.mark.live
KEY = os.environ.get("HELMCODE_API_KEY", "")
CREDS = {"api_key": KEY}
RED_PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="  # noqa: E501


@live
def test_live_provider_key_is_accepted():
    HelmcodeModelProvider.__new__(HelmcodeModelProvider).validate_provider_credentials(CREDS)


@live
@pytest.mark.parametrize("model_id", [s.model for s in schemas("llm")])
def test_live_chat_streams_text_and_real_usage(model_id):
    model = HelmcodeLargeLanguageModel(schemas("llm"))
    effort = "low" if model_id.startswith("glm5.3") else "none"
    chunks = list(
        model._invoke(
            model_id,
            dict(CREDS),
            [UserPromptMessage(content="Reply with the single word: ready")],
            {"max_tokens": 200, "reasoning_effort": effort},
            stream=True,
        )
    )
    text = "".join(c.delta.message.content or "" for c in chunks if isinstance(c.delta.message.content, str))
    usage = [c.delta.usage for c in chunks if c.delta.usage]
    assert "ready" in text.lower()
    assert usage and usage[-1].prompt_tokens > 0 and usage[-1].completion_tokens > 0


@live
def test_live_streamed_tool_call():
    tool = PromptMessageTool(
        name="get_weather",
        description="Get the weather in a city",
        parameters={"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
    )
    model = HelmcodeLargeLanguageModel(schemas("llm"))
    chunks = list(
        model._invoke(
            "qwen3.6",
            dict(CREDS),
            [UserPromptMessage(content="What is the weather in Madrid? Use the tool.")],
            {"max_tokens": 200, "reasoning_effort": "none"},
            tools=[tool],
            stream=True,
        )
    )
    calls = [call for c in chunks for call in (c.delta.message.tool_calls or [])]
    assert calls and calls[0].function.name == "get_weather"
    assert "Madrid" in "".join(call.function.arguments for call in calls)


@live
def test_live_vision():
    model = HelmcodeLargeLanguageModel(schemas("llm"))
    result = model._invoke(
        "gemma4",
        dict(CREDS),
        [
            UserPromptMessage(
                content=[
                    TextPromptMessageContent(data="What single colour fills this image? One word."),
                    ImagePromptMessageContent(format="png", mime_type="image/png", url=RED_PNG),
                ]
            )
        ],
        {"max_tokens": 50, "reasoning_effort": "none"},
        stream=False,
    )
    assert "red" in result.message.content.lower()


@live
def test_live_model_credentials_validation():
    HelmcodeLargeLanguageModel(schemas("llm")).validate_credentials("qwen3.6", dict(CREDS))
    HelmcodeTextEmbeddingModel(schemas("text_embedding")).validate_credentials("qwen3-embedding", dict(CREDS))
    HelmcodeRerankModel(schemas("rerank")).validate_credentials("rerank", dict(CREDS))


@live
def test_live_embeddings_batch():
    model = HelmcodeTextEmbeddingModel(schemas("text_embedding"))
    result = model._invoke("qwen3-embedding", dict(CREDS), [f"Sentence number {i}." for i in range(40)])
    assert len(result.embeddings) == 40
    assert len(result.embeddings[0]) == 4096
    assert result.usage.tokens > 0


@live
def test_live_rerank_orders_by_relevance():
    model = HelmcodeRerankModel(schemas("rerank"))
    docs = ["Bananas are yellow.", "Paris is the capital of France.", "Whisper transcribes audio."]
    result = model._invoke("rerank", dict(CREDS), "capital of France", docs, top_n=2)
    assert result.docs[0].index == 1
    assert len(result.docs) == 2


@live
def test_live_text_to_speech_then_speech_to_text():
    tts = HelmcodeText2SpeechModel(schemas("tts"))
    voices = tts.get_tts_model_voices("kokoro", dict(CREDS))
    assert {"name": "Heart (English, female)", "value": "af_heart"} in voices
    assert [v["value"] for v in tts.get_tts_model_voices("kokoro", dict(CREDS), "es-ES")] == ["ef_dora", "em_alex"]
    sentence = "The quick brown fox jumps over the lazy dog."
    audio = b"".join(tts._invoke("kokoro", "tenant", dict(CREDS), sentence, "af_heart"))
    assert len(audio) > 2000
    speech = io.BytesIO(audio)
    speech.name = "speech.mp3"
    text = HelmcodeSpeech2TextModel(schemas("speech2text"))._invoke("whisper", dict(CREDS), speech)
    assert "fox" in text.lower()
