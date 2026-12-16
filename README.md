# Helmcode for Dify

Model provider plugin that adds [Helmcode](https://helmcode.com) to Dify. Helmcode serves open-weight models through an OpenAI-compatible API, with no logging of prompts or answers.

Source: <https://github.com/helmcode/dify-plugin>

## Models

| Type | Model | Notes |
|---|---|---|
| LLM | `glm5.3-flash` | 1M context. Tools, vision, structured output. Reasoning effort: low, medium, high, max |
| LLM | `glm5.3` | 1M context. Tools, vision, structured output. Reasoning effort: low, medium, high, max. **Paid add-on per API key**: a key without it gets an error on this model |
| LLM | `deepseek-v4-flash` | DeepSeek V4.1 Flash. 1M context. Tools, vision, structured output. Reasoning effort: none to max |
| LLM | `qwen4-35b-a3b` | 262K context, answers up to 65,536 tokens. Tools, vision, structured output. Reasoning effort: none, low, high |
| LLM | `qwen4-35b-a3b-abl` | Abliterated variant of `qwen4-35b-a3b` for professional cybersecurity work. 262K context, answers up to 65,536 tokens. Tools, vision, structured output. Reasoning effort: none, low, high, xhigh |
| LLM | `qwen3.6` | 262K context. Tools, vision, structured output. Reasoning effort: none to max |
| LLM | `gemma4` | 262K context. Tools, vision, structured output. Reasoning effort: none to max |
| Text embedding | `qwen3-embedding` | 4096 dimensions, 100+ languages, 32 texts per request |
| Rerank | `rerank` | Qwen3 Reranker 8B |
| Speech to text | `whisper` | Files up to 25 MB, about 2 minutes |
| Text to speech | `kokoro` | Voices `af_heart` (English), `ef_dora` and `em_alex` (Spanish) |

The current catalogue and limits are in the [Helmcode docs](https://helmcode.com/docs/models).

**A model that is not in this list yet:** in **Model Provider > Helmcode**, choose **Add Model**, type LLM, and give its id with the values `GET /v1/models` lists for it (`max_input_tokens` as the context window, `max_output_tokens` as the answer length). Say whether it takes tools and images. The next plugin version adds it to the list with its full settings.

## Setup

1. Create an API key in the [Helmcode Dashboard](https://cloud.helmcode.com). You need a Helmcode account with a plan or prepaid credit.
2. In Dify, open **Integrations > Model Provider**, install **Helmcode** and click **Setup**.
3. Paste the key in **API Key** and save. The plugin checks it with `GET /v1/models`, which uses no tokens.
4. Leave **API Base URL** empty. Fill it in only if Helmcode runs a dedicated or on-premise deployment for you with its own `https://` URL.

The models are then available in every app, workflow and knowledge base of the workspace.

## Usage

- **Apps and agents.** Pick a Helmcode language model in the model selector. **Reasoning Effort** in the model parameters sets how much the model thinks before it answers; reasoning counts toward **Max Tokens** and is shown in Dify as the model's thinking.
- **Knowledge bases.** Choose `qwen3-embedding` as the embedding model and `rerank` as the rerank model in the retrieval settings. A knowledge base indexed with another embedding model has to be indexed again.
- **Voice.** Choose `whisper` and `kokoro` under the workspace's system model settings for speech-to-text and text-to-speech.

## Requirements and limits

- The plugin connects to `api.helmcode.com` over HTTPS. A self-hosted Dify needs outbound access to it.
- Each API key has its own rate limits, shared by everything in the workspace that uses the key: see [Rate limits](https://helmcode.com/docs/rate-limits). `qwen3-embedding` takes 60 requests a minute, `whisper` 10 and `kokoro` 15.
- **Cost in Dify's logs reads 0.** Helmcode plans and the GLM 5.3 add-on are billed per API key, not per token, so the plugin declares no per-token price. Token counts are the real ones reported by the API.

## Privacy

See [PRIVACY.md](PRIVACY.md).

## Development

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt pytest ruff pyyaml
.venv/bin/python -m pytest            # offline tests
.venv/bin/python -m pytest -m live    # a few real calls; reads the key from the HELMCODE_API_KEY environment variable
.venv/bin/python tests/runtime_check.py   # starts the plugin as Dify runs it and sends it Dify's requests
```

Adding or changing a model is one YAML file under `models/` and a version bump in `manifest.yaml`. Every push builds the package on Linux in GitHub Actions and attaches it to the run as an artifact; that file goes in a pull request to `langgenius/dify-plugins`. `TESTING.md` has the checklist to run in a Dify workspace before each release, and `SUBMISSION.md` the text of the pull request.

## Support

Questions and problems: support@helmcode.com, or an issue in this repository.

## License

[MIT](LICENSE)
