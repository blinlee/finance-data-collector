from datetime import datetime

from finance_data_collector.dimensions.d4_valuation_ratios import D4_PUBLIC_ADAPTER, build_d4, build_d4_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d4_public_entry_point_is_explicitly_decontaminated(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d4_from_public(
        fake_a_share_equity,
        run_id='run_demo_001',
        as_of=as_of,
        ratios={'pe_ttm': 10.0},
        source_providers=['eastmoney_public'],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        'valuation': {},
        'profitability': {},
        'growth': {},
        'cashflow_quality': {},
    }
    assert artifact.state.missing_reasons[0].startswith('D4 is intentionally withheld after Phase-1 decontamination.')
    assert D4_PUBLIC_ADAPTER.provider_id == 'decontaminated'


def test_d4_direct_builder_discards_legacy_ratio_payloads(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d4(fake_a_share_equity, run_id='run_demo_001', as_of=as_of, ratios={'pe_ttm': 10.0})

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data['valuation'] == {}
