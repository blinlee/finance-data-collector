from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
import html
import json
import re
from typing import Any

import httpx

from finance_data_collector.models.common import ProviderAttempt
from finance_data_collector.providers.ah_public import has_placeholder_literal
from finance_data_collector.providers.base import (
    ProviderAttemptEvidence,
    ProviderAttemptOutcome,
    ProviderRouteRole,
    ProviderRuntimeRoute,
)

JIN10_FLASH_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "x-app-id": "rU6QIu7JHe2gOUeR",
    "x-version": "1.0.0",
    "Referer": "https://www.jin10.com/",
}
JIN10_CALENDAR_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://rili.jin10.com/",
    "x-app-id": "sKKYe29sFuJaeOCJ",
    "x-version": "2.0",
    "Accept": "application/json",
    "Accept-Encoding": "identity",
}
JIN10_DATACENTER_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "x-app-id": "rU6QIu7JHe2gOUeR",
    "x-version": "1.0.0",
    "Referer": "https://datacenter.jin10.com/",
}
JIN10_XNEWS_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://xnews.jin10.com/",
}
JIN10_CALENDAR_BASE = "https://e0430d16720e4211b5e072c26205c890.z3c.jin10.com"


def clean_jin10_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = " ".join(value.strip().split())
    if not normalized or has_placeholder_literal(normalized):
        return None
    return normalized


def clean_jin10_string_list(value: Any) -> list[str]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        return []

    normalized: list[str] = []
    for item in value:
        cleaned = clean_jin10_text(item)
        if cleaned is not None:
            normalized.append(cleaned)
    return normalized


def build_jin10_gated_route(
    *,
    dimension_id: str,
    target_class: str,
    provider: str = "jin10_etf_flows",
    detail: str | None = None,
) -> ProviderRuntimeRoute:
    return ProviderRuntimeRoute(
        dimension_id=dimension_id,
        target_class=target_class,
        provider=provider,
        route_role=ProviderRouteRole.GATED_FALLBACK,
        attempt_evidence=ProviderAttemptEvidence.GATED_BEFORE_ENABLEMENT,
        detail=detail,
    )


def build_jin10_gated_attempt(
    *,
    provider: str = "jin10_etf_flows",
    detail: str | None = None,
) -> ProviderAttempt:
    return ProviderAttempt(
        provider=provider,
        route_role=ProviderRouteRole.GATED_FALLBACK,
        attempted=False,
        outcome=ProviderAttemptOutcome.GATED_BEFORE_ENABLEMENT,
        detail=detail,
    )


def jin10_get_json(url: str, *, headers: dict[str, str], timeout: float = 30.0) -> Any:
    response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.json()


def jin10_get_text(url: str, *, headers: dict[str, str], timeout: float = 30.0) -> str:
    response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.text


def fetch_jin10_flash(*, page: int = 1, channel: str = "-8200") -> list[dict[str, Any]]:
    payload = jin10_get_json(
        f"https://flash-api.jin10.com/get_flash_list?channel={channel}&vip=1&page={page}",
        headers=JIN10_FLASH_HEADERS,
    )
    return payload.get("data") or []


def fetch_jin10_calendar(date_str: str, *, category: str = "cj") -> list[dict[str, Any]]:
    payload = jin10_get_json(
        f"{JIN10_CALENDAR_BASE}/get/data?date={date_str}&category={category}",
        headers=JIN10_CALENDAR_HEADERS,
    )
    return payload.get("data") or []


def fetch_jin10_events(date_str: str, *, category: str = "cj") -> list[dict[str, Any]]:
    payload = jin10_get_json(
        f"{JIN10_CALENDAR_BASE}/get/event?date={date_str}&category={category}",
        headers=JIN10_CALENDAR_HEADERS,
    )
    return payload.get("data") or []


def fetch_jin10_holidays(*, category: str = "cj") -> dict[str, Any]:
    payload = jin10_get_json(
        f"{JIN10_CALENDAR_BASE}/page/holiday?category={category}",
        headers=JIN10_CALENDAR_HEADERS,
    )
    return payload.get("data") or {}


def fetch_jin10_jiedu(data_id: int | str) -> dict[str, Any]:
    payload = jin10_get_json(
        f"{JIN10_CALENDAR_BASE}/web/data/jiedu?id={data_id}",
        headers=JIN10_CALENDAR_HEADERS,
    )
    return payload.get("data") or {}


def fetch_jin10_indicator_list() -> list[dict[str, Any]]:
    payload = jin10_get_json(
        f"{JIN10_CALENDAR_BASE}/web/indicator_list",
        headers=JIN10_CALENDAR_HEADERS,
    )
    return payload.get("data") or []


def fetch_jin10_etf_dates(*, attr_id: int) -> list[str]:
    payload = jin10_get_json(
        f"https://datacenter-api.jin10.com/reports/dates?category=etf&attr_id={attr_id}",
        headers=JIN10_DATACENTER_HEADERS,
    )
    return payload.get("data") or []


def fetch_jin10_etf_report(*, attr_id: int, max_date: str) -> dict[str, Any]:
    payload = jin10_get_json(
        f"https://datacenter-api.jin10.com/reports/list_v2?category=etf&attr_id={attr_id}&max_date={max_date}",
        headers=JIN10_DATACENTER_HEADERS,
    )
    return payload.get("data") or {}


def fetch_jin10_xnews_listing(*, section_id: int = 53, page: int = 1) -> list[dict[str, Any]]:
    from bs4 import BeautifulSoup

    html_text = jin10_get_text(
        f"https://xnews.jin10.com/{section_id}/page/{page}",
        headers=JIN10_XNEWS_HEADERS,
    )
    soup = BeautifulSoup(html_text, "html.parser")
    items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href") or ""
        match = re.search(r"/details/(\d+)", href)
        if match is None:
            continue
        article_id = match.group(1)
        if article_id in seen_ids:
            continue
        seen_ids.add(article_id)
        title = clean_jin10_text(anchor.get_text(" ", strip=True))
        items.append(
            {
                "article_id": article_id,
                "url": f"https://xnews.jin10.com/details/{article_id}",
                "title": title,
            }
        )
    return items


def _decode_jin10_js_string(raw: str) -> str | None:
    cleaned = raw.strip().strip(";")
    if not cleaned:
        return None
    try:
        return json.loads(f'"{cleaned}"')
    except json.JSONDecodeError:
        return html.unescape(cleaned)


def fetch_jin10_xnews_detail(article_id: int | str) -> dict[str, Any]:
    html_text = jin10_get_text(
        f"https://xnews.jin10.com/details/{article_id}",
        headers=JIN10_XNEWS_HEADERS,
    )
    title_match = re.search(r"<title>(.*?)</title>", html_text, re.S)
    description_match = re.search(r'name="description" content="(.*?)"', html_text, re.S)
    published_match = re.search(r"display_datetime[^0-9]*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", html_text)

    title = clean_jin10_text(html.unescape(title_match.group(1)).replace("-市场参考-金十数据", "")) if title_match else None
    description = clean_jin10_text(html.unescape(description_match.group(1))) if description_match else None
    published_at = None
    if published_match:
        try:
            published_at = datetime.strptime(published_match.group(1), "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=timezone(timedelta(hours=8))
            ).isoformat()
        except ValueError:
            published_at = None

    return {
        "article_id": str(article_id),
        "url": f"https://xnews.jin10.com/details/{article_id}",
        "title": title,
        "summary": description,
        "published_at": published_at,
        "source": "金十数据",
        "content": description,
    }
