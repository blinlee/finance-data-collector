from __future__ import annotations

from typing import Iterable

from finance_data_collector.runtime.handoff import dimension_states, missing_data_flags, uncertainty_flags



def build_rule_packet_truth(records: Iterable[object]) -> dict[str, object]:
    retained_records = list(records)
    return {
        "dimension_states": dimension_states(retained_records),
        "missing_data_flags": missing_data_flags(retained_records),
        "uncertainty_flags": uncertainty_flags(retained_records),
    }
