# PRD — finance-data-collector runtime rebuild

- Date: 2026-05-01
- Project root: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Scope type: Brownfield runtime architecture rebuild
- Status: Draft for review

## 1. Background / problem statement

`finance-data-collector` already has a meaningful frozen product/design layer:

- multi-market architecture intent
- canonical identity and artifact handoff contract
- 17-dimension analysis system
- frozen field/route semantics documented in V3 and related audits

However, the runtime implementation has collapsed too much cross-cutting responsibility into a small number of oversized files, especially:

- `src/finance_data_collector/runtime/live_fetch.py`
- `src/finance_data_collector/runtime/orchestrator.py`

Current observed snapshot:

- `live_fetch.py` is ~5968 lines
- `orchestrator.py` is ~3105 lines
- the actually implemented live dimensions are mainly `D1/D2/D7/D10/D12/D16/D17`
- many remaining dimensions are still non-live shells / placeholders / applicability scaffolds
- `dimensions/` already contains reasonably named per-dimension files for the 17-dimension model, but current runtime ownership remains ambiguous; much of the actual field fetching, provider acquisition, route assembly, and execution wiring is still concentrated inside the giant runtime files

The problem is not merely file length. The deeper issue is that runtime concerns have become structurally entangled:

- provider calling
- fallback/governance
- payload normalization
- per-dimension live fetch assembly
- artifact orchestration
- runtime profiling
- persistence/index/snapshot wiring

This harms:

1. maintainability for humans
2. change isolation
3. reviewability
4. confidence in incremental fixes
5. AI coding quality

A major motivation for this rebuild is that AI implementation quality degrades sharply against these monolithic runtime files. Even with detailed tasks/specs, AI agents tend to leave residual bugs after many fix rounds because the runtime surface is too large, too entangled, and too hard to reason about locally.

## 2. Goals / desired outcomes

### G1. Rebuild the runtime substrate for the full 17-dimension system
The primary target is not a partial cleanup of seven dimensions. The target is to remove the current monolithic, ambiguous runtime ownership model and replace it with a single canonical runtime substrate that can support the full 17-dimension model.

That means all dimensions, including those not yet fully live-implemented, must be supportable through an unambiguous runtime ownership model rather than future ad-hoc insertion back into monolithic files.

### G2. Preserve runtime behavior of the already-built live dimensions
The rebuild must preserve the externally meaningful behavior of the currently live-implemented dimensions:

- D1
- D2
- D7
- D10
- D12
- D16
- D17

This includes, as applicable:

- artifact semantics
- route semantics
- provider-attempt semantics
- snapshot/index/packet handoff meaning
- frozen field-level truth contracts

### G3. Rebuild runtime architecture into clean module boundaries
The runtime implementation must be reorganized into smaller, clearer, single-purpose modules so that the system stops depending on a few giant files.

### G4. Make the runtime AI-friendly
The resulting runtime must be materially easier for AI agents to:

- inspect
- modify locally
- validate locally
- review in bounded scope
- migrate dimension by dimension without global breakage

### G5. Finish with a single canonical runtime path
The migration may temporarily use parallel/new structures, but the final state must not leave long-lived duplicate runtime truths. The system must end in a clean canonical structure without permanent `v2`/`next` naming pollution.

### G6. Keep product/design truth intact
The rebuild must preserve the value of the frozen design/doc layer rather than restarting the project conceptually.

## 3. In scope

This PRD covers:

1. runtime architecture rebuild planning for the confirmed project root
2. rebuilding the runtime substrate so it clearly supports the full 17-dimension model, including:
   - explicit execution ownership per dimension
   - clean extension slots for not-yet-live dimensions
   - removal of the current dependence on giant monolithic runtime files as the hidden truth path
3. migration of already-built live dimensions as the first verified migration wave:
   - D1
   - D2
   - D7
   - D10
   - D12
   - D16
   - D17
