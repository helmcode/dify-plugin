## Plugin information

- **Author**: helmcode
- **Plugin name**: Helmcode (`helmcode`)
- **Version**: {{VERSION}}
- **Source repository**: https://github.com/helmcode/dify-plugin
- **Contact**: info@helmcode.com
- **Maintainer**: @borjaperfra

## Submission type

- [ ] New plugin
- [x] Version update

## What changed

{{NOTES}}

## Risk level

- [ ] Low risk
- [x] Medium risk
- [ ] High risk

Medium, because it sends user content (prompts, documents, audio) to an external service. Unchanged from the first release.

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

The plugin calls one host over HTTPS, `api.helmcode.com` (or an `https://` base URL the workspace admin sets for a dedicated Helmcode deployment). It runs no code or commands, touches no files or databases, and stores nothing. Data handling is described in `PRIVACY.md`.

## Validation

Opened by the release workflow of the source repository, which ran `ruff` and the offline tests and packaged the plugin with the Dify CLI. The live tests, the runtime check and the Dify Community Edition steps in `TESTING.md` are run before each release; the release notes above say what was tested.
