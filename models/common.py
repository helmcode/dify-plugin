"""Settings shared by every Helmcode model type."""

DEFAULT_ENDPOINT_URL = "https://api.helmcode.com/v1"


def build_endpoint_url(credentials: dict) -> str:
    """Return the API base URL: the one in the credentials, or Helmcode's shared API.

    A dedicated or on-premise Helmcode deployment has its own base URL; everybody
    else leaves the field empty.
    """
    endpoint_url = (credentials.get("endpoint_url") or "").strip()
    return endpoint_url.rstrip("/") if endpoint_url else DEFAULT_ENDPOINT_URL


def prepare_credentials(credentials: dict) -> dict:
    """Return a copy of the credentials with the resolved API base URL."""
    prepared = dict(credentials)
    prepared["endpoint_url"] = build_endpoint_url(prepared)
    return prepared
