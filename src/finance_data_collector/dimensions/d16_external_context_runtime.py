from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any

from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.governance import provider_governance_details
from finance_data_collector.providers.jin10 import (
    fetch_jin10_calendar,
    fetch_jin10_events,
    fetch_jin10_flash,
    fetch_jin10_holidays,
    fetch_jin10_jiedu,
    fetch_jin10_xnews_detail,
    fetch_jin10_xnews_listing,
)
from finance_data_collector.runtime.support.parse import _parse_iso_like_date, _to_float

_JIN10_FLASH_KEYWORDS = (
    "fed",
    "ecb",
    "boj",
    "tariff",
    "sanction",
    "opec",
    "oil",
    "cpi",
    "ppi",
    "pmi",
    "payroll",
    "usd",
    "dollar",
    "treasury",
    "yield",
    "geopolit",
    "conflict",
    "war",
    "关税",
    "制裁",
    "原油",
    "油价",
    "地缘",
    "美联储",
    "欧洲央行",
    "日本央行",
    "美元",
    "收益率",
)

_REGION_HINTS = {
    "us": "US",
    "united states": "US",
    "美国": "US",
    "euro": "EU",
    "ecb": "EU",
    "europe": "EU",
    "欧元区": "EU",
    "uk": "UK",
    "britain": "UK",
    "england": "UK",
    "英国": "UK",
    "japan": "JP",
    "boj": "JP",
    "日本": "JP",
    "hong kong": "HK",
    "香港": "HK",
    "china": "CN",
    "中国": "CN",
}


def _text_blob(*values: Any) -> str:
    return " ".join(str(value) for value in values if isinstance(value, str) and value.strip())



def _region_from_text(*values: Any) -> str:
    blob = _text_blob(*values).lower()
    for needle, region in _REGION_HINTS.items():
        if needle in blob:
            return region
    return "Global"



def _impact_channels(text: str) -> list[str]:
    lowered = text.lower()
    channels: list[str] = []
    for channel, needles in {
        "rates": ("yield", "treasury", "cpi", "ppi", "pmi", "payroll", "利率", "收益率"),
        "fx": ("usd", "dollar", "fx", "汇率", "美元"),
        "commodities": ("oil", "opec", "gold", "silver", "原油", "油价", "黄金", "白银"),
        "equities": ("tariff", "sanction", "export", "关税", "制裁", "股"),
    }.items():
        if any(needle in lowered for needle in needles):
            channels.append(channel)
    return channels or ["equities"]



def _risk_bias(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("tariff", "sanction", "conflict", "war", "opec", "关税", "制裁", "冲突", "战争")):
        return "risk_off"
    if any(token in lowered for token in ("cool", "de-escalat", "ceasefire", "回落", "缓和", "停火")):
        return "risk_on"
    return "mixed"



def _urgency(text: str, *, weight: float = 0.5, star: Any = None) -> float:
    score = weight
    if isinstance(star, (int, float, str)) and _to_float(star) is not None:
        score = max(score, min(1.0, (_to_float(star) or 0) / 5))
    if any(token in text.lower() for token in ("tariff", "sanction", "conflict", "war", "关税", "制裁", "冲突")):
        score = max(score, 0.82)
    return round(min(score, 1.0), 2)



def _d16_event(
    *,
    event_id: str,
    title: str,
    source: str,
    event_time: str | None,
    region: str,
    category: str,
    summary: str | None = None,
    evidence_refs: list[str] | None = None,
    uncertainty_flags: list[str] | None = None,
) -> dict[str, Any]:
    text = _text_blob(title, summary)
    return {
        "event_id": event_id,
        "event_time": event_time,
        "region": region,
        "category": category,
        "title": title,
        "source": source,
        "summary": summary,
        "impact_channels": _impact_channels(text),
        "affected_markets": ["cn_a", "hk"],
        "derived_metrics": {
            "global_risk_bias": _risk_bias(text),
            "urgency_score": _urgency(text),
        },
        "evidence_refs": evidence_refs or [],
        "uncertainty_flags": uncertainty_flags or [],
    }



def _d16_breakdown_type(category: str) -> str:
    if category == "macro_release":
        return "macro_release"
    if category == "holiday":
        return "holiday_time_context"
    if category == "background_explainer":
        return "background_explainer"
    return "policy_or_geopolitical"



