from datetime import datetime

from finance_data_collector.dimensions.d5_industry_board_concept import D5_PUBLIC_ADAPTER, build_d5, build_d5_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d5_public_entry_point_is_explicitly_decontaminated(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d5_from_public(
        fake_a_share_equity,
        run_id='run_demo_001',
        as_of=as_of,
        context={'industry': {'name': '消费'}},
        source_providers=['eastmoney_public'],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        'industry': {},
        'boards': {'memberships': []},
        'comparative_context': {},
    }
    assert artifact.state.missing_reasons[0].startswith('D5 is intentionally withheld after Phase-1 decontamination.')
    assert D5_PUBLIC_ADAPTER.provider_id == 'decontaminated'


def test_d5_direct_builder_discards_legacy_context_payloads(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d5(fake_a_share_equity, run_id='run_demo_001', as_of=as_of, context={'industry': {'name': '消费'}})

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data['boards']['memberships'] == []