4. clarification of runtime responsibility boundaries so provider interaction, dimension execution, orchestration, and governance no longer depend on monolithic hidden ownership
5. migration strategy and cleanup strategy
6. explicit final-state requirements for canonical runtime ownership
7. architecture constraints intended to reduce future monolith regrowth

## 4. Out of scope / non-goals

This rebuild does **not** aim to:

1. add any new dimensions beyond the existing 17-dimension model
2. complete new live data acquisition work for D3/D4/D5/D6/D8/D14/D15 or any other not-yet-built live dimension
3. re-open or redesign the 17-dimension product model
4. rewrite or discard the frozen PRD/docs/audits layer
5. opportunistically fix every historical provider issue
6. turn this into a broad performance optimization program
7. silently change frozen route semantics under the name of refactor
8. leave a permanent dual-runtime state for maintainers to juggle
9. require preservation of the current file/folder layout, including the existing `dimensions/` layout, unless that choice is later justified in design
10. redesign provider API contracts unless required for runtime ownership clarity
11. rewrite persistence semantics except where needed to preserve existing behavior under new ownership
12. perform a generalized test-platform rewrite beyond minimal migration-validation support

Important clarification: “not building new live acquisition for the remaining dimensions” does **not** mean those dimensions are ignored. It means they must receive clean runtime ownership slots in the new substrate without expanding this phase into additional live feature development.

## 5. Decision boundaries

### User-decided boundaries
The human has explicitly decided:

- preserve PRD/docs/frozen semantics assets
- do not expand into new dimension development
- prioritize behavior stability first, structure clarity second but mandatory
- allow parallel migration only if the final state cleanly collapses back into a single canonical runtime structure
- accept temporary duplication during migration if it helps achieve clean boundaries
- reject any end state where new/old runtime paths remain mixed and ambiguous

### Delegable boundaries
The implementation planning process may decide:

- exact runtime module layout
- exact migration phases
- exact temporary transition naming during migration
- exact cleanup order
- exact validation/audit strategy

The PRD does not prescribe module topology, registry split, migration topology, or final file layout. Those belong to later design, ADR, and SPEC work.

As long as these decisions obey the frozen constraints above.

## 6. Constraints

### C1. Frozen docs are authoritative assets
The rebuild must retain and respect:

- V3 final freeze doc
- audit documents
- field/route truth already frozen in docs

### C2. Existing live semantics must not drift casually
Refactor is not a license to change output meaning. Extraction from monolithic runtime files must treat current live behavior as discovered brownfield truth unless an intentional deviation is explicitly documented.

### C3. Migration can be parallel, final state cannot be dual-truth
Temporary migration structures are acceptable. Permanent dual runtime ownership is not. This rebuild does not assume the existing implementation is cleanly factored or fully documented; migration must account for behavior embedded inside current runtime files.

### C4. Documentation/runtime divergence must be surfaced, not guessed through
If frozen documentation and current live runtime behavior diverge, the rebuild must surface and resolve the divergence explicitly rather than silently choosing one.

### C5. AI-friendly modularity is a first-class architectural quality target
This is not cosmetic. It is a core acceptance driver.

### C6. Scope control must be strict
The rebuild must not be allowed to quietly absorb unfinished-dimension work.

## 7. Success metrics / acceptance signals

The rebuild is successful when:

1. the runtime substrate clearly and uniformly supports all 17 dimensions, rather than only the currently live-implemented subset
2. for non-live dimensions, “support” means explicit runtime registration/ownership, a defined execution boundary, and no hidden dependence on monolithic runtime files; it does not require live provider/data implementation in this phase
3. the currently live dimensions `D1/D2/D7/D10/D12/D16/D17` are migrated onto the new substrate and their external behavior is verified through documented before/after comparison covering artifact semantics, route semantics, provider-attempt semantics, and packet/snapshot/index handoff semantics, with any intentional diffs explicitly enumerated
4. no permanent `v2`/`next` runtime truth remains in the final canonical structure
5. maintainers can clearly answer “where do I change runtime logic for this dimension/provider/orchestrator responsibility?” without ambiguity
6. AI tasks can be assigned to bounded modules/files rather than 3k–6k line runtime files
7. the old monolith path is removed or reduced to a minimal, explicit, temporary shim with a defined deletion plan