def _d16_source_breakdown(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    for event in events:
        source = event.get("source")
        if not isinstance(source, str) or not source:
            continue
        entry_type = _d16_breakdown_type(str(event.get("category") or ""))
        key = (source, entry_type)
        bucket = grouped.setdefault(
            key,
            {"source": source, "type": entry_type, "item_count": 0, "effective_item_count": 0},
        )
        bucket["item_count"] += 1
        bucket["effective_item_count"] += 1
    return sorted(grouped.values(), key=lambda item: (-item["effective_item_count"], item["source"], item["type"]))



def _d16_top_topics(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}
    for event in events:
        category = str(event.get("category") or "")
        topic = {
            "macro_release": "Macro releases",
            "holiday": "Holiday timing",
            "background_explainer": "Background explainers",
        }.get(category, "Policy / geopolitical shocks")
        bucket = grouped.setdefault(
            topic,
            {
                "topic": topic,
                "topic_scope": "market_wide",
                "stance": event.get("derived_metrics", {}).get("global_risk_bias") or "neutral_or_mixed",
                "mention_count": 0,
            },
        )
        bucket["mention_count"] += 1
    return sorted(grouped.values(), key=lambda item: (-item["mention_count"], item["topic"]))[:4]



def _jin10_window_dates(*, observed_at: datetime, lookback_hours: int = 72) -> list[str]:
    start_at = observed_at - timedelta(hours=lookback_hours)
    cursor = start_at.date()
    end_date = observed_at.date()
    dates: list[str] = []
    while cursor <= end_date:
        dates.append(cursor.isoformat())
        cursor += timedelta(days=1)
    return dates



def _jin10_row_identity(
    row: dict[str, Any],
    *,
    primary_keys: tuple[str, ...],
    fallback_keys: tuple[str, ...],
) -> str | None:
    for key in primary_keys:
        value = row.get(key)
        if value not in (None, ""):
            return f"{key}:{value}"

    fallback_values = [str(row.get(key)).strip() for key in fallback_keys if row.get(key) not in (None, "")]
    if fallback_values:
        return "fallback:" + "|".join(fallback_values)
    return None



def _dedupe_jin10_rows(
    rows: list[dict[str, Any]],
    *,
    primary_keys: tuple[str, ...],
    fallback_keys: tuple[str, ...],
) -> list[dict[str, Any]]:
    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        identity = _jin10_row_identity(row, primary_keys=primary_keys, fallback_keys=fallback_keys)
        if identity is not None:
            if identity in seen:
                continue
            seen.add(identity)
        deduped.append(row)
    return deduped



def _submit_with_runtime_context(executor: ThreadPoolExecutor, fetcher):
    return executor.submit(fetcher)



def _resolve_parallel_results(task_map: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Exception]]:
    results: dict[str, Any] = {}
    errors: dict[str, Exception] = {}
    for task_name, future in task_map.items():
        try:
            results[task_name] = future.result()
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            errors[task_name] = exc
    return results, errors



def _within_d16_coverage_window(
    event_time: Any,
    *,
    coverage_window_start: datetime,
    coverage_window_end: datetime,
) -> bool:
    parsed = _parse_iso_like_date(event_time)
    if parsed is None:
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone(timedelta(hours=8)))
    return coverage_window_start <= parsed.astimezone(timezone.utc) <= coverage_window_end



def _unique_text_values(*values: Any) -> str | None:
    parts: list[str] = []
    for value in values:
        cleaned = _text_blob(value)
        if cleaned and cleaned not in parts:
            parts.append(cleaned)
    return " ".join(parts) if parts else None



def _jin10_calendar_data_id(event: dict[str, Any]) -> str | None:
    event_id = str(event.get("event_id") or "")
    if event_id.startswith("jin10-calendar-"):
        value = event_id.removeprefix("jin10-calendar-")
        return value or None
    return None



def _jin10_xnews_article_id(event: dict[str, Any]) -> str | None:
    event_id = str(event.get("event_id") or "")
    if event_id.startswith("jin10-xnews-"):
        value = event_id.removeprefix("jin10-xnews-")
        return value or None
    return None



