from datetime import datetime

from finance_data_collector.dimensions.d3_fundamentals import D3_PUBLIC_ADAPTER, build_d3, build_d3_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d3_public_entry_point_is_explicitly_decontaminated(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d3_from_public(
        fake_a_share_equity,
        run_id='run_demo_001',
        as_of=as_of,
        basics={'industry': 'consumer'},
        source_providers=['eastmoney_public'],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        'issuer_profile': {},
        'core_financials': {},
        'reporting_meta': {},
    }
    assert artifact.state.missing_reasons[0].startswith('D3 is intentionally withheld after Phase-1 decontamination.')
    assert D3_PUBLIC_ADAPTER.provider_id == 'decontaminated'


def test_d3_index_targets_remain_honestly_not_applicable(fake_index_target: TargetContext, as_of: datetime):
    artifact = build_d3(fake_index_target, run_id='run_demo_001', as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.data == {
        'issuer_profile': {},
        'core_financials': {},
        'reporting_meta': {},
    }
