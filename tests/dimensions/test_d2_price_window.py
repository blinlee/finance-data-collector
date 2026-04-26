from datetime import datetime

from finance_data_collector.dimensions.d2_price_window import D2_PUBLIC_ADAPTER, build_d2, build_d2_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d2_public_entry_point_is_explicitly_decontaminated(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d2_from_public(
        fake_a_share_equity,
        run_id='run_demo_001',
        as_of=as_of,
        recent_bars=[{'close': 1.0}],
        history_bars=[{'close': 2.0}],
        source_providers=['tencent_quote'],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        'recent_bars': {'window_meta': {}, 'bars': []},
        'intraday_window': {'window_meta': {}, 'bars': []},
    }
    assert artifact.state.missing_reasons[0].startswith('D2 is intentionally withheld after Phase-1 decontamination.')
    assert D2_PUBLIC_ADAPTER.provider_id == 'decontaminated'


def test_d2_direct_builder_discards_legacy_window_payloads(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d2(fake_a_share_equity, run_id='run_demo_001', as_of=as_of, recent_bars=[{'close': 1.0}])

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data['recent_bars']['bars'] == []
