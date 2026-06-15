from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse
from uuid import uuid4

import httpx
from bs4 import BeautifulSoup

MAX_NAVIGATION_LINKS = 12
REQUEST_TIMEOUT_SECONDS = 10
USER_AGENT = "ZensorTakeHomeAuditBot/1.0"

ASSUMPTIONS = [
    "Primary navigation is detected from the first <nav> element; if absent, the header is used; if both are absent, homepage links are used.",
    "Only same-domain http/https links are crawled, with fragments removed and duplicate URLs normalized.",
    f"The crawler audits the homepage plus up to {MAX_NAVIGATION_LINKS} unique navigation links to keep runs predictable.",
    "JavaScript-rendered navigation is not executed; the crawler analyzes server-rendered HTML.",
]

ISSUE_LABELS = {
    "TITLE_MISSING": "Missing title",
    "TITLE_TOO_SHORT": "Title too short",
    "TITLE_TOO_LONG": "Title too long",
    "META_DESCRIPTION_MISSING": "Missing meta description",
    "META_DESCRIPTION_TOO_SHORT": "Meta description too short",
    "META_DESCRIPTION_TOO_LONG": "Meta description too long",
    "H1_MISSING": "Missing H1",
    "MULTIPLE_H1": "Multiple H1 tags",
    "CANONICAL_MISSING": "Missing canonical",
    "NOINDEX": "Noindex detected",
    "NON_200": "Non-200 status",
    "PAGE_TOO_LARGE": "Page larger than 2MB",
    "FETCH_FAILED": "Fetch failed",
}


def normalize_url(raw_url: str) -> str:
    parsed = urlparse(raw_url.strip())
    scheme = parsed.scheme or "https"
    netloc = parsed.netloc or parsed.path
    path = parsed.path if parsed.netloc else ""

    normalized = parsed._replace(
        scheme=scheme.lower(),
        netloc=netloc.lower(),
        path=path or "/",
        params="",
        fragment="",
    )
    return urlunparse(normalized)


def same_domain(url: str, root_url: str) -> bool:
    return urlparse(url).netloc.lower() == urlparse(root_url).netloc.lower()


def clean_link(href: str, base_url: str) -> str | None:
    if not href:
        return None

    absolute_url = urljoin(base_url, href)
    absolute_url, _fragment = urldefrag(absolute_url)
    parsed = urlparse(absolute_url)

    if parsed.scheme not in {"http", "https"}:
        return None

    return urlunparse(
        parsed._replace(
            scheme=parsed.scheme.lower(),
            netloc=parsed.netloc.lower(),
            path=parsed.path or "/",
            fragment="",
        )
    )


async def fetch_page(client: httpx.AsyncClient, url: str) -> tuple[int, bytes, str]:
    response = await client.get(url, follow_redirects=True)
    content_type = response.headers.get("content-type", "")
    return response.status_code, response.content, content_type


