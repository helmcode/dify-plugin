from collections.abc import Generator

from dify_plugin.interfaces.model.openai_compatible.tts import OAICompatText2SpeechModel
from dify_plugin.interfaces.model.tts_model import TTSModel

from models.common import HelmcodeErrorMixin, prepare_credentials


class HelmcodeText2SpeechModel(HelmcodeErrorMixin, OAICompatText2SpeechModel):
    """Text-to-speech served by Helmcode at /v1/audio/speech."""

    def _invoke(
        self,
        model: str,
        tenant_id: str,
        credentials: dict,
        content_text: str,
        voice: str,
        user: str | None = None,
    ) -> Generator[bytes, None, None]:
        return super()._invoke(model, tenant_id, prepare_credentials(credentials), content_text, voice, None)

    def validate_credentials(self, model: str, credentials: dict) -> None:
        super().validate_credentials(model, prepare_credentials(credentials))

    def get_tts_model_voices(self, model: str, credentials: dict, language: str | None = None) -> list | None:
        # The OpenAI-compatible base reads voices from a credentials form. Here they
        # come from the model file shipped with the plugin, as in Dify's base class.
        return TTSModel.get_tts_model_voices(self, model, credentials, language)
