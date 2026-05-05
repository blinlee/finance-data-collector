from datetime import datetime

from finance_data_collector.dimensions.d6_fund_flow import D6_PUBLIC_ADAPTER, build_d6, build_d6_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d6_public_entry_point_is_explicitly_decontaminated(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d6_from_public(
        fake_a_share_equity,
        run_id='run_demo_001',
        as_of=as_of,
        flow_snapshot={'net_inflow': 1.0},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        'security_flow': {},
        'sector_flow': {},
        'large_order_split': {},
        'window_meta': {},
    }
    assert artifact.state.missing_reasons[0].startswith('D6 is intentionally withheld after Phase-1 decontamination.')
    assert D6_PUBLIC_ADAPTER.provider_id == 'decontaminated'


def test_d6_index_targets_remain_honestly_not_applicable(fake_index_target: TargetContext, as_of: datetime):
    artifact = build_d6(fake_index_target, run_id='run_demo_001', as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.data == {
        'security_flow': {},
        'sector_flow': {},
        'large_order_split': {},
        'window_meta': {},
    }
