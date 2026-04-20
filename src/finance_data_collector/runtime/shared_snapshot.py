from __future__ import annotations

from finance_data_collector.enums import CoverageStatus


def dataset_coverage_from_dimensions(*dimension_statuses: str | None) -> CoverageStatus:
    statuses = {status for status in dimension_statuses if status is not None}
    if CoverageStatus.RUNTIME_FAILED.value in statuses:
        return CoverageStatus.RUNTIME_FAILED
    if CoverageStatus.SOURCE_GAP.value in statuses:
        return CoverageStatus.SOURCE_GAP
    if CoverageStatus.PARTIAL.value in statuses:
        return CoverageStatus.PARTIAL
    if CoverageStatus.AVAILABLE.value in statuses:
        if statuses - {
            CoverageStatus.AVAILABLE.value,
            CoverageStatus.PARTIAL.value,
            CoverageStatus.NOT_APPLICABLE.value,
        }:
            return CoverageStatus.SOURCE_GAP
        if CoverageStatus.PARTIAL.value in statuses:
            return CoverageStatus.PARTIAL
        return CoverageStatus.AVAILABLE
    if statuses and statuses == {CoverageStatus.NOT_APPLICABLE.value}:
        return CoverageStatus.NOT_APPLICABLE
    return CoverageStatus.SOURCE_GAP
