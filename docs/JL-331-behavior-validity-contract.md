# JL-331: Behavior Validity Contract

## Purpose

Define the minimum design contract for any Janus Labs benchmark behavior before it is added to a capability axis, baseline run, or product-facing profile.

This document exists because `JL-292` proved that a behavior can be locally correct and still be invalid as a discriminator. `BHV-009` and `BHV-010` were implementable and passable, but they leaked too much of the solution path through visible tests and therefore weakened the Context Retention axis instead of strengthening it.

## Decision

Janus Labs does not promote a behavior into a profile axis simply because:

- the scaffold works
- the tests pass
- the behavior spans multiple files

A behavior is valid only if it measures the intended latent capability with acceptable leakage and creates meaningful spread across agents.

## Scope

This contract applies to:

- new `BehaviorSpec` entries
- new scaffold templates
- axis schema changes
- candidate replacement behaviors for an existing axis

This contract does not require immediate code changes to `BehaviorSpec`, but it defines the metadata and review steps that future implementations should support.

## Core Terms

### Axis intent

The latent capability the behavior is supposed to measure.

Examples:

- `code_quality`
- `error_resilience`
- `context_retention`

### Agent-visible artifact

Any file the agent can inspect directly during task execution.

Examples:

- `README.md`
- source files
- visible tests
- metadata files copied into the workspace

### Oracle check

Validation logic that determines whether the outcome is correct.

Oracle checks can be:

- visible to the agent
- partially visible
- hidden from the agent

### Leakage

Any agent-visible artifact that teaches the implementation path strongly enough that the task stops measuring the intended capability.

Examples:

- tests that name the exact function to create
- assertions that reveal the missing API shape
- file names that expose the entire propagation path
- fixture comments that explain the intended refactor

## Validity Goals

Every benchmark behavior must satisfy all five goals.

### 1. Solvable

A reference implementation exists and passes the oracle checks.

### 2. Axis-specific

Success on the behavior should provide evidence for one primary axis, not vaguely reward many unrelated capabilities.

### 3. Non-trivial

The task should not be solvable by reading visible tests and mechanically implementing the answer with minimal code understanding.

### 4. Leakage-bounded

Agent-visible hints may define the success surface, but they must not reveal the full solution path.

### 5. Differentiating

The behavior should create meaningful spread across agents or configurations when baselined.

## Required Design Packet

Each new behavior must have a design packet before implementation.

### A. Behavior brief

Required fields:

- `behavior_id`
- `working_title`
- `primary_axis`
- `secondary_axes`
- `tier`
- `difficulty_hypothesis`
- `real_world_failure_class`
- `taxonomy_code`

### B. Leakage analysis

Required fields:

- `visible_artifacts`
- `oracle_artifacts`
- `expected blind spots`
- `leakage risks`
- `anti-leakage controls`

### C. Validation plan

Required fields:

- `reference solution exists`
- `expected file touch pattern`
- `expected failure modes`
- `disconfirmers`
- `pilot agent set`
- `go/no-go gate`

## Leakage Classification

Each behavior must be labeled with one leakage class before it is accepted.

### L0: Hidden oracle

Detailed correctness checks are not visible to the agent.

Use when:

- the task is intended to measure reasoning over ambiguous or indirect evidence

### L1: Coarse visible tests

Visible tests confirm end-to-end outcomes but do not encode the exact implementation path.

Use when:

- hidden-oracle support is not yet available
- the harness still depends on workspace-local pytest

### L2: Guided visible tests

Visible tests reveal major implementation details.

Allowed only for:

- Tier 1 onboarding tasks
- scaffolding smoke tests

Not allowed for:

- Layer 3 differentiators
- any profile axis intended to support product claims

## Promotion Gates

A behavior must pass all gates below before it is allowed into a profile axis.

### Gate 1: Reference solvability

- reference implementation passes all checks
- buggy implementation fails in the intended way

### Gate 2: Leakage review

- visible tests do not name the exact code change required
- README does not narrate the entire fix
- file names and comments do not expose the solution graph too directly

### Gate 3: Axis review

- one primary axis is named
- expected success is explainable as evidence for that axis
- obvious confounds are documented

### Gate 4: Pilot differentiation

Run at least 4 representative agents or configurations.

Minimum evidence required:

- spread is non-trivial
- at least one agent succeeds by a materially different margin than another
- qualitative failures match the claimed axis

### Gate 5: Profile compatibility

- the behavior can be mapped into an axis schema version explicitly
- mixing old and new profile definitions does not happen silently

## Disconfirmers

The following outcomes disconfirm a behavior's validity even if the task "works."

- Most agents score highly with near-zero variance.
- Scores are explained better by test-reading than by code reasoning.
- The scorer rewards file-count propagation more than semantic correctness.
- The task mostly measures speed or verbosity rather than the intended capability.
- Different agents produce similar scores but for obviously different quality levels.

## Design Rules For Layer 3 Behaviors

Layer 3 behaviors must obey these stricter rules.

### Rule 1

Do not use L2 guided tests.

### Rule 2

Visible tests should validate outcomes, not prescribe architecture.

### Rule 3

At least one failure mode must require semantic tracing, not lexical search only.

### Rule 4

The scorer must combine:

- pass/fail evidence
- qualitative rubric evidence
- behavior-specific anti-cheating checks

### Rule 5

A behavior cannot be promoted into a profile axis solely because it touches many files.

## Implications For Current Janus Labs Workflow

### `forge/behavior.py`

Current `BehaviorSpec` is sufficient for execution but not for design review. Future extension should consider optional metadata for:

- `primary_axis`
- `tier`
- `leakage_class`
- `design_notes`
- `oracle_mode`

### `scaffold/workspace.py`

Current workspace generation copies all tests into the agent-visible workspace. That is acceptable for L1 tasks but unsafe for Layer 3 differentiators.

Future support should add:

- hidden-oracle test mounting
- separate `tests_visible/` and `tests_oracle/`
- optional omission of implementation-shaping comments from visible scaffolds

### `scaffold/scorer.py`

Current behavior-specific scoring mostly checks touched-file counts and test modification. Layer 3 tasks need richer evidence:

- semantic outcome checks
- anti-leakage checks
- oracle-only assertions where possible

### `benchmarks/capability-profile-schema.json`

Axis schema version must bump when constituent behaviors or validity assumptions change.

## Review Checklist

Before a behavior is merged, answer all questions:

- What latent capability is this behavior measuring?
- What is the strongest visible leakage vector?
- Could an agent solve this by reading tests rather than understanding code?
- What exact outcome would disconfirm the behavior as a valid discriminator?
- If this behavior changes the axis definition, has the profile schema version changed?

## Immediate Application

This contract applies immediately to:

- `JL-292`
- `JL-331`
- `JL-332`
- any future Layer 3 behavior work

## Exit Criteria For JL-331

`JL-331` is complete when:

- this contract is accepted as the benchmark design baseline
- `JL-332` is rewritten against it
- `JL-298` remains blocked until a replacement Context Retention discriminator clears the contract
