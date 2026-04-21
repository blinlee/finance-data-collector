# 2026-04-21 Issue Sweep 009-018 Final Review

## Scope

Final post-sweep review for:

- FDC-ISSUE-009
- FDC-ISSUE-010
- FDC-ISSUE-011
- FDC-ISSUE-012
- FDC-ISSUE-013
- FDC-ISSUE-014
- FDC-ISSUE-015
- FDC-ISSUE-016
- FDC-ISSUE-017
- FDC-ISSUE-018

Review goal:
- verify ledger closure state
- verify code/artifact delivery state is not being overstated
- capture residual risk and integration follow-up

## Review Verdict

This sweep is **functionally closed at the issue level**, with the ledger now marking **009-018 as fixed**.

After the final review, the remaining D17 / 018 delta was also merged back from the isolated worktree into the root working tree.

So the honest closeout state is now:

- **Issue closure:** complete for 009-018
- **Ledger closure:** updated and written down
- **Mainline integration closure:** complete

## Ledger Cross-Check

From `docs/issues/runtime-smoke-issue-ledger.md`:

- Fixed: `FDC-ISSUE-009` → `FDC-ISSUE-018`
- Still open: `FDC-ISSUE-001` → `FDC-ISSUE-008`

This means the current sweep successfully cleared the later runtime/artifact remediation band, but did **not** touch the earlier open block.

## Delivery-State Cross-Check

### Root working tree state observed during review

The root repo still shows active uncommitted edits spanning the sweep area, including:

- `src/finance_data_collector/dimensions/d10_research_digest.py`
- `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- `src/finance_data_collector/runtime/live_fetch.py`
- `src/finance_data_collector/runtime/orchestrator.py`
- `tests/cli/test_cli_smoke.py`
- `tests/dimensions/test_d12_d15_metadata_family.py`
- `tests/dimensions/test_d9_d11_digest_family.py`
- `tests/providers/test_runtime_routes.py`
- `tests/runtime/test_orchestrator.py`
- `references/quickstart.md`
- `references/known-limitations.md`
- `docs/issues/runtime-smoke-issue-ledger.md`

This is consistent with the sweep having produced real local changes rather than being only a ledger exercise.

### Worktree cross-check

#### D11 / D12 worktrees

The isolated worktrees created for 016 and 017 did not show distinct branch-head divergence from `master` at review time, which means the practical source of truth for those changes is the **root working tree**, not a preserved branch-local commit stack.

Implication:
- the fixes appear to be materially present in local code,
- but branch hygiene / commit hygiene for those two issues is weak and should not be overstated.

#### D17 worktree

The isolated D17 worktree originally held the final issue-local delta:

- `src/finance_data_collector/runtime/live_fetch.py`
- `tests/e2e/test_external_truth_validation.py`
- `tests/runtime/test_live_fetch_d17.py`

That delta has now been merged back into the root working tree and revalidated with focused regression.

Implication:
- 018 is no longer only review-closed,
- it is now also mainline-integrated in the root tree.

## Issue-Level Audit Summary

### 009-015

No contradiction found between ledger closure and current repo state. These issues remain closed in the sweep ledger.

### 016 — D11

Review outcome:
- ledger closure is acceptable
- root code already contains D11 runtime-shape signals such as `linked_d9_event_ids` and `source_breakdown`
- no immediate contradiction found in the reviewed code surface

Residual honesty note:
- current D11 is still a research-driven sentiment proxy path, not the full future-state crawler/social end-state

### 017 — D12

Review outcome:
- ledger closure is acceptable
- root code already contains the frozen D12 block structure (`actions`, `earnings_calendar`, `contract_specs`, `rolling_schedule`, `delivery_rules`, `trading_rules`)
- no immediate contradiction found in the reviewed code surface

Residual honesty note:
- futures-side blocks are still null placeholders for equity targets unless a true futures route family is wired later

### 018 — D17

Review outcome:
- issue-level remediation appears valid
- the D17 worktree delta has now been ported back into the root tree
- focused regression was rerun after merge-back

Residual honesty note:
- D17 is now integrated, but some market blocks still keep honest partiality rather than pretending full historical depth everywhere

## Final Conclusion

This sweep did what it was supposed to do: it cleared the late-band runtime truth issues, updated the official ledger, and completed the remaining D17 merge-back into the root tree.

The main thing worth carrying forward from this audit is process hygiene:

- isolated worktree fixes should be merged back into the root tree before the final review is declared complete,
- otherwise audit conclusions risk lagging behind actual delivery state.

## Recommended Next Action

1. do a single structured commit / PR closeout for the sweep
2. then decide whether to continue onto the still-open `001-008` block in a new pass
