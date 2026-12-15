from typing import IO

from dify_plugin.interfaces.model.openai_compatible.speech2text import OAICompatSpeech2TextModel

from models.common import HelmcodeErrorMixin, prepare_credentials


class HelmcodeSpeech2TextModel(HelmcodeErrorMixin, OAICompatSpeech2TextModel):
    """Speech-to-text served by Helmcode at /v1/audio/transcriptions."""

    def _invoke(self, model: str, credentials: dict, file: IO[bytes], user: str | None = None) -> str:
        return super()._invoke(model, prepare_credentials(credentials), file, None)

    def validate_credentials(self, model: str, credentials: dict) -> None:
        super().validate_credentials(model, prepare_credentials(credentials))