## 8. Current implementation status

Current brownfield status relevant to this PRD:

- `dimensions/` already exposes a 17-dimension file layout with broadly reasonable naming and conceptual separation
- however, those dimension files do not yet own the main runtime execution truth path
- large parts of provider acquisition, field-fetch logic, route assembly, and execution wiring are still concentrated inside `runtime/live_fetch.py` and `runtime/orchestrator.py`
- the currently live-implemented dimensions are mainly `D1/D2/D7/D10/D12/D16/D17`
- many remaining dimensions still exist as placeholders, partial scaffolds, or non-live shells

This means the project already has a meaningful dimension surface, but the runtime substrate beneath that surface is not yet organized as a clean, scalable, 17-dimension execution foundation.

## 9. Remaining in-scope work

Remaining work within this PRD boundary is:

1. define and build a runtime substrate that clearly supports all 17 dimensions
2. migrate the currently live-implemented dimensions (`D1/D2/D7/D10/D12/D16/D17`) onto that substrate as the first verification wave
3. ensure not-yet-live dimensions receive explicit runtime ownership slots in the new structure without expanding this phase into new live feature delivery
4. remove or strictly minimize dependence on giant runtime monolith files as the hidden execution truth path
5. reach a final single canonical runtime structure with no ambiguous long-lived dual-truth maintenance burden

## 10. Acceptance criteria

The PRD is satisfied only if all of the following are true in the resulting rebuild scope:

1. the runtime substrate clearly and uniformly supports the full 17-dimension model
2. not-yet-live dimensions are represented by explicit runtime ownership slots rather than being left to future ad-hoc insertion into monolith files
3. the currently live dimensions `D1/D2/D7/D10/D12/D16/D17` are migrated onto the rebuilt substrate and their externally meaningful behavior is preserved or explicitly reconciled
4. each live dimension has an unambiguous runtime execution entrypoint and responsibility owner
5. no single runtime ownership file remains the implicit execution truth for multiple unrelated concerns
6. the final runtime state has a single canonical ownership path and does not leave maintainers with long-lived new-vs-old ambiguity
7. the rebuilt structure materially improves bounded human and AI reasoning compared with the current giant-file runtime organization

### Architect-review closure criteria

The architect-review concerns are considered closed only if the resulting rebuild demonstrates all of the following outcome-level conditions:

- runtime execution ownership is no longer split ambiguously between giant central runtime files and per-dimension surfaces
- provider calling, governance, dimension assembly, and orchestration each have explicit responsibility boundaries
- adding or maintaining a non-live dimension slot does not require hidden execution edits inside a monolithic central runtime file
- live-dimension migration can be validated against documented behavior baselines
- the final state removes permanent duplicate runtime truth paths

## 11. User / operator stories

### Operator story 1
As the maintainer of `finance-data-collector`, I want a runtime substrate that clearly supports the whole 17-dimension system so that future dimension expansion does not require stuffing more logic back into giant runtime files.

### Operator story 2
As a maintainer, I want the currently live dimensions to keep their runtime behavior while the substrate is rebuilt so that the architecture can improve without silently breaking trusted outputs.

### Operator story 3
As an AI-assisted implementer/reviewer, I want runtime responsibilities to be split into bounded, legible modules so that local changes and local verification become tractable instead of requiring fragile whole-file reasoning over 3k–6k line files.

### Operator story 4
As a maintainer or AI implementer, I want routine dimension/provider changes to stay within bounded files or modules rather than requiring edits across giant central runtime files or a single file that simultaneously owns provider calling, dimension assembly, orchestration, and persistence wiring.

## 12. Pressure-pass conclusion

This rebuild is justified not only by maintainability discomfort but by repeated operational evidence that the current runtime monolith shape is actively harming implementation quality, especially under AI-assisted execution. Therefore, runtime modularity is not a nice-to-have cleanup. It is a prerequisite for reliable future development.
