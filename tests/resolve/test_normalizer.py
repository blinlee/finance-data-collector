import pytest

from finance_data_collector.resolve.normalizer import (
    TargetNormalizationAmbiguity,
    normalize_target,
)


def test_normalize_a_share_equity_symbol():
    result = normalize_target("600519")

    assert result.market == "cn"
    assert result.target_family == "equity"
    assert result.normalized_code == "600519"
    assert result.canonical_id == "equity.cn.600519"
    assert result.symbol == "SH600519"


def test_normalize_hk_equity_with_zero_padded_code():
    result = normalize_target("00700")

    assert result.market == "hk"
    assert result.target_family == "equity"
    assert result.normalized_code == "00700"
    assert result.symbol == "00700.HK"


def test_normalize_hk_equity_with_suffix_form():
    result = normalize_target("700.HK")

    assert result.market == "hk"
    assert result.target_family == "equity"
    assert result.normalized_code == "00700"
    assert result.symbol == "00700.HK"


def test_normalize_index_input_with_explicit_prefix():
    result = normalize_target("SH000300")

    assert result.market == "cn"
    assert result.target_family == "index"
    assert result.normalized_code == "000300"
    assert result.symbol == "SH000300"


def test_normalize_etf_input():
    result = normalize_target("510300")

    assert result.market == "cn"
    assert result.target_family == "etf"
    assert result.normalized_code == "510300"
    assert result.canonical_id == "etf.cn.510300"


def test_surface_ambiguity_instead_of_guessing_silently():
    with pytest.raises(TargetNormalizationAmbiguity) as exc_info:
        normalize_target("000300")

    families = {candidate.target_family for candidate in exc_info.value.candidates}
    assert families == {"equity", "index"}


def test_surface_common_cn_ambiguity_for_000001_instead_of_guessing_equity_only():
    with pytest.raises(TargetNormalizationAmbiguity) as exc_info:
        normalize_target("000001")

    symbols = {candidate.symbol for candidate in exc_info.value.candidates}
    families = {candidate.target_family for candidate in exc_info.value.candidates}

    assert families == {"equity", "index"}
    assert symbols == {"SH000001", "SZ000001"}
