from __future__ import annotations

from typing import Iterable

_NON_AVAILABLE_RUNTIME_STATES = {
    "partial",
    "source_gap",
    "runtime_failed",
    "gated_before_enablement",
    "not_attempted_yet",
}


def dimension_states(records: Iterable[object]) -> dict[str, str]:
    return {
        getattr(record, "dimension_id"): getattr(record, "runtime_state")
        for record in records
    }


def dimension_governance(records: Iterable[object]) -> dict[str, dict[str, object]]:
    return {
        getattr(record, "dimension_id"): dict(getattr(record, "governance", {}) or {})
        for record in records
        if getattr(record, "governance", None)
    }


def missing_data_flags(records: Iterable[object]) -> list[str]:
    flags: list[str] = []
    for record in records:
        runtime_state = getattr(record, "runtime_state")
        if runtime_state not in _NON_AVAILABLE_RUNTIME_STATES:
            continue
        flags.append(f"{getattr(record, 'dimension_id')}:{runtime_state}")
    return flags



def uncertainty_flags(records: Iterable[object]) -> list[str]:
    flags: list[str] = []
    seen: set[str] = set()
    for record in records:
        dimension_id = getattr(record, "dimension_id")
        for flag in getattr(record, "uncertainty_flags", []):
            normalized = f"{dimension_id}:{flag}"
            if normalized in seen:
                continue
            seen.add(normalized)
            flags.append(normalized)
    return flags