def _load_d16_xnews_sync_explainers(
    listing: list[dict[str, Any]],
    *,
    coverage_window_start: datetime,
    coverage_window_end: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
    if not listing:
        return [], [], False

    candidate_listing = list(listing[:8])
    detail_required = [
        item for item in candidate_listing if not _text_blob(item.get("title")) or not item.get("published_at")
    ]
    detail_results: dict[str, dict[str, Any]] = {}
    if detail_required:
        with ThreadPoolExecutor(
            max_workers=min(4, len(detail_required)),
            thread_name_prefix="fdc-d16-xnews-sync",
        ) as executor:
            task_map = {
                str(item.get("article_id")): _submit_with_runtime_context(
                    executor,
                    lambda article_id=str(item.get("article_id")): fetch_jin10_xnews_detail(article_id),
                )
                for item in detail_required
                if item.get("article_id") is not None
            }
            detail_results, _ = _resolve_parallel_results(task_map)

    background_explainers: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    sync_hydrated = False
    for item in candidate_listing:
        article_id = str(item.get("article_id") or "").strip()
        if not article_id:
            continue
        detail = detail_results.get(article_id) or {}
        title = _text_blob(item.get("title"), detail.get("title"))
        summary = _unique_text_values(
            item.get("summary") or item.get("content") or item.get("brief"),
            detail.get("summary") or detail.get("content"),
        )
        published_at = item.get("published_at") or item.get("time") or item.get("created_at") or detail.get("published_at")
        if not title or not published_at:
            continue
        if not _within_d16_coverage_window(
            published_at,
            coverage_window_start=coverage_window_start,
            coverage_window_end=coverage_window_end,
        ):
            continue

        sync_hydrated = sync_hydrated or bool(detail)
        background_explainers.append(
            {
                "text": title if not summary else f"{title} | {summary[:120]}",
                "event_time": published_at,
            }
        )
        events.append(
            _d16_event(
                event_id=f"jin10-xnews-{article_id}",
                title=title,
                source="jin10_xnews",
                event_time=published_at,
                region=_region_from_text(title, summary),
                category="background_explainer",
                summary=summary[:280] if isinstance(summary, str) else None,
                evidence_refs=list(
                    dict.fromkeys(
                        [
                            ref
                            for ref in [item.get("url"), detail.get("url")]
                            if isinstance(ref, str) and ref
                        ]
                    )
                ),
            )
        )
        if len(background_explainers) >= 3:
            break

    return background_explainers, events, sync_hydrated



def _fetch_jin10_macro_bundle(target_context: TargetContext) -> dict[str, Any]:
    observed_at = datetime.now(timezone.utc)
    coverage_window_start = observed_at - timedelta(hours=72)
    window_dates = _jin10_window_dates(observed_at=observed_at, lookback_hours=72)
    events: list[dict[str, Any]] = []
    macro_releases: list[dict[str, Any]] = []
    policy_risk_events: list[dict[str, Any]] = []
    holiday_context: list[dict[str, Any]] = []
    background_explainers: list[dict[str, Any]] = []
    uncertainty_flags: list[str] = []

    with ThreadPoolExecutor(max_workers=min(10, max(2, len(window_dates) * 2 + 3)), thread_name_prefix="fdc-d16-sync") as executor:
        task_map = {
            **{
                f"calendar:{date_str}": _submit_with_runtime_context(
                    executor,
                    lambda date_str=date_str: fetch_jin10_calendar(date_str)[:8],
                )
                for date_str in window_dates
            },
            **{
                f"events:{date_str}": _submit_with_runtime_context(
                    executor,
                    lambda date_str=date_str: fetch_jin10_events(date_str)[:8],
                )
                for date_str in window_dates
            },
            "flash": _submit_with_runtime_context(executor, lambda: fetch_jin10_flash(page=1)[:40]),
            "holidays": _submit_with_runtime_context(executor, fetch_jin10_holidays),
            "xnews_listing": _submit_with_runtime_context(executor, lambda: fetch_jin10_xnews_listing(section_id=53, page=1)),
        }
        task_results, task_errors = _resolve_parallel_results(task_map)

    if any(name.startswith("calendar:") for name in task_errors):
        uncertainty_flags.append("jin10_calendar_partial")
    if any(name.startswith("events:") for name in task_errors):
        uncertainty_flags.append("jin10_event_partial")
    if "flash" in task_errors:
        uncertainty_flags.append("jin10_flash_partial")

    calendar_rows = _dedupe_jin10_rows(
        [row for date_str in window_dates for row in (task_results.get(f"calendar:{date_str}") or [])],
        primary_keys=("data_id", "id"),
        fallback_keys=("country", "indicator_name", "name", "event_name", "pub_time", "time", "public_time"),
    )
    for row in calendar_rows:
        title = _text_blob(row.get("country"), row.get("indicator_name") or row.get("name") or row.get("event_name"), row.get("time_period") or row.get("period"))
        if not title:
            continue
        actual = row.get("actual") or row.get("actual_value")
        forecast = row.get("forecast") or row.get("consensus")
        summary = _text_blob(f"actual={actual}" if actual else None, f"forecast={forecast}" if forecast else None)
        data_id = row.get("data_id") or row.get("id")
        evidence_refs = [f"jin10://calendar/{data_id}"] if data_id else []
        macro_releases.append(
            {
                "text": title if not summary else f"{title} | {summary}",
                "event_time": row.get("pub_time") or row.get("time") or row.get("public_time"),
            }
        )
        events.append(
            _d16_event(
                event_id=f"jin10-calendar-{data_id or len(events)+1}",
                title=title,
                source="jin10_calendar",
                event_time=row.get("pub_time") or row.get("time") or row.get("public_time"),
                region=_region_from_text(row.get("country"), title),
                category="macro_release",
                summary=summary or None,
                evidence_refs=evidence_refs,
            )
        )

    event_rows = _dedupe_jin10_rows(
        [row for date_str in window_dates for row in (task_results.get(f"events:{date_str}") or [])],
        primary_keys=("id",),
        fallback_keys=("country", "event_content", "title", "content", "event", "name", "event_time", "pub_time", "time"),
    )
    for row in event_rows:
        if target_context.market.value in {"cn_a", "hk"} and row.get("country") in {"中国", "香港"}:
            continue
        title = row.get("event_content") or row.get("title") or row.get("content") or row.get("event") or row.get("name")
        title = title if isinstance(title, str) else _text_blob(row.get("country"), row.get("event_content") or row.get("content"))
        title = " ".join(title.strip().split()) if title else ""
        if not title:
            continue
        policy_risk_events.append(
            {
                "text": title,
                "event_time": row.get("event_time") or row.get("pub_time") or row.get("time"),
            }
        )
        events.append(
            _d16_event(
                event_id=f"jin10-event-{row.get('id') or len(events)+1}",
                title=title,
                source="jin10_event",
                event_time=row.get("event_time") or row.get("pub_time") or row.get("time"),
                region=_region_from_text(row.get("country"), title),
                category="policy" if any(token in title.lower() for token in ("tariff", "sanction", "关税", "制裁")) else "geopolitical",
                summary=row.get("note") if isinstance(row.get("note"), str) else (row.get("remark") if isinstance(row.get("remark"), str) else None),
                evidence_refs=[f"jin10://event/{row.get('id')}"] if row.get("id") else [],
            )
        )

    for row in task_results.get("flash") or []:
        content = row.get("content") or row.get("data") or row.get("title") or ""
        if isinstance(content, dict):
            text = " ".join(str(content.get(key) or "") for key in ("title", "content", "source") if content.get(key))
        else:
            text = " ".join(str(content).split())
        if not text or not any(keyword in text.lower() for keyword in _JIN10_FLASH_KEYWORDS):
            continue
        policy_risk_events.append(
            {
                "text": text,
                "event_time": row.get("time") or row.get("created_at"),
            }
        )
        events.append(
            _d16_event(
                event_id=f"jin10-flash-{row.get('id') or len(events)+1}",
                title=text[:220],
                source="jin10_flash",
                event_time=row.get("time") or row.get("created_at"),
                region=_region_from_text(text),
                category="policy" if any(token in text.lower() for token in ("tariff", "sanction", "关税", "制裁")) else "risk_event",
                uncertainty_flags=["flash_heuristic_filter"],
            )
        )
        if len(events) >= 12:
            break

    if calendar_rows:
        uncertainty_flags.append("jin10_jiedu_enrich_pending")

    try:
        if "holidays" in task_errors:
            raise task_errors["holidays"]
        holiday_payload = task_results.get("holidays") or {}
        holiday_rows = holiday_payload.get("data") or holiday_payload.get("holiday") or holiday_payload.get("list") or []
        for row in holiday_rows[:10]:
            summary = next(
                (
                    value
                    for value in (row.get("rest_note"), row.get("description"), row.get("remark"))
                    if isinstance(value, str) and value.strip()
                ),
                None,
            )
            title = _text_blob(
                row.get("country") or row.get("region"),
                row.get("exchange_name"),
                row.get("name") or row.get("holiday_name"),
            )
            if not title:
                continue
            holiday_context.append(
                {
                    "text": title if not summary else f"{title} | {summary}",
                    "event_time": row.get("date") or row.get("day"),
                }
            )
            events.append(
                _d16_event(
                    event_id=f"jin10-holiday-{row.get('id') or len(events)+1}",
                    title=title,
                    source="jin10_holiday",
                    event_time=row.get("date") or row.get("day"),
                    region=_region_from_text(title),
                    category="holiday",
                    summary=summary,
                    evidence_refs=[f"jin10://holiday/{row.get('id')}"] if row.get("id") else [],
                )
            )
        if not holiday_context:
            holiday_context.append(
                {
                    "text": (
                        "未来72小时未观察到影响A/H交易时段的主要节假日休市安排。"
                        if target_context.market.value in {"cn_a", "hk"}
                        else "No major market-holiday timing mismatch was observed within the next 72 hours."
                    ),
                    "event_time": observed_at.isoformat(),
                }
            )
    except Exception:
        uncertainty_flags.append("jin10_holiday_partial")

    try:
        if "xnews_listing" in task_errors:
            raise task_errors["xnews_listing"]
        listing = task_results.get("xnews_listing") or []
        explainers, explainer_events, sync_hydrated = _load_d16_xnews_sync_explainers(
            list(listing),
            coverage_window_start=coverage_window_start,
            coverage_window_end=observed_at,
        )
        background_explainers.extend(explainers)
        events.extend(explainer_events)
        if listing and explainers and not sync_hydrated:
            uncertainty_flags.append("jin10_xnews_detail_enrich_pending")
    except Exception:
        uncertainty_flags.append("jin10_xnews_partial")

    enrich_pending = []
    if calendar_rows:
        enrich_pending.append("jin10_jiedu")
    if background_explainers and "jin10_xnews_detail_enrich_pending" in uncertainty_flags:
        enrich_pending.append("jin10_xnews_detail")

    return {
        "target_context": target_context,
        "overview": "Jin10 public-only macro context highlights scheduled releases, policy / geopolitical shocks, holiday timing, and long-form explainers.",
        "events": events,
        "macro_releases": macro_releases[:6],
        "policy_risk_events": policy_risk_events[:6],
        "holiday_context": holiday_context[:4],
        "background_explainers": background_explainers[:3],
        "source_breakdown": _d16_source_breakdown(events),
        "top_topics": _d16_top_topics(events),
        "linked_d9_event_ids": [],
        "coverage_window": {
            "start": coverage_window_start.isoformat(),
            "end": observed_at.isoformat(),
        },
        "derived_metrics": {
            "global_risk_bias": next((event["derived_metrics"]["global_risk_bias"] for event in events if event.get("derived_metrics")), "mixed"),
            "urgency_score": max((event["derived_metrics"].get("urgency_score") or 0 for event in events if event.get("derived_metrics")), default=0.0),
        },
        "uncertainty_flags": uncertainty_flags,
        "enrich_pending": enrich_pending,
        "fallback_used": False,
        "provider_governance": {
            "jin10_public_macro": provider_governance_details("jin10_public_macro")
        },
        "source_providers": ["jin10_public_macro"],
        "attempted_providers": ["jin10_public_macro"],
    }



def _apply_d16_jiedu_enrich(macro_bundle: dict[str, Any]) -> dict[str, int]:
    events = list(macro_bundle.get("events") or [])
    macro_releases = list(macro_bundle.get("macro_releases") or [])
    release_event_indexes = [
        idx
        for idx, event in enumerate(events)
        if isinstance(event, dict)
        and event.get("category") == "macro_release"
        and event.get("source") == "jin10_calendar"
    ]
    enriched_count = 0
    detail_results: dict[str, dict[str, Any]] = {}
    candidate_ids = [
        str(data_id)
        for event_idx in release_event_indexes
        if (data_id := _jin10_calendar_data_id(dict(events[event_idx]))) is not None
    ]
    if candidate_ids:
        with ThreadPoolExecutor(max_workers=min(4, len(candidate_ids)), thread_name_prefix="fdc-d16-jiedu-enrich") as executor:
            task_map = {
                data_id: _submit_with_runtime_context(
                    executor,
                    lambda data_id=data_id: fetch_jin10_jiedu(data_id),
                )
                for data_id in candidate_ids
            }
            detail_results, _ = _resolve_parallel_results(task_map)

    for release_idx, event_idx in enumerate(release_event_indexes):
        event = dict(events[event_idx])
        data_id = _jin10_calendar_data_id(event)
        if data_id is None:
            continue
        detail = detail_results.get(str(data_id)) or {}
        detail_text = _text_blob(
            detail.get("paraphrase"),
            detail.get("summary"),
            detail.get("content"),
            detail.get("title"),
        )
        if not detail_text:
            continue

        summary = _text_blob(event.get("summary"))
        if detail_text not in (summary or ""):
            event["summary"] = detail_text if summary is None else _text_blob(summary, f"jiedu={detail_text}")
        evidence_refs = list(event.get("evidence_refs") or [])
        jiedu_ref = f"jin10://jiedu/{data_id}"
        if jiedu_ref not in evidence_refs:
            evidence_refs.append(jiedu_ref)
        event["evidence_refs"] = evidence_refs
        events[event_idx] = event

        if release_idx < len(macro_releases) and isinstance(macro_releases[release_idx], dict):
            release_entry = dict(macro_releases[release_idx])
            release_text = _text_blob(release_entry.get("text"))
            if detail_text not in (release_text or ""):
                release_entry["text"] = detail_text if release_text is None else _text_blob(release_text, f"jiedu={detail_text}")
            macro_releases[release_idx] = release_entry

        enriched_count += 1

    macro_bundle["events"] = events
    macro_bundle["macro_releases"] = macro_releases
    return {"enriched": enriched_count > 0}



def _apply_d16_xnews_detail_enrich(macro_bundle: dict[str, Any]) -> dict[str, int]:
    events = list(macro_bundle.get("events") or [])
    explainers = list(macro_bundle.get("background_explainers") or [])
    explainer_event_indexes = [
        idx
        for idx, event in enumerate(events)
        if isinstance(event, dict)
        and event.get("category") == "background_explainer"
        and event.get("source") == "jin10_xnews"
    ]
    enriched_count = 0
    detail_results: dict[str, dict[str, Any]] = {}
    candidate_ids = [
        article_id
        for event_idx in explainer_event_indexes
        if (article_id := _jin10_xnews_article_id(dict(events[event_idx]))) is not None
    ]
    if candidate_ids:
        with ThreadPoolExecutor(max_workers=min(4, len(candidate_ids)), thread_name_prefix="fdc-d16-xnews-enrich") as executor:
            task_map = {
                article_id: _submit_with_runtime_context(
                    executor,
                    lambda article_id=article_id: fetch_jin10_xnews_detail(article_id),
                )
                for article_id in candidate_ids
            }
            detail_results, _ = _resolve_parallel_results(task_map)

    for explainer_idx, event_idx in enumerate(explainer_event_indexes):
        event = dict(events[event_idx])
        article_id = _jin10_xnews_article_id(event)
        if article_id is None:
            continue
        detail = detail_results.get(article_id) or {}
        raw_detail_title = _text_blob(detail.get("title"))
        detail_summary = _unique_text_values(detail.get("summary") or detail.get("content"))
        raw_detail_published_at = detail.get("published_at")
        if not any((raw_detail_title, detail_summary, raw_detail_published_at, detail.get("url"))):
            continue
        detail_title = raw_detail_title or _text_blob(event.get("title"))
        detail_published_at = raw_detail_published_at or event.get("event_time")
        if detail_title:
            event["title"] = detail_title
        if detail_summary:
            event["summary"] = detail_summary
        if detail_published_at:
            event["event_time"] = detail_published_at
        evidence_refs = list(event.get("evidence_refs") or [])
        detail_url = detail.get("url")
        if isinstance(detail_url, str) and detail_url not in evidence_refs:
            evidence_refs.append(detail_url)
        event["evidence_refs"] = evidence_refs
        events[event_idx] = event

        if explainer_idx < len(explainers) and isinstance(explainers[explainer_idx], dict):
            text = detail_title or _text_blob(explainers[explainer_idx].get("text"))
            if detail_summary and text:
                text = f"{text} | {detail_summary[:120]}"
            explainers[explainer_idx] = {
                **dict(explainers[explainer_idx]),
                "text": text,
                "event_time": detail_published_at,
            }

        enriched_count += 1

    macro_bundle["events"] = events
    macro_bundle["background_explainers"] = explainers
    return {"enriched": enriched_count > 0}
