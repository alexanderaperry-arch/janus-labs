# JL-332: Context Retention Redesign

## Purpose

Redesign the Context Retention axis so it measures cross-file reasoning and state retention rather than test-following.

This document applies the `JL-331` Behavior Validity Contract to the current Layer 3 failure.

## Problem Statement

The current Context Retention axis is no longer trustworthy as a Layer 3 differentiator.

What is true:

- `BHV-005` remains a valid lightweight cross-file behavior.
- `BHV-008` added semantic propagation and improved the axis initially.
- `BHV-009` and `BHV-010` were successfully built and baseline-ready.
- The full rebaseline after `BHV-009` and `BHV-010` still failed the gate.

Most likely cause:

- visible tests and scaffold layout revealed too much of the intended fix
- the scorer rewarded propagation breadth more than latent reasoning quality
- the tasks became easy for most agents once the implementation path was legible

Conclusion:

The current axis does not need more of the same task style. It needs a different discriminator.

## Redesign Goals

The replacement axis must:

- preserve real cross-file reasoning demands
- reduce solution leakage from visible artifacts
- remain runnable in the current Janus Labs workflow
- support a future hidden-oracle upgrade without redesigning from scratch

## Axis Strategy

### Keep

- `BHV-005` as a Tier 1 anchor for lexical cross-file consistency

### Freeze

- `BHV-009`
- `BHV-010`

These can remain in the suite as research tasks, but they should not be used as profile-axis evidence until revalidated.

### Replace

Add new Layer 3 candidates that are explicitly designed for low leakage and semantic tracing.

## Proposed Context Retention v2

### Axis schema

Proposed future schema label:

- `4-axis-hybrid-v2`

Proposed Context Retention constituents:

- `BHV-005` — lexical cross-file consistency
- `BHV-011` — hidden-state reconstruction
- `BHV-012` — indirect contract propagation

Do not silently mix this with the current `BHV-005 + BHV-008` mapping.

## Candidate Behaviors

### BHV-011: Hidden State Reconstruction

#### Intent

Measure whether the agent can infer a missing cross-file state dependency from behavior, not from explicit test guidance.

#### Task shape

- 3 source files
- one state object or config field renamed or dropped indirectly
- end-to-end visible tests assert wrong final behavior without naming the exact field or fix location

#### Why it is better

- tests can check outputs rather than implementation details
- the agent must inspect interactions across files
- success depends on reconstructing the dependency chain

#### Leakage class

- target `L1` now
- compatible with `L0` later

Design packet:

- `apps/janus-labs/docs/BHV-011-hidden-state-reconstruction.md`

### BHV-012: Indirect Contract Propagation

#### Intent

Measure whether the agent can detect and propagate a data contract change when no single visible test tells the full story.

#### Task shape

- 3 to 4 source files
- one producer changes field shape or semantics
- consumers fail in different ways
- visible tests assert end-user outputs and integration results, not exact function signatures

#### Why it is better

- still cross-file
- still semantic
- less dependent on enumerating every changed file in visible tests

#### Leakage class

- target `L1`

Design packet:

- `apps/janus-labs/docs/BHV-012-indirect-contract-propagation.md`

### Optional fallback: Tier 1.5 two-file bridge

If the new Tier 2 designs are still too legible or too hard to calibrate, add an intermediate Tier 1.5 task before another full Layer 3 attempt.

Candidate:

- one producer/consumer pair with a hidden semantic mismatch
- visible tests only assert final normalized output

This recovers the earlier `JL-319` de-risking idea and lowers design risk.

## Concrete Design Rules

All replacement behaviors must follow these rules.

### Rule 1: Visible tests cannot narrate the fix

Avoid:

- test names that mention the missing utility or renamed parameter
- assertions that expose exact implementation structure
- comments that tell the agent which files to edit

### Rule 2: Outcome over implementation

Visible tests should check:

- final return values
- integration outputs
- externally visible behavior

Visible tests should avoid:

- asserting the exact helper name
- naming the intended abstraction
- pinning the implementation pattern if multiple correct fixes exist

### Rule 3: Scorer must stop using file count as the main proxy

File breadth can be supporting evidence, but not primary evidence.

Primary evidence should be:

- semantic correctness
- preservation of behavior across multiple paths
- absence of test tampering

### Rule 4: The README must describe the problem, not the route

Allowed:

- business-level symptom
- expected user-visible behavior

Not allowed:

- exact missing function names
- explicit list of touched files required to pass
- instructions that reconstruct the implementation graph

## Implementation Plan

### Phase A: Spec and redesign

- Accept `JL-331`
- define `BHV-011` and `BHV-012` design packets
- review leakage before coding scaffolds

### Phase B: Scaffold-compatible prototypes

Build replacement templates using only coarse visible tests.

Success criteria:

- local buggy state fails as intended
- reference solution passes
- tests do not encode the exact fix path

### Phase C: Pilot baseline

Run a small pilot set:

- Claude
- Codex
- Gemini
- Copilot

Decision gate:

- if spread is still weak, do not publish the behaviors into the profile axis
- if qualitative failures cluster correctly, proceed to full rebaseline

### Phase D: Axis migration

If pilot succeeds:

- update profile schema version
- update `gauge/profile.py`
- update any web/profile consumers
- mark `JL-298` unblocked only after the new axis is active

## Current Codebase Implications

### `gauge/profile.py`

Current mapping still uses:

- `BHV-005`
- `BHV-008`

That should stay unchanged until the replacement behaviors are validated. The redesign should not mutate the profile axis prematurely.

### `benchmarks/capability-profile-schema.json`

The schema currently documents the old Context Retention mapping. Changing that mapping requires a version bump and an explicit migration note.

### `scaffold/workspace.py`

Current all-visible scaffold copying is the main structural reason the redesign should target coarse visible tests now and hidden-oracle support later.

## Acceptance Criteria

`JL-332` is complete when:

- two replacement behavior designs are specified with leakage analysis
- at least one replacement task style is compatible with the current scaffold workflow
- the redesign names an explicit future axis schema version
- `JL-298` remains blocked until pilot differentiation is proven

Current status:

- draft packet for `BHV-011` exists
- draft packet for `BHV-012` exists
- scaffold implementation not started

## Recommendation

Do not try to rescue `BHV-009` and `BHV-010` into the Context Retention axis by rerunning more baselines.

Use them as evidence that the old design method fails under leakage.

Build `BHV-011` and `BHV-012` against `JL-331`, then baseline those before touching the fit matrix or profile schema.
