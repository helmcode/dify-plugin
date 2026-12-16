"""Settings and error handling shared by every Helmcode model type."""

import json
import re
from urllib.parse import urlsplit

from dify_plugin.errors.model import (
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeError,
    InvokeRateLimitError,
    InvokeServerUnavailableError,
)

DEFAULT_ENDPOINT_URL = "https://api.helmcode.com/v1"


def build_endpoint_url(credentials: dict) -> str:
    """Return the API base URL: the one in the credentials, or Helmcode's shared API.

    A dedicated or on-premise Helmcode deployment has its own base URL; everybody
    else leaves the field empty. Only https:// is accepted, so the API key never
    travels unencrypted.
    """
    endpoint_url = (credentials.get("endpoint_url") or "").strip()
    if not endpoint_url:
        return DEFAULT_ENDPOINT_URL
    parsed = urlsplit(endpoint_url)
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise ValueError("The API Base URL must start with https:// and include a host.")
    return endpoint_url.rstrip("/")


def prepare_credentials(credentials: dict) -> dict:
    """Return a copy of the credentials with the resolved API base URL."""
    prepared = dict(credentials)
    prepared["endpoint_url"] = build_endpoint_url(prepared)
    return prepared


class HelmcodeErrorMixin:
    """Turn a failed API call into a typed error that says only what the user needs.

    Dify shows the SDK's typed errors as plain text. Any other error reaches the
    user as JSON with a traceback and the plugin's internal paths.
    """

    def _transform_invoke_error(self, error: Exception) -> InvokeError:
        failure = _api_failure(error)
        return _typed_error(*failure) if failure else super()._transform_invoke_error(error)


def _api_failure(error: Exception) -> tuple[int | None, str | None] | None:
    """Return the HTTP status and message of a failed API call, or None for any other error."""
    for source in (error, error.__cause__):
        response = getattr(source, "response", None)
        if response is not None:
            return response.status_code, _parse_error_body(response.text)[1]
    if isinstance(error, ValueError) and error.args and isinstance(error.args[0], dict):
        # An error event in the middle of a streamed answer.
        return _read_error(error.args[0])
    if isinstance(error, InvokeError):
        # The SDK's chat model puts the status in the text; its speech models pass only the body.
        if match := re.fullmatch(r"API request failed with status code (\d+): (.*)", str(error), re.DOTALL):
            return int(match[1]), _parse_error_body(match[2])[1]
        if isinstance(error, InvokeBadRequestError):
            return _parse_error_body(str(error))
    return None


def _parse_error_body(body: str) -> tuple[int | None, str | None]:
    try:
        error = json.loads(body)["error"]
    except (ValueError, KeyError, TypeError):
        return None, None
    return _read_error(error) if isinstance(error, dict) else (None, None)


def _read_error(error: dict) -> tuple[int | None, str | None]:
    code = str(error.get("code") or "")
    return int(code) if code.isdigit() else None, error.get("message") or None


def _typed_error(status: int | None, message: str | None) -> InvokeError:
    suffix = f" (HTTP {status})" if status else ""
    if status is None or status >= 500:
        # The text of a server error is about the server's internals, not the request.
        return InvokeServerUnavailableError(
            f"[Helmcode] The service is temporarily unavailable{suffix}. Try again in a moment."
        )
    text = f"[Helmcode] {message or f'The request failed{suffix}.'}"
    if status == 401:
        return InvokeAuthorizationError(text)
    if status == 429:
        return InvokeRateLimitError(text)
    # 402 and 403 too: Dify replaces the text of an authorization error with "Incorrect API key".
    return InvokeBadRequestError(text)
