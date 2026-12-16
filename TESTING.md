# Testing the plugin in Dify

Run this before every release. Three automated layers come first, all with `HELMCODE_API_KEY` in the environment:

1. `pytest`: offline, the model files and the requests the plugin builds.
2. `pytest -m live`: the plugin's model classes against the Helmcode API.
3. `python tests/runtime_check.py`: starts the plugin the way Dify's runtime does and sends it the requests Dify's plugin daemon sends (validate the key, read every model's schema, chat, embeddings, rerank, voices, speech).

The checklist below covers what only a real Dify can show: that the package installs and that each model type works from the interface.

Dify's submission form asks whether the plugin was tested on Dify Community Edition and on Dify Cloud. Do both, or write down in the pull request which one was skipped.

## 1. Build the package

```bash
# Dify's CLI: https://github.com/langgenius/dify-plugin-daemon/releases (dify-plugin-<os>-<arch>)
dify plugin package . -o helmcode-<version>.difypkg
```

## 2. Install it

**Dify Cloud** (https://cloud.dify.ai, a free workspace is enough): **Plugins > Install plugin > Local Package File**, and pick the `.difypkg`.

**Dify Community Edition** (Docker):

```bash
git clone --depth 1 https://github.com/langgenius/dify && cd dify/docker
cp .env.example .env
# A package that is not from the Marketplace is unsigned. Allow it:
echo "FORCE_VERIFYING_SIGNATURE=false" >> .env
docker compose up -d
```

Open http://localhost, create the admin account, then **Plugins > Install plugin > Local Package File**.

## 3. Checklist

Write the Dify version next to the date. Tick each line or note what happened.

| # | Step | Expected |
|---|---|---|
| 1 | Install the package | Helmcode appears under **Integrations > Model Provider** with its logo |
| 2 | **Setup**, paste a wrong key, save | Error "Helmcode rejected the API key", and the key is not shown in it |
| 3 | Paste a valid key, leave API Base URL empty, save | Saved. Seven LLMs, one embedding, one rerank, one speech-to-text and one TTS model are listed |
| 4 | New chatbot app, model `glm5.3-flash`, send "Hello" | A streamed answer. The thinking block shows the reasoning, apart from the answer |
| 5 | Same app, set **Reasoning Effort** to each option in turn | No error for any option of that model |
| 6 | Repeat step 4 with `deepseek-v4-flash`, `qwen4-35b-a3b`, `qwen4-35b-a3b-abl`, `qwen3.6`, `gemma4`, and `glm5.3` with a key that has the add-on | An answer from each |
| 6b | `glm5.3` with a key that does not have the add-on | A readable error from Helmcode, not a crash |
| 7 | Open **Logs** for the app | Token counts are above zero for the streamed messages; cost is 0 |
| 8 | Attach an image and ask what it shows (enable vision in the app) | The model describes the image |
| 9 | New agent app with a built-in tool (for example Current Time), mode Function Calling, ask the time | The tool is called and the answer uses its result |
| 10 | In a workflow, an LLM node with **Structured Output** and a small JSON schema | The node returns JSON that matches the schema |
| 11 | New knowledge base, embedding model `qwen3-embedding`, upload a PDF of 20+ pages | Indexing finishes with no rate-limit error |
| 12 | Retrieval settings: hybrid search with rerank model `rerank`, run a retrieval test | Passages come back ordered, with scores |
| 13 | **System Model Settings**: speech-to-text `whisper`, text-to-speech `kokoro`. In a chat app enable both, record a question, play the answer | The question is transcribed. The answer is read aloud. The three voices are offered |
| 14 | **Add Model**, type LLM, id `qwen3.6`, context 262144, answer length 8192, then use it in a chatbot app | Saved, listed under the provider, and it answers |
| 15 | Uninstall the plugin and install it again | Clean reinstall |

## 4. What to do with a failure

A failure in steps 4 to 14 that the live tests do not reproduce is a difference between Dify and the plugin SDK. Note the Dify version and the plugin daemon log (`docker compose logs plugin_daemon`), and fix it before sending the package.