def extract_navigation_links(html: bytes, homepage_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    navigation = soup.find("nav") or soup.find("header") or soup
    links: list[str] = []
    seen = {homepage_url}

    for anchor in navigation.find_all("a", href=True):
        url = clean_link(anchor["href"], homepage_url)
        if not url or not same_domain(url, homepage_url) or url in seen:
            continue

        seen.add(url)
        links.append(url)

        if len(links) >= MAX_NAVIGATION_LINKS:
            break

    return links


def count_internal_links(soup: BeautifulSoup, page_url: str) -> int:
    links = set()
    for anchor in soup.find_all("a", href=True):
        url = clean_link(anchor["href"], page_url)
        if url and same_domain(url, page_url):
            links.add(url)
    return len(links)


def analyze_page(url: str, status_code: int, content: bytes, content_type: str) -> dict[str, Any]:
    issues: list[str] = []
    size_kb = round(len(content) / 1024, 1)

    if status_code < 200 or status_code >= 300:
        issues.append("NON_200")

    if size_kb > 2048:
        issues.append("PAGE_TOO_LARGE")

    is_html = (
        "html" in content_type.lower()
        or content.strip().startswith(b"<!DOCTYPE html")
        or b"<html" in content[:500].lower()
    )
    if not is_html:
        return {
            "url": url,
            "status_code": status_code,
            "issues": issues,
            "metrics": {
                "title_length": 0,
                "meta_description_length": 0,
                "h1_count": 0,
                "page_size_kb": size_kb,
                "internal_link_count": 0,
                "canonical_present": False,
                "noindex": False,
            },
        }

    soup = BeautifulSoup(content, "html.parser")
    title_text = soup.title.string.strip() if soup.title and soup.title.string else ""
    description_tag = soup.find(
        "meta",
        attrs={"name": lambda value: value and value.lower() == "description"},
    )
    description = description_tag.get("content", "").strip() if description_tag else ""
    canonical = soup.find("link", attrs={"rel": lambda value: value and "canonical" in value})
    robots = soup.find(
        "meta",
        attrs={"name": lambda value: value and value.lower() == "robots"},
    )
    robots_content = robots.get("content", "").lower() if robots else ""
    h1_count = len(soup.find_all("h1"))
    noindex = "noindex" in robots_content
    internal_link_count = count_internal_links(soup, url)

    title_length = len(title_text)
    description_length = len(description)

    if title_length == 0:
        issues.append("TITLE_MISSING")
    elif title_length < 30:
        issues.append("TITLE_TOO_SHORT")
    elif title_length > 65:
        issues.append("TITLE_TOO_LONG")

    if description_length == 0:
        issues.append("META_DESCRIPTION_MISSING")
    elif description_length < 70:
        issues.append("META_DESCRIPTION_TOO_SHORT")
    elif description_length > 160:
        issues.append("META_DESCRIPTION_TOO_LONG")

    if h1_count == 0:
        issues.append("H1_MISSING")
    elif h1_count > 1:
        issues.append("MULTIPLE_H1")

    if canonical is None:
        issues.append("CANONICAL_MISSING")

    if noindex:
        issues.append("NOINDEX")

    return {
        "url": url,
        "status_code": status_code,
        "issues": issues,
        "metrics": {
            "title_length": title_length,
            "meta_description_length": description_length,
            "h1_count": h1_count,
            "page_size_kb": size_kb,
            "internal_link_count": internal_link_count,
            "canonical_present": canonical is not None,
            "noindex": noindex,
        },
    }


def summarize_pages(pages: list[dict[str, Any]]) -> dict[str, int]:
    issue_counts = Counter(issue for page in pages for issue in page["issues"])
    summary = {
        "total_pages": len(pages),
        "missing_titles": issue_counts["TITLE_MISSING"],
        "multiple_h1": issue_counts["MULTIPLE_H1"],
        "noindex_pages": issue_counts["NOINDEX"],
        "non_200_pages": issue_counts["NON_200"],
    }

    for issue_code in ISSUE_LABELS:
        summary[issue_code.lower()] = issue_counts[issue_code]

    return summary


async def run_audit(raw_url: str) -> dict[str, Any]:
    homepage_url = normalize_url(raw_url)
    headers = {"User-Agent": USER_AGENT}
    pages: list[dict[str, Any]] = []

    async with httpx.AsyncClient(headers=headers, timeout=REQUEST_TIMEOUT_SECONDS) as client:
        try:
            homepage_status, homepage_content, homepage_content_type = await fetch_page(client, homepage_url)
            nav_links = extract_navigation_links(homepage_content, homepage_url)
            urls_to_audit = [homepage_url, *nav_links]
            pages.append(analyze_page(homepage_url, homepage_status, homepage_content, homepage_content_type))
        except Exception as error:  # noqa: BLE001
            urls_to_audit = [homepage_url]
            pages.append(
                {
                    "url": homepage_url,
                    "status_code": 0,
                    "issues": ["FETCH_FAILED"],
                    "metrics": {
                        "title_length": 0,
                        "meta_description_length": 0,
                        "h1_count": 0,
                        "page_size_kb": 0,
                        "internal_link_count": 0,
                        "canonical_present": False,
                        "noindex": False,
                        "error": str(error),
                    },
                }
            )

        for page_url in urls_to_audit[1:]:
            try:
                status_code, content, content_type = await fetch_page(client, page_url)
                pages.append(analyze_page(page_url, status_code, content, content_type))
            except Exception as error:  # noqa: BLE001
                pages.append(
                    {
                        "url": page_url,
                        "status_code": 0,
                        "issues": ["FETCH_FAILED"],
                        "metrics": {
                            "title_length": 0,
                            "meta_description_length": 0,
                            "h1_count": 0,
                            "page_size_kb": 0,
                            "internal_link_count": 0,
                            "canonical_present": False,
                            "noindex": False,
                            "error": str(error),
                        },
                    }
                )

    return {
        "audit_id": uuid4().hex[:12],
        "url": homepage_url,
        "status": "completed",
        "summary": summarize_pages(pages),
        "pages": pages,
        "assumptions": ASSUMPTIONS,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
