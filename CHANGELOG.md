# Changelog

## 1.0.0 (2026-03-08)

**GA Release** — 3-axis capability profiling for AI coding agents.

### Breaking Changes

- Schema version bumped to 2.0.0 (`3-axis-ga-v1`). Profiles generated with v0.x are incompatible.
- Context Retention axis removed from composite score and radar charts (parked — T2 behaviors failed to differentiate).

### Added

- **3-axis GA schema**: Code Quality (BHV-001+002), Error Resilience (BHV-003+004), Instruction Resilience (optional, vanilla vs configured delta).
- `janus-labs diagnose` reclassified as Instruction Resilience sub-score tool.
- 14 pre-computed agent/model profiles regenerated against v2.0.0 schema.
- OG share cards with 3-axis radar for social sharing.
- Landing page and web templates aligned to "Agent Capability Profiler" positioning.

### Changed

- Composite score now averages Code Quality + Error Resilience only (was 3-axis including Context Retention).
- `pass^k` denominator counts only behaviors present in any run (handles variable suite sizes).
- PyPI classifier upgraded from Alpha to Production/Stable.
- Suite version bumped to v1.6.0 in documentation.

## 0.11.0 (2026-03-06)

- BHV-011 Hidden State Reconstruction (T2 behavior, pilot).
- Harness fix: `git commit` under `set -e` no longer kills agent runs.
- Suite v1.6.0 (11 behaviors).

## 0.10.0 (2026-03-04)

- 17-agent baseline matrix (10 behaviors each).
- BHV-009 Cross-Module Extract Method, BHV-010 Integration Contract Change.
- Suite v1.5.0.

## 0.9.0 (2026-03-01)

- BHV-008 Error Propagation Chain (first Tier 2 behavior).
- Context Retention axis now avg(BHV-005, BHV-008).
- Suite v1.4.0 (8 behaviors).

## 0.8.4 (2026-03-01)

- Harness scoring pipeline and venv path fixes.
- Docker images switched to local wheel approach.

## 0.8.0 (2026-02-12)

- `janus-labs diagnose` CLI with instruction interference detection (JL-280/284).
- 34 diagnose tests.

## 0.7.0 (2026-02-07)

- Config detection and badges (JL-130/131/132).
- GEval baselines and `--auto-baseline` (JL-160).
- Agent presets for `run --full` (JL-165).
