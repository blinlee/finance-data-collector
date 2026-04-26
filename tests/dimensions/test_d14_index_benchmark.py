from datetime import datetime

from finance_data_collector.dimensions.d14_index_benchmark import D14_PUBLIC_ADAPTER, build_d14, build_d14_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d14_public_entry_point_is_explicitly_decontaminated(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d14_from_public(
        fake_a_share_equity,
        run_id='run_demo_001',
        as_of=as_of,
        benchmark_snapshot={'benchmark_pct_change': 1.0},
        source_providers=['tencent_quote'],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        'broad_market_benchmarks': [],
        'style_benchmarks': [],
        'internal_regime_observation': {},
    }
    assert artifact.state.missing_reasons[0].startswith('D14 is intentionally withheld after Phase-1 decontamination.')
    assert D14_PUBLIC_ADAPTER.provider_id == 'decontaminated'


def test_d14_direct_builder_discards_legacy_benchmark_payloads(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d14(fake_a_share_equity, run_id='run_demo_001', as_of=as_of, benchmark_snapshot={'benchmark_pct_change': 1.0})

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data['internal_regime_observation'] == {}
