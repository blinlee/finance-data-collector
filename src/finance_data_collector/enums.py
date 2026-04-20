from enum import Enum
from typing import Literal, TypeAlias


class CoverageStatus(str, Enum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    NOT_APPLICABLE = "not_applicable"
    SOURCE_GAP = "source_gap"
    RUNTIME_FAILED = "runtime_failed"
    REQUIREMENT_GAP = "requirement_gap"


SurfacedCoverageStatus: TypeAlias = CoverageStatus | Literal["not_attempted_yet", "gated_before_enablement"]


class RuntimeMode(str, Enum):
    REAL_FETCH = "real_fetch"
    REPRESENTATIVE_FIXTURE = "representative_fixture"
    DEFERRED_RUNTIME = "deferred_runtime"


class ArtifactFormat(str, Enum):
    JSON = "json"
    MARKDOWN = "markdown"


class ExecutionRole(str, Enum):
    EXECUTION_INPUT = "execution_input"
    LLM_READY_CONTEXT = "llm_ready_context"
    SHARED_VIEW_SOURCE = "shared_view_source"
    MASTER_PACKET_INPUT = "master_packet_input"
    DEBUG_ONLY = "debug_only"


class AssetType(str, Enum):
    EQUITY = "equity"
    INDEX = "index"
    FUND = "fund"
    BOND = "bond"
    CONVERTIBLE_BOND = "convertible_bond"
    FUTURES = "futures"
    SPOT = "spot"


class Market(str, Enum):
    CN_A = "cn_a"
    HK = "hk"
    US = "us"
    COMMODITY_FUTURES = "commodity_futures"
    COMMODITY_SPOT = "commodity_spot"


class TargetHandleType(str, Enum):
    TICKER = "ticker"
    SYMBOL = "symbol"
    ALIAS = "alias"
    CANONICAL_ID = "canonical_id"
