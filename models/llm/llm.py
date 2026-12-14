from collections.abc import Generator

from dify_plugin.entities.model.llm import LLMResult
from dify_plugin.entities.model.message import PromptMessage, PromptMessageTool
from dify_plugin.interfaces.model.openai_compatible.llm import OAICompatLargeLanguageModel

from models.common import prepare_credentials


class HelmcodeLargeLanguageModel(OAICompatLargeLanguageModel):
    """Chat models served by Helmcode through its OpenAI-compatible API."""

    def _credentials(self, credentials: dict) -> dict:
        prepared = prepare_credentials(credentials)
        prepared["mode"] = "chat"
        # Every Helmcode language model takes the `tools` field, streamed or not.
        prepared.setdefault("function_calling_type", "tool_call")
        prepared.setdefault("stream_function_calling", "supported")
        return prepared

    def _invoke(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        model_parameters: dict,
        tools: list[PromptMessageTool] | None = None,
        stop: list[str] | None = None,
        stream: bool = True,
        user: str | None = None,
    ) -> LLMResult | Generator:
        parameters = dict(model_parameters)
        if stream:
            # Ask for token usage in the last streamed chunk, so Dify logs real counts.
            parameters["stream_options"] = {"include_usage": True}
        return super()._invoke(
            model,
            self._credentials(credentials),
            prompt_messages,
            parameters,
            tools,
            stop,
            stream,
            None,  # Dify's end-user id stays in Dify.
        )

    def get_num_tokens(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        tools: list[PromptMessageTool] | None = None,
    ) -> int:
        return super().get_num_tokens(model, self._credentials(credentials), prompt_messages, tools)

    def validate_credentials(self, model: str, credentials: dict) -> None:
        super().validate_credentials(model, self._credentials(credentials))
