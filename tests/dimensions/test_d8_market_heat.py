from datetime import datetime

from finance_data_collector.dimensions.d8_market_heat import D8_PUBLIC_ADAPTER, build_d8, build_d8_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d8_public_entry_point_is_explicitly_decontaminated(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d8_from_public(
        fake_a_share_equity,
        run_id='run_demo_001',
        as_of=as_of,
        heat_snapshot={'turnover': 1.0},
        source_providers=['eastmoney_public'],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        'heat_rank': {},
        'market_breadth': {},
        'breadth_governance_meta': {},
    }
    assert artifact.state.missing_reasons[0].startswith('D8 is intentionally withheld after Phase-1 decontamination.')
    assert D8_PUBLIC_ADAPTER.provider_id == 'decontaminated'


def test_d8_direct_builder_discards_legacy_market_heat_payloads(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d8(fake_a_share_equity, run_id='run_demo_001', as_of=as_of, heat_snapshot={'turnover': 1.0})

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data['market_breadth'] == {}
