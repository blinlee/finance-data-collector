from __future__ import annotations

from finance_data_collector.runtime.live_support import *  # noqa: F401,F403


def _fetch_a_share_research_digest_entries(*args, **kwargs):
    from finance_data_collector.dimensions.d10_research_digest_runtime import _fetch_a_share_research_digest_entries as delegated

    return delegated(*args, **kwargs)


def _fetch_a_share_actions(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_actions as delegated

    return delegated(*args, **kwargs)


def _fetch_a_share_earnings_calendar(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_earnings_calendar as delegated

    return delegated(*args, **kwargs)


def _fetch_a_share_notice_corporate_actions_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import (
        _fetch_a_share_notice_corporate_actions_bundle as delegated,
    )

    return delegated(*args, **kwargs)


def _fetch_a_share_share_unlocks_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_share_unlocks_bundle as delegated

    return delegated(*args, **kwargs)


def _fetch_a_share_trading_rules_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_trading_rules_bundle as delegated

    return delegated(*args, **kwargs)


def _fetch_a_share_northbound(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_northbound as delegated

    return delegated(*args, **kwargs)


def _fetch_a_share_margin(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_margin as delegated

    return delegated(*args, **kwargs)


def _fetch_a_share_dragon_tiger(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_dragon_tiger as delegated

    return delegated(*args, **kwargs)


def _fetch_a_share_shareholder_changes(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_shareholder_changes as delegated

    return delegated(*args, **kwargs)


def _fetch_a_share_pledge(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_pledge as delegated

    return delegated(*args, **kwargs)


def fetch_a_share_d7_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure import fetch_a_share_d7_runtime_payload as delegated

    return delegated(*args, **kwargs)


def fetch_a_share_d10_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d10_research_digest import fetch_a_share_d10_runtime_payload as delegated

    return delegated(*args, **kwargs)


def fetch_a_share_d12_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata import fetch_a_share_d12_runtime_payload as delegated

    return delegated(*args, **kwargs)


def fetch_d1_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import fetch_d1_runtime_payload as delegated

    return delegated(*args, **kwargs)


def fetch_d2_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d2_price_window import fetch_d2_runtime_payload as delegated

    return delegated(*args, **kwargs)


def _fetch_akshare_cn_a_daily_price_window(*args, **kwargs):
    from finance_data_collector.dimensions.d2_price_window_runtime import _fetch_akshare_cn_a_daily_price_window as delegated

    return delegated(*args, **kwargs)


def _fetch_akshare_cn_a_intraday_price_window(*args, **kwargs):
    from finance_data_collector.dimensions.d2_price_window_runtime import _fetch_akshare_cn_a_intraday_price_window as delegated

    return delegated(*args, **kwargs)


def _fetch_yfinance_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_yfinance_bundle as delegated

    return delegated(*args, **kwargs)


def _fetch_fred_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_fred_bundle as delegated

    return delegated(*args, **kwargs)


def _fetch_akshare_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_akshare_bundle as delegated

    return delegated(*args, **kwargs)


def _fetch_jin10_etf_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_jin10_etf_bundle as delegated

    return delegated(*args, **kwargs)


def _fetch_jin10_macro_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context_runtime import _fetch_jin10_macro_bundle as delegated

    return delegated(*args, **kwargs)


def enrich_d16_fast_context(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context import enrich_d16_fast_context as delegated

    return delegated(*args, **kwargs)


def fetch_d16_fast_context(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context import fetch_d16_fast_context as delegated

    return delegated(*args, **kwargs)


def fetch_d17_global_core(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board import fetch_d17_global_core as delegated

    return delegated(*args, **kwargs)


def enrich_d17_global_core(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board import enrich_d17_global_core as delegated

    return delegated(*args, **kwargs)


def fetch_external_runtime_bundle(target_context):
    d16_payload = fetch_d16_fast_context(target_context)
    d17_payload = fetch_d17_global_core(target_context)
    return ExternalRuntimeBundle(
        macro_bundle=d16_payload.macro_bundle,
        global_inputs=d17_payload.global_inputs,
        dimension_attempts={
            "D16": list(d16_payload.provider_attempts),
            "D17": list(d17_payload.provider_attempts),
        },
        dimension_sources={
            "D16": list(d16_payload.source_providers),
            "D17": list(d17_payload.source_providers),
        },
    )
