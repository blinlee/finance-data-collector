from datetime import datetime

from finance_data_collector.dimensions.d15_convertible_linkage import D15_PUBLIC_ADAPTER, build_d15, build_d15_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d15_public_entry_point_retains_only_safe_mapping_fragment(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d15_from_public(
        fake_a_share_equity,
        run_id='run_demo_001',
        as_of=as_of,
        convertible_mapping={'bond_code': '110030', 'bond_name': '格力转债'},
        linkage_snapshot={'premium_rate': 0.1},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        'mapping': {'bond_code': '110030', 'bond_name': '格力转债'},
        'convertible_snapshot': {},
        'premium_metrics': {},
        'linkage_summary': {},
    }
    assert artifact.state.missing_reasons[0].startswith('D15 is intentionally withheld after Phase-1 decontamination.')
    assert D15_PUBLIC_ADAPTER.provider_id == 'decontaminated'


def test_d15_remains_not_applicable_without_mapping(
    fake_a_share_equity_without_cbond: TargetContext,
    as_of: datetime,
):
    artifact = build_d15(fake_a_share_equity_without_cbond, run_id='run_demo_001', as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.data == {
        'mapping': {},
        'convertible_snapshot': {},
        'premium_metrics': {},
        'linkage_summary': {},
    }


def test_d15_remains_not_applicable_for_non_cn_a_targets(fake_hk_equity: TargetContext, as_of: datetime):
    artifact = build_d15(fake_hk_equity, run_id='run_demo_001', as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
