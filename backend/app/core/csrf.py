
from urllib.parse import urlsplit

from fastapi import HTTPException, Request, status

from app.core.config import get_settings


def _normalize_origin(value: str) -> tuple[str, str, int] | None:
    """Return a normalized HTTP(S) origin, or None when it is not valid."""

    try:
        parsed = urlsplit(value)
        scheme = parsed.scheme.lower()
        hostname = parsed.hostname.lower() if parsed.hostname else None
        port = parsed.port
    except ValueError:
        return None

    if (
        scheme not in {"http", "https"}
        or not hostname
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
    ):
        return None

    if port is None:
        port = 80 if scheme == "http" else 443

    return scheme, hostname, port


def validate_request_origin(request: Request) -> None:
    """Require requests to originate from the configured frontend."""

    origin = request.headers.get("origin")

    if not origin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Request origin is required.",
        )

    supplied_origin = _normalize_origin(origin)
    trusted_origin = _normalize_origin(get_settings().frontend_url)

    if supplied_origin is None or trusted_origin is None or supplied_origin != trusted_origin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Request origin is not allowed.",
        )
