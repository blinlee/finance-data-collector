from datetime import datetime

from finance_data_collector.dimensions.d1_quote_snapshot import D1_PUBLIC_ADAPTER, build_d1, build_d1_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d1_public_entry_point_is_explicitly_decontaminated(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d1_from_public(
        fake_a_share_equity,
        run_id='run_demo_001',
        as_of=as_of,
        snapshot={'last_price': 123.45},
        source_providers=['eastmoney_public'],
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        'quote': {},
        'order_book': {},
        'trading_status': {},
        'meta': {},
    }
    assert artifact.state.missing_reasons == [
        'D1 is intentionally withheld after Phase-1 decontamination. Task 6 decontamination removed the legacy implementation; this dimension remains unavailable until its dedicated V3 rebuild lands. Legacy quote, order-book, and trading-session payloads were removed before the quote-snapshot rebuild starts.'
    ]
    assert D1_PUBLIC_ADAPTER.provider_id == 'decontaminated'


def test_d1_direct_builder_discards_legacy_payload_shape(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d1(fake_a_share_equity, run_id='run_demo_001', as_of=as_of, snapshot={'last_price': 123.45})

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data['quote'] == {}
