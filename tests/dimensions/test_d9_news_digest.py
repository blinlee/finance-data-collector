from datetime import datetime

from finance_data_collector.dimensions.d9_news_digest import build_d9
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def test_d9_digest_is_explicitly_decontaminated(fake_a_share_equity: TargetContext, as_of: datetime, tmp_path):
    digest_path, sidecar = build_d9(
        fake_a_share_equity,
        run_id='run_demo_001',
        output_dir=tmp_path,
        as_of=as_of,
        entries=[{'title': 'headline', 'source': 'akshare'}],
    )

    assert sidecar.coverage_status is CoverageStatus.SOURCE_GAP
    assert sidecar.entries == []
    assert sidecar.missing_reasons[0].startswith('D9 is intentionally withheld after Phase-1 decontamination.')
    assert sidecar.derived_metrics['retained_entry_count'] == 0
    assert 'Task 6 decontamination removed the legacy implementation' in digest_path.read_text(encoding='utf-8')
