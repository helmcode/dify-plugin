"""End-to-end check through the plugin runtime, without a Dify installation.

Starts the plugin the way Dify's serverless runtime does (`python -m main` with
INSTALL_METHOD=serverless) and sends it the requests the Dify plugin daemon sends:
validate the key, read each model's schema, chat, embed, rerank, list voices, speak.
This exercises what the unit tests cannot: the manifest, the provider YAML and
the model files as the SDK loads them.

    HELMCODE_API_KEY=... python tests/runtime_check.py

It makes about ten small calls to the Helmcode API.
"""

import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
PORT = int(os.environ.get("RUNTIME_CHECK_PORT", "8097"))
URL = f"http://127.0.0.1:{PORT}"
KEY = os.environ.get("HELMCODE_API_KEY", "")


def invoke(data: dict) -> list[dict]:
    """Send one daemon request and return the plugin's streamed responses."""
    body = {"event": "request", "session_id": uuid.uuid4().hex, "data": {"user_id": "runtime-check", **data}}
    with requests.post(f"{URL}/invoke", json=body, stream=True, timeout=180) as response:
        response.raise_for_status()
        lines = [json.loads(line) for line in response.iter_lines() if line.strip()]
    for line in lines:
        data = line.get("data") or {}
        if line.get("event") == "error" or (isinstance(data, dict) and data.get("type") == "error"):
            error = data.get("data") or {}
            raise RuntimeError(f"{error.get('error_type', 'error')}: {error.get('message', json.dumps(line)[:300])}")
    return lines


def payloads(lines: list[dict]) -> list[dict]:
    """The `data` of every streamed session message."""
    out = []
    for line in lines:
        data = line.get("data") or {}
        if isinstance(data, dict) and data.get("type") == "stream":
            out.append(data.get("data") or {})
    return out


def model(model_type: str, name: str, **extra) -> dict:
    return {
        "type": "model",
        "provider": "helmcode",
        "model_type": model_type,
        "model": name,
        "credentials": {"api_key": KEY},
        **extra,
    }


