"""Load keywords from a CSV export or from the DataForSEO API."""

from __future__ import annotations

import base64
import csv
import http.client
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from .cluster import Keyword

INDIA = 2356
API_URL = "https://api.dataforseo.com/v3/dataforseo_labs/google/keyword_ideas/live"

KEYWORD_COLUMNS = ("keyword", "keywords", "query", "top queries", "search term")
VOLUME_COLUMNS = ("volume", "search volume", "search_volume", "avg. monthly searches")
CPC_COLUMNS = ("cpc", "cpc (usd)", "cost per click")
SUFFIXES = {
    "k": 1_000, "thousand": 1_000,
    "l": 100_000, "lac": 100_000, "lacs": 100_000, "lakh": 100_000, "lakhs": 100_000,
    "m": 1_000_000, "mn": 1_000_000, "million": 1_000_000,
    "cr": 10_000_000, "crore": 10_000_000, "crores": 10_000_000,
}


UNREADABLE = (
    "DataForSEO sent a reply that could not be read. "
    "You may have been charged, so check your DataForSEO account before trying again."
)


class SourceError(Exception):
    """A problem the user can fix. The message is shown as is."""


def parse_volume(raw: str | None) -> int | None:
    """Read "1,300", "1K", "2 lakhs" or a range such as "1K – 10K" (uses the low end)."""
    match = re.match(r"\s*([\d,]*\.?\d+)\s*([a-z]+)?", (raw or "").lower())
    if not match:
        return None
    return round(float(match[1].replace(",", "")) * SUFFIXES.get(match[2], 1))


def _parse_cpc(raw: str | None) -> float | None:
    match = re.search(r"\d+(\.\d+)?", (raw or "").replace(",", ""))
    return float(match[0]) if match else None


def _decode(data: bytes) -> str:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):  # Google Keyword Planner exports
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise SourceError("The file is not UTF-8. Save it again as 'CSV UTF-8'.") from None


def _find(header: list[str], names: tuple[str, ...]) -> int | None:
    return next((i for i, h in enumerate(header) if h.strip().lower() in names), None)


def read_csv(path: str | Path) -> list[Keyword]:
    """Read keywords from CSV or TSV. Title rows above the header are skipped."""
    try:
        text = _decode(Path(path).read_bytes())
    except OSError as e:
        raise SourceError(f"Could not read {path}: {e.strerror}") from None
    lines = text.splitlines()
    for start, line in enumerate(lines[:20]):
        delimiter = max("\t,;", key=line.count)
        header = next(csv.reader([line], delimiter=delimiter), [])
        keyword_col = _find(header, KEYWORD_COLUMNS)
        if keyword_col is not None:
            break
    else:
        raise SourceError(f'{path} needs a column named "keyword".')

    volume_col, cpc_col = _find(header, VOLUME_COLUMNS), _find(header, CPC_COLUMNS)

    def cell(row: list[str], col: int | None) -> str | None:
        return row[col] if col is not None and col < len(row) else None

    keywords = []
    for row in csv.reader(lines[start + 1:], delimiter=delimiter):
        keyword = (cell(row, keyword_col) or "").strip()
        if keyword:
            keywords.append(Keyword(
                keyword, parse_volume(cell(row, volume_col)), _parse_cpc(cell(row, cpc_col))
            ))
    if not keywords:
        raise SourceError(f"{path} has a header but no keywords.")
    return keywords


def parse_response(body: dict) -> tuple[list[Keyword], float]:
    """Return the keywords and the cost in USD from one API response."""
    if not isinstance(body, dict):
        raise SourceError(UNREADABLE)
    task = (body.get("tasks") or [{}])[0]
    for part in (body, task):
        if part.get("status_code") != 20000:
            raise SourceError(f"DataForSEO: {part.get('status_message', 'unknown error')}")
    items = [i for r in task.get("result") or [] for i in r.get("items") or []]
    keywords = []
    for item in items:
        if not item.get("keyword"):
            continue
        info = item.get("keyword_info") or {}
        keywords.append(Keyword(item["keyword"], info.get("search_volume"), info.get("cpc")))
    return keywords, float(body.get("cost") or 0)


def fetch_ideas(seeds: list[str], language: str = "hi", limit: int = 200) -> tuple[list[Keyword], float]:
    """Ask DataForSEO for keyword ideas in India. This call costs money."""
    login = os.environ.get("DATAFORSEO_LOGIN")
    password = os.environ.get("DATAFORSEO_PASSWORD")
    if not login or not password:
        raise SourceError("Set DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD first.")
    token = base64.b64encode(f"{login}:{password}".encode()).decode()
    payload = [{
        "keywords": seeds, "location_code": INDIA,
        "language_code": language, "limit": limit,
    }]
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            body = json.load(response)
    except urllib.error.HTTPError as e:
        hint = " Check your login and password." if e.code == 401 else ""
        raise SourceError(f"DataForSEO returned HTTP {e.code}.{hint}") from None
    except urllib.error.URLError as e:
        raise SourceError(f"Could not reach DataForSEO: {e.reason}") from None
    except (ValueError, OSError, http.client.HTTPException):  # bad JSON or a cut connection
        raise SourceError(UNREADABLE) from None
    return parse_response(body)
