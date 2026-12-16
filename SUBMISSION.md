# Plugin Submission

Text for the pull request to `langgenius/dify-plugins`, which adds `helmcode/helmcode/helmcode-0.1.0.difypkg`.

## Plugin information

- **Author**: helmcode
- **Plugin name**: Helmcode (`helmcode`)
- **Version**: 0.1.0
- **Source repository**: https://github.com/helmcode/dify-plugin
- **Contact**: info@helmcode.com
- **Maintainer**: @borjaperfra

## Submission type

- [x] New plugin
- [ ] Version update

## What changed

First release of the official model provider plugin for [Helmcode](https://helmcode.com). Helmcode serves open-weight models through its own OpenAI-compatible API, with no logging of prompts or answers.

One plugin covers five model types, so a Dify workspace can run a whole RAG or voice application on one provider:

- **LLM**: `glm5.3-flash`, `glm5.3`, `deepseek-v4-flash`, `qwen4-35b-a3b`, `qwen4-35b-a3b-abl`, `qwen3.6`, `gemma4`, each declared with its real context window, output limit, tool calling, vision, structured output and its own `reasoning_effort` values.
- **Text embedding**: `qwen3-embedding` (4096 dimensions, batches of 32).
- **Rerank**: `rerank`.
- **Speech to text**: `whisper`. **Text to speech**: `kokoro`, with its voices.

A workspace can also add a Helmcode language model by name (customizable model), with its context window, answer length, tool calling and image support, so a model Helmcode launches can be used before the next plugin version lists it.

Regarding section 4 of the Marketplace curation policy: this is the provider's own plugin for its own API and catalogue, in the same position as the Scaleway plugin (#4086). Beyond forwarding chat completions it ships predefined, tested model definitions for five model types, reports real token usage on streamed answers, validates the key without spending tokens, and does not forward Dify's end-user identifier.

## Risk level

- [ ] Low risk
- [x] Medium risk
- [ ] High risk

Medium, because it sends user content (prompts, documents, audio) to an external service.

## Required checks

- [x] I have read and followed the [Marketplace submission requirements](https://github.com/langgenius/dify-plugins/blob/main/docs/plugin-submission-requirements.md).
- [x] I have read and comply with the [Plugin Development Guidelines](https://docs.dify.ai/en/develop-plugin/publishing/standards/contributor-covenant-code-of-conduct).
- [x] I tested this plugin on Dify Community Edition and Dify Cloud, or documented any limitation below.
- [x] The package contains only files needed at runtime.
- [x] The package does not contain secrets, local credentials, `.env` files, `.git` directories, virtual environments, caches, logs, or IDE files.
- [x] The package does not contain executables or bundled binaries, or I explained why they are required below.
- [x] The plugin README includes setup steps, usage instructions, required APIs or credentials, connection requirements, and the source repository link.
- [x] The plugin includes `PRIVACY.md` or a hosted privacy policy, and `manifest.yaml` references it.
- [x] All user-facing text is primarily in English, with any localized README files following the [i18n guidance](https://docs.dify.ai/en/develop-plugin/features-and-specs/plugin-types/multilingual-readme).

## Security and privacy notes

The plugin calls one fixed host over HTTPS, `api.helmcode.com` (or an `https://` base URL the workspace admin sets for a dedicated Helmcode deployment; any other scheme is rejected). It runs no code or commands, touches no files or databases, and stores nothing. Data handling is described in `PRIVACY.md`.

## Local validation

- `dify plugin package` (CLI v0.6.17): packaged, 35 files.
- `ruff check` and `ruff format --check`: clean.
- `pytest`: 37 offline tests passed. `pytest -m live`: 14 tests passed against `api.helmcode.com` (streamed chat with usage on all seven models, streamed tool call, vision, embeddings in a batch of 40, rerank, text to speech and speech to text).
- `tests/runtime_check.py`: the plugin started in serverless mode and answered 14 of 14 checks (key validation, a wrong key, the schema of all eleven models, a language model added by name, streamed chat, embeddings, rerank, voices, speech).
- `validate-difypkg.py` from `dify-marketplace-toolkit`: 0 blocking failures.
- `check_manifest_tags.py` and `check_packaging_rules.py` from this repository: 0 errors.
- Dify Community Edition 1.21.0 (Docker, 2026-12-15): installed from the package, then every step of `TESTING.md`: a wrong and a valid key, streamed chat with all six language models, every reasoning effort, token counts in the logs, images, an agent with a built-in tool, structured output, a knowledge base built from a PDF (401 segments) with hybrid search and rerank, speech to text, text to speech, and a reinstall. The steps were run through Dify's console API. `qwen4-35b-a3b-abl` and adding a language model by name came on 2026-12-16, after this run: both passed the live tests and the runtime check above.
- The error for an API key without the GLM 5.3 add-on was checked in the same Dify against a local server that returns the API's 402 answer.
- Dify Cloud: not tested.

## Reviewer notes

The model files declare no `pricing`: Helmcode plans are billed per API key rather than per token, and the README says that cost reads 0 in Dify.
