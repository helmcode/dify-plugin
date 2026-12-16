from collections.abc import Mapping

import requests
from dify_plugin import ModelProvider
from dify_plugin.errors.model import CredentialsValidateFailedError

from models.common import build_endpoint_url


class HelmcodeModelProvider(ModelProvider):
    def validate_provider_credentials(self, credentials: Mapping) -> None:
        """Check the API key with GET /models, which costs no tokens."""
        api_key = (credentials.get("api_key") or "").strip()
        if not api_key:
            raise CredentialsValidateFailedError("The Helmcode API key is required.")
        try:
            endpoint_url = build_endpoint_url(dict(credentials))
        except ValueError as ex:
            raise CredentialsValidateFailedError(str(ex)) from ex
        try:
            response = requests.get(
                f"{endpoint_url}/models",
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=(10, 30),
                allow_redirects=False,
            )
        except requests.RequestException as ex:
            raise CredentialsValidateFailedError(f"Could not reach {endpoint_url}: {type(ex).__name__}") from ex
        if response.status_code in (401, 403):
            raise CredentialsValidateFailedError("Helmcode rejected the API key. Check it in your Helmcode Dashboard.")
        if response.status_code != 200:
            raise CredentialsValidateFailedError(f"Helmcode answered HTTP {response.status_code} to GET /models.")
