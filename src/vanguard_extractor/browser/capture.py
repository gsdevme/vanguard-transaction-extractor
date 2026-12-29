"""Record raw browser traffic (HTML documents + JSON/XHR) to disk.

The recorder writes every interesting response body to a capture directory and
appends a line to a JSONL manifest describing it. Parsing happens later against
these files — the recorder itself makes no attempt to interpret them.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlparse

if TYPE_CHECKING:
    from playwright.sync_api import BrowserContext, Page, Response

logger = logging.getLogger("vanguard_extractor.capture")

_EXTENSIONS = {
    "application/json": "json",
    "text/html": "html",
    "application/xhtml+xml": "html",
    "text/plain": "txt",
}

# Only Vanguard's own hosts are worth saving; everything else is third-party
# analytics/consent/bot-detection traffic.
_FIRST_PARTY_SUFFIXES = ("vanguardinvestor.co.uk", "vanguard.com")

# First-party endpoints that are still pure noise for our purposes.
_NOISE_PATH_MARKERS = ("csp-violation", "onetrust")

_SECURE_API_HOST = "secure.vanguardinvestor.co.uk"


def extension_for(content_type: str) -> str:
    """Map a Content-Type to a file extension (falls back to ``bin``)."""
    main = content_type.split(";", 1)[0].strip().lower()
    return _EXTENSIONS.get(main, "bin")


def slugify_url(url: str, *, max_len: int = 60) -> str:
    """Build a filesystem-safe slug from a URL path."""
    path = (urlparse(url).path or "/").strip("/")
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", path).strip("-").lower()
    return (slug or "root")[:max_len]


def is_interesting(content_type: str, resource_type: str) -> bool:
    """Whether a response is worth saving: HTML documents and JSON payloads."""
    return resource_type == "document" or "json" in content_type.lower()


def is_first_party(url: str) -> bool:
    """Whether a URL is on one of Vanguard's own hosts."""
    host = (urlparse(url).hostname or "").lower()
    return any(host == s or host.endswith("." + s) for s in _FIRST_PARTY_SUFFIXES)


def is_noise(url: str) -> bool:
    """Whether a first-party URL is a known-noise endpoint (CSP reports, consent)."""
    path = urlparse(url).path.lower()
    return any(marker in path for marker in _NOISE_PATH_MARKERS)


def is_secure_api(url: str) -> bool:
    """Whether a URL is a secure-origin API call, whose request body is safe to record.

    Requests elsewhere, notably the login flow, can carry credentials.
    """
    parsed = urlparse(url)
    return parsed.hostname == _SECURE_API_HOST and "/api/" in parsed.path.lower()


@dataclass(frozen=True, slots=True)
class ManifestEntry:
    index: int
    method: str
    status: int
    resource_type: str
    content_type: str
    url: str
    file: str
    request_body: str | None = None
    """POST payload of a secure API call; None for every other request."""


class CaptureRecorder:
    """Saves interesting responses (and DOM snapshots) under ``out_dir``."""

    def __init__(self, out_dir: Path) -> None:
        self.out_dir = out_dir
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self._index = 0
        self._entries: list[ManifestEntry] = []

    def attach(self, context: BrowserContext) -> None:
        """Start recording responses across all pages in ``context``."""
        context.on("response", self._on_response)

    def _on_response(self, response: Response) -> None:
        try:
            url = response.url
            if not is_first_party(url) or is_noise(url):
                return
            resource_type = response.request.resource_type
            content_type = response.headers.get("content-type", "")
            if not is_interesting(content_type, resource_type):
                return
            body = response.body()
        except Exception as exc:  # network errors / bodiless responses
            logger.debug("skipping response %s: %s", getattr(response, "url", "?"), exc)
            return

        self._index += 1
        name = f"{self._index:04d}_{slugify_url(response.url)}.{extension_for(content_type)}"
        (self.out_dir / name).write_bytes(body)
        self._entries.append(
            ManifestEntry(
                index=self._index,
                method=response.request.method,
                status=response.status,
                resource_type=resource_type,
                content_type=content_type,
                url=response.url,
                file=name,
                request_body=response.request.post_data if is_secure_api(response.url) else None,
            )
        )
        logger.info("captured %s %s -> %s", response.request.method, response.url, name)

    def snapshot(self, page: Page, label: str) -> None:
        """Save the current rendered DOM of ``page`` as a snapshot."""
        self._index += 1
        name = f"{self._index:04d}_snapshot_{slugify_url(label, max_len=40)}.html"
        (self.out_dir / name).write_text(page.content(), encoding="utf-8")
        self._entries.append(
            ManifestEntry(
                index=self._index,
                method="SNAPSHOT",
                status=0,
                resource_type="snapshot",
                content_type="text/html",
                url=page.url,
                file=name,
            )
        )
        logger.info("snapshot %s -> %s", page.url, name)

    def write_manifest(self) -> Path:
        """Write the JSONL manifest and return its path."""
        manifest = self.out_dir / "manifest.jsonl"
        with manifest.open("w", encoding="utf-8") as fh:
            for entry in self._entries:
                fh.write(json.dumps(asdict(entry)) + "\n")
        return manifest

    @property
    def count(self) -> int:
        return len(self._entries)
