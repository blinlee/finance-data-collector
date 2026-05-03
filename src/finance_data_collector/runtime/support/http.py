from __future__ import annotations

import json
import os
from typing import Any

import httpx

_EASTMONEY_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://quote.eastmoney.com/",
}

_TENCENT_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://gu.qq.com/",
}

_GENERIC_HEADERS = {"User-Agent": "Mozilla/5.0"}

class LiveFetchError(RuntimeError):
    pass

def _http_get_json(
    url: str,
    *,
    headers: dict[str, str],
    timeout: float = 20.0,
    params: dict[str, Any] | None = None,
) -> Any:
    response = httpx.get(url, headers=headers, params=params, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.json()

def _http_get_text(url: str, *, headers: dict[str, str], timeout: float = 20.0) -> str:
    response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.text

def _http_post_json(
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: float = 20.0,
) -> Any:
    response = httpx.post(url, headers=headers, json=payload, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.json()

def _mx_api_key() -> str | None:
    value = os.getenv("MX_APIKEY")
    if value is None:
        return None
    value = value.strip()
    return value or None

def _mx_flatten_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)

def _mx_ordered_keys(table: dict[str, Any], indicator_order: list[Any]) -> list[Any]:
    data_keys = [key for key in table.keys() if key != "headName"]
    key_map = {str(key): key for key in data_keys}
    ordered: list[Any] = []
    seen: set[str] = set()
    for key in indicator_order:
        key_text = str(key)
        if key_text in key_map and key_text not in seen:
            ordered.append(key_map[key_text])
            seen.add(key_text)
    for key in data_keys:
        key_text = str(key)
        if key_text not in seen:
            ordered.append(key)
            seen.add(key_text)
    return ordered

def _mx_return_code_map(block: dict[str, Any]) -> dict[str, str]:
    for key in ("returnCodeMap", "returnCodeNameMap", "codeMap"):
        data = block.get(key)
        if isinstance(data, dict):
            return {str(item_key): _mx_flatten_value(item_value) for item_key, item_value in data.items()}
    return {}

def _mx_indicator_label(key: str, name_map: dict[str, Any], code_map: dict[str, str]) -> str:
    mapped = name_map.get(key)
    if mapped is None and key.isdigit():
        mapped = name_map.get(int(key))
    if mapped not in (None, ""):
        return _mx_flatten_value(mapped)
    mapped_code = code_map.get(key)
    if mapped_code not in (None, ""):
        return _mx_flatten_value(mapped_code)
    if key.isdigit():
        return ""
    return key

def _mx_table_to_rows(block: dict[str, Any]) -> list[dict[str, str]]:
    table = block.get("table") or {}
    name_map = block.get("nameMap") or {}
    if isinstance(name_map, list):
        name_map = {str(index): value for index, value in enumerate(name_map)}
    elif not isinstance(name_map, dict):
        name_map = {}

    if not isinstance(table, dict):
        return []

    headers = table.get("headName") or []
    if not isinstance(headers, list) or not headers:
        return []
    code_map = _mx_return_code_map(block)
    order = _mx_ordered_keys(table, block.get("indicatorOrder") or [])
    rows: list[dict[str, str]] = []
    for row_index, date_value in enumerate(headers):
        row = {"date": _mx_flatten_value(date_value)}
        for key in order:
            if key == "headName":
                continue
            label = _mx_indicator_label(str(key), name_map, code_map)
            if not label:
                continue
            values = table.get(key, [])
            value = values[row_index] if isinstance(values, list) and row_index < len(values) else ""
            row[label] = _mx_flatten_value(value)
        rows.append(row)
    return rows

def _mx_rows_for_query(query: str) -> list[dict[str, str]]:
    api_key = _mx_api_key()
    if api_key is None:
        return []
    result = _http_post_json(
        "https://mkapi2.dfcfs.com/finskillshub/api/claw/query",
        headers={"Content-Type": "application/json", "apikey": api_key},
        payload={"toolQuery": query},
        timeout=30.0,
    )
    if (result or {}).get("status") != 0:
        return []
    dto_list = (
        (((result or {}).get("data") or {}).get("data") or {})
        .get("searchDataResultDTO", {})
        .get("dataTableDTOList", [])
    )
    for dto in dto_list:
        if not isinstance(dto, dict):
            continue
        rows = _mx_table_to_rows(dto)
        if rows:
            return rows
    return []

__all__ = [
    'LiveFetchError',
    '_EASTMONEY_HEADERS',
    '_TENCENT_HEADERS',
    '_GENERIC_HEADERS',
    '_http_get_json',
    '_http_get_text',
    '_http_post_json',
    '_mx_api_key',
    '_mx_rows_for_query',
]
