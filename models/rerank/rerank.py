from dify_plugin.entities.model.rerank import RerankResult
from dify_plugin.interfaces.model.openai_compatible.rerank import OAICompatRerankModel

from models.common import HelmcodeErrorMixin, prepare_credentials


class HelmcodeRerankModel(HelmcodeErrorMixin, OAICompatRerankModel):
    """Rerank model served by Helmcode at /v1/rerank."""

    def _invoke(
        self,
        model: str,
        credentials: dict,
        query: str,
        docs: list[str],
        score_threshold: float | None = None,
        top_n: int | None = None,
        user: str | None = None,
    ) -> RerankResult:
        return super()._invoke(model, prepare_credentials(credentials), query, docs, score_threshold, top_n, None)

    def validate_credentials(self, model: str, credentials: dict) -> None:
        super().validate_credentials(model, prepare_credentials(credentials))
