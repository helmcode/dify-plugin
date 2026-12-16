# Maintaining the plugin

Maintainer: Borja Pérez (@borjaperfra). He reviews and merges every pull request here and answers Dify's reviewers on the Marketplace pull request.

## Adding a model Helmcode has launched

Workspaces can use a new language model the same day by adding it by name (**Add Model** in Dify, with the values from `GET /v1/models`). A release puts it in the list for everybody, with its full schema. These steps are written so an agent can run them; a person merges the result.

1. **Check that the model answers.** A model can be listed in `GET /v1/models` before it serves requests. Send one short chat request; on an error, stop and report it.
2. **Read its limits** from `GET /v1/models`: `max_input_tokens` is `context_size`, `max_output_tokens` is the `max_tokens` maximum.
3. **Probe what it supports**, one small request each (`max_tokens` 200 at most): a tool call, an image (a 16×16 PNG is enough), `response_format` `json_schema`, and every `reasoning_effort` value (`none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`). Declare only what answered without an error: the API rejects efforts a model does not take, and they differ between models of the same family.
4. **Write `models/<type>/<model-id>.yaml`.** Copy the file of the closest model of the same type and change only what the probes showed. Add the id to `models/llm/_position.yaml`, next to its family.
5. **Update the docs:** the model table in `README.md`, the model list in `TESTING.md` (steps 3 and 6) and in `SUBMISSION.md`.
6. **Bump `version` in `manifest.yaml`** (a new model is a minor version: 0.1.0 → 0.2.0; a fix is a patch).
7. **Run the checks** with `HELMCODE_API_KEY` set: `ruff check .`, `ruff format --check .`, `python -m pytest`, `python -m pytest -m live`, `python tests/runtime_check.py`. All must pass.
8. **Open a pull request here** with the probe results (what answered, what was rejected) in the description. Do not merge it.

## Releasing

After the pull request is merged:

1. Create a GitHub release whose tag is the manifest version (`0.2.0` or `v0.2.0`). The release notes are what Dify's reviewers read under "What changed": the models added or changed and what was tested.
2. The **Publish to the Dify Marketplace** workflow tests and packages the plugin and opens the pull request to `langgenius/dify-plugins` from the fork `helmcode/dify-plugins`.
3. Follow that pull request and answer Dify's reviewers. The new version reaches the Marketplace when Dify merges it.

The workflow needs the repository secret `PLUGIN_ACTION`: a classic personal access token with the `public_repo` scope, from the maintainer's GitHub account, which must be able to push to `helmcode/dify-plugins`. A fine-grained token cannot open a pull request in another organisation's repository.

## Before every release

Run the Dify Community Edition checklist in `TESTING.md` for anything that changes how the plugin behaves (code, a new model type, a new feature). A new model file of an existing type is covered by the live tests and the runtime check.