def main() -> int:
    if not KEY:
        print("Set HELMCODE_API_KEY.")
        return 2
    env = {**os.environ, "INSTALL_METHOD": "serverless", "SERVERLESS_HOST": "127.0.0.1", "SERVERLESS_PORT": str(PORT)}
    process = subprocess.Popen(
        [sys.executable, "-m", "main"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    results: list[tuple[str, bool, str]] = []

    def check(name: str, run) -> None:
        try:
            results.append((name, True, str(run())))
        except Exception as error:  # report every failure, then exit non-zero
            results.append((name, False, f"{type(error).__name__}: {str(error)[:300]}".replace(KEY, "<key>")))

    try:
        for _ in range(60):
            try:
                if requests.get(f"{URL}/health", timeout=2).status_code == 200:
                    break
            except requests.RequestException:
                time.sleep(1)
        else:
            print("The plugin did not start.")
            return 1

        def provider_key():
            invoke(
                {
                    "type": "model",
                    "action": "validate_provider_credentials",
                    "provider": "helmcode",
                    "credentials": {"api_key": KEY},
                }
            )
            return "accepted"

        def bad_key():
            try:
                invoke(
                    {
                        "type": "model",
                        "action": "validate_provider_credentials",
                        "provider": "helmcode",
                        "credentials": {"api_key": "sk-not-a-real-key"},
                    }
                )
            except RuntimeError as error:
                assert "rejected the API key" in str(error), str(error)[:200]
                return "rejected with a clear message"
            raise AssertionError("a wrong key was accepted")

        def shipped(model_type: str, folder: str):
            """Each model file is served by the runtime as a predefined model."""

            def run():
                names = sorted(f.stem for f in (ROOT / "models" / folder).glob("*.yaml") if f.stem != "_position")
                for name in names:
                    out = payloads(invoke(model(model_type, name, action="get_ai_model_schemas")))
                    schema = out[0]["model_schema"]
                    assert schema["model"] == name and schema["fetch_from"] == "predefined-model", schema
                return ", ".join(names)

            return run

        def added_by_name():
            """A language model added by name gets its schema from the form, and answers."""
            form = {"api_key": KEY, "context_size": "262144", "max_tokens_to_sample": "65536"}
            name = "qwen3.6"  # a real id, asked for as a customizable model
            request = model("llm", "helmcode-custom-check", action="get_ai_model_schemas")
            request["credentials"] = form
            schema = payloads(invoke(request))[0]["model_schema"]
            assert schema["fetch_from"] == "customizable-model", schema
            assert schema["model_properties"]["context_size"] == 262144, schema["model_properties"]
            request = model("llm", name, action="validate_model_credentials")
            request["credentials"] = form
            payloads(invoke(request))
            return "schema from the form, credentials validated with a real call"

        def chat(name: str, effort: str):
            def run():
                out = payloads(
                    invoke(
                        model(
                            "llm",
                            name,
                            action="invoke_llm",
                            prompt_messages=[{"role": "user", "content": "Reply with the single word: ready"}],
                            model_parameters={"max_tokens": 200, "reasoning_effort": effort},
                            stop=None,
                            tools=None,
                            stream=True,
                        )
                    )
                )
                text = "".join(
                    p["delta"]["message"]["content"]
                    for p in out
                    if isinstance(p.get("delta", {}).get("message", {}).get("content"), str)
                )
                usage = [p["delta"]["usage"] for p in out if p.get("delta", {}).get("usage")]
                assert "ready" in text.lower(), text[:120]
                assert usage and usage[-1]["total_tokens"] > 0
                return f"{len(out)} chunks, {usage[-1]['total_tokens']} tokens"

            return run

        def embedding():
            out = payloads(
                invoke(
                    model(
                        "text-embedding",
                        "qwen3-embedding",
                        action="invoke_text_embedding",
                        texts=["Helmcode runs in the EU.", "Bananas are yellow."],
                        input_type="document",
                    )
                )
            )
            vectors = out[0]["embeddings"]
            assert len(vectors) == 2 and len(vectors[0]) == 4096
            return "2 vectors of 4096"

        def rerank():
            out = payloads(
                invoke(
                    model(
                        "rerank",
                        "rerank",
                        action="invoke_rerank",
                        query="capital of France",
                        docs=["Bananas are yellow.", "Paris is the capital of France."],
                        score_threshold=None,
                        top_n=2,
                    )
                )
            )
            assert out[0]["docs"][0]["index"] == 1
            return "most relevant passage first"

        def voices():
            out = payloads(invoke(model("tts", "kokoro", action="get_tts_model_voices", language=None)))
            names = [v["value"] for v in out[0]["voices"]]
            assert names == ["af_heart", "ef_dora", "em_alex"], names
            return ", ".join(names)

        def speech():
            out = payloads(
                invoke(
                    model(
                        "tts",
                        "kokoro",
                        action="invoke_tts",
                        content_text="Hello from Helmcode.",
                        voice="af_heart",
                        tenant_id="runtime-check",
                    )
                )
            )
            size = sum(len(p.get("result", "")) for p in out) // 2
            assert size > 2000, size
            return f"{size} bytes of audio"

        check("provider key", provider_key)
        check("wrong key", bad_key)
        check("language models", shipped("llm", "llm"))
        check("embedding model", shipped("text-embedding", "text_embedding"))
        check("rerank model", shipped("rerank", "rerank"))
        check("speech-to-text model", shipped("speech2text", "speech2text"))
        check("text-to-speech model", shipped("tts", "tts"))
        check("model added by name", added_by_name)
        check("chat glm5.3-flash", chat("glm5.3-flash", "low"))
        check("chat qwen3.6", chat("qwen3.6", "none"))
        check("embeddings", embedding)
        check("rerank", rerank)
        check("voices", voices)
        check("text to speech", speech)
    finally:
        process.terminate()

    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
