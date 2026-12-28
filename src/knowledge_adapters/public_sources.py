"""Shared helpers for public URL source adapters."""

from __future__ import annotations

import hashlib
import ipaddress
import re
import socket
from dataclasses import dataclass
from datetime import UTC, datetime
from http.client import HTTPMessage
from pathlib import Path
from typing import IO, Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

DEFAULT_USER_AGENT = "knowledge-adapters/0.8 public-source-ingestion"
DEFAULT_FETCH_TIMEOUT_SECONDS = 30
# 255-byte filename component minus the hyphen, 12-character hash, and .md.
MAX_OUTPUT_SLUG_LENGTH = 239


@dataclass(frozen=True)
class FetchedPublicResource:
    """One fetched public URL response held in memory."""

    url: str
    final_url: str
    content: bytes
    content_type: str
    content_charset: str | None
    retrieved_at: str


class _PublicRedirectHandler(HTTPRedirectHandler):
    """Reject non-public redirect targets before issuing the next request."""

    def redirect_request(
        self,
        req: Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> Request | None:
        validate_public_http_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_public_request(request: Request, timeout: int) -> Any:
    return build_opener(_PublicRedirectHandler()).open(request, timeout=timeout)


def fetch_public_url(
    url: str,
    *,
    accepted_content_types: tuple[str, ...],
    timeout_seconds: int = DEFAULT_FETCH_TIMEOUT_SECONDS,
    max_bytes: int,
) -> FetchedPublicResource:
    """Fetch one public HTTP(S) URL into memory."""
    validate_public_http_url(url)
    request = Request(
        url,
        headers={
            "Accept": ", ".join(accepted_content_types) if accepted_content_types else "*/*",
            "User-Agent": DEFAULT_USER_AGENT,
        },
    )
    try:
        with _open_public_request(request, timeout=timeout_seconds) as response:
            final_url = response.geturl()
            validate_public_http_url(final_url)
            headers = response.headers
            content_type = headers.get_content_type()
            content_charset = headers.get_content_charset()
            _validate_content_type(content_type, accepted_content_types)
            content_length = headers.get("Content-Length")
            if content_length is not None:
                effective_content_length = content_length.strip(" \t")
                if (
                    not effective_content_length
                    or not effective_content_length.isascii()
                    or not effective_content_length.isdecimal()
                ):
                    raise ValueError("Response Content-Length header is invalid.")
                declared_size = int(effective_content_length)
                if declared_size > max_bytes:
                    raise ValueError(
                        f"Response is too large: {content_length} bytes exceeds "
                        f"{max_bytes} byte limit."
                    )
            content = response.read(max_bytes + 1)
    except HTTPError as exc:
        raise ValueError(f"HTTP request failed for {url}: {exc.code} {exc.reason}.") from exc
    except URLError as exc:
        raise ValueError(f"Could not fetch {url}: {exc.reason}.") from exc
    except TimeoutError as exc:
        raise ValueError(f"Timed out fetching {url}.") from exc
    except OSError as exc:
        raise ValueError(f"Could not fetch {url}: {exc}.") from exc

    if len(content) > max_bytes:
        raise ValueError(f"Response is too large: exceeds {max_bytes} byte limit.")

    return FetchedPublicResource(
        url=url,
        final_url=final_url,
        content=content,
        content_type=content_type,
        content_charset=content_charset,
        retrieved_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    )


def validate_public_http_url(url: str) -> None:
    """Validate that a source URL stays on the public HTTP(S) surface."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("URL must use http or https.")
    if not parsed.netloc:
        raise ValueError("URL must include a host.")
    if parsed.username or parsed.password:
        raise ValueError("URL must not include embedded credentials.")
    try:
        hostname, _ = parsed.hostname, parsed.port
    except ValueError as exc:
        raise ValueError("URL host or port is invalid.") from exc
    if hostname is None or not hostname.strip():
        raise ValueError("URL must include a host.")

    _validate_public_hostname(hostname)


def _validate_public_hostname(hostname: str) -> None:
    normalized_hostname = hostname.rstrip(".").lower()
    if "%" in normalized_hostname:
        raise ValueError("URL host must not include an IPv6 zone identifier.")
    if normalized_hostname == "localhost" or normalized_hostname.endswith(".localhost"):
        raise ValueError("URL host must not be localhost or a .localhost hostname.")
    if normalized_hostname.endswith(".local"):
        raise ValueError("URL host must not be a .local hostname.")

    try:
        address = ipaddress.ip_address(normalized_hostname)
    except ValueError:
        try:
            address = ipaddress.ip_address(socket.inet_aton(normalized_hostname))
        except OSError:
            return

    _validate_public_address(address)


def _validate_public_address(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    """Apply one public-address policy to canonical and legacy IP spellings."""

    if address.is_loopback:
        raise ValueError("URL host must not be a loopback IP address.")
    if address.is_link_local:
        raise ValueError("URL host must not be a link-local IP address.")
    if address.is_multicast:
        raise ValueError("URL host must not be a multicast IP address.")
    if address.is_unspecified:
        raise ValueError("URL host must not be an unspecified IP address.")
    if address.is_reserved:
        raise ValueError("URL host must not be a reserved IP address.")
    if address.is_private:
        raise ValueError("URL host must not be a private IP address.")


def output_name_for_url(url: str) -> str:
    """Build a deterministic, collision-resistant markdown filename stem."""
    parsed = urlparse(url)
    path_name = Path(parsed.path).name
    if path_name:
        stem = Path(path_name).stem or path_name
    else:
        stem = parsed.netloc
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-._").lower()
    # Leave room for the URL hash and .md suffix within common file-name limits.
    slug = slug[:MAX_OUTPUT_SLUG_LENGTH].rstrip("-._") or "public-source"
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]
    return f"{slug}-{digest}"


def decode_text_response(content: bytes, charset: str | None) -> str:
    """Decode an HTTP text response using declared charset with UTF-8 fallback."""
    charset = charset or "utf-8"
    try:
        return content.decode(charset)
    except (LookupError, UnicodeDecodeError):
        return content.decode("utf-8", errors="replace")


def _validate_content_type(content_type: str, accepted_content_types: tuple[str, ...]) -> None:
    if not accepted_content_types:
        return
    if content_type in accepted_content_types:
        return
    accepted = ", ".join(accepted_content_types)
    raise ValueError(f"Unsupported content type {content_type!r}; expected one of: {accepted}.")
