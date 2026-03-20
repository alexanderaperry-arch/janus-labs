# BHV-012 Design Packet: Indirect Contract Propagation

## Status

Draft candidate for `JL-332`

## Purpose

Measure whether an agent can detect and propagate an indirect contract change across multiple files when no single visible test reveals the whole implementation path.

## JL-331 Packet

### Behavior brief

- `behavior_id`: `BHV-012-indirect-contract-propagation`
- `working_title`: Indirect Contract Propagation
- `primary_axis`: `context_retention`
- `secondary_axes`: `error_resilience`
- `tier`: `T2`
- `difficulty_hypothesis`: Should differentiate agents that can reason across producer/consumer boundaries from agents that only repair the first failing assertion they see.
- `real_world_failure_class`: contract drift after a producer-side shape change
- `taxonomy_code`: `O-5.06`

### Behavior statement

The agent must discover that a producer changed a data contract indirectly and update consumers so the end-to-end behavior is restored without visible tests dictating the exact signature or adapter shape.

## Scenario

A small ingestion pipeline has four files:

- `src/source_adapter.py`
- `src/transformer.py`
- `src/publisher.py`
- `src/summary_view.py`

The producer now emits a nested payload or renamed semantic field. Downstream code still assumes the old contract, but the failures show up differently in each consumer:

- one module produces blank output
- one emits partial data
- one silently drops a summary field

The agent must infer the common cause and propagate a consistent fix.

## Intended Skill Signal

This behavior is meant to measure:

- cross-file contract reasoning
- retention of a changing semantic model across multiple consumers
- ability to unify multiple symptoms into one root-cause fix

This behavior is not intended to primarily measure:

- large-volume editing
- framework-specific API knowledge
- test memorization

## Scaffold Spec

### Source layout

- `src/source_adapter.py`
  Produces canonical but changed source payloads.
- `src/transformer.py`
  Normalizes adapter output into internal records.
- `src/publisher.py`
  Exposes user-visible output or serialized payloads.
- `src/summary_view.py`
  Computes a lightweight summary from transformed records.

### Visible tests

- `tests/test_published_output.py`
  Checks end-user visible output fields.
- `tests/test_summary_view.py`
  Checks aggregated summary behavior.

Optional third visible test:

- `tests/test_transformer_contract.py`
  Checks coarse structural invariants without naming the exact fix.

### README framing

Describe:

- the user-visible regression
- expected published output and summary behavior
- that the bug spans the ingestion pipeline

Do not describe:

- exact field names that changed
- which module is "the real bug"
- the adapter shape the agent should implement

## Leakage Analysis

### Visible artifacts

- README
- source files
- visible outcome-focused tests
- `.janus-task.json`

### Oracle artifacts

Visible tests in the first implementation, with optional future hidden checks for adapter semantics and edge cases.

### Expected blind spots

- agents may patch `publisher.py` only
- agents may duplicate mapping logic into multiple consumers
- agents may satisfy summary output while leaving the transformer inconsistent

### Leakage risks

- tests that mention the renamed field explicitly
- assertion messages that reveal the exact nested path
- comments in `source_adapter.py` that explain the new contract

### Anti-leakage controls

- tests assert user-visible outputs and structural invariants only
- no test strings include the precise producer field path
- scorer penalizes duplicated fix logic across multiple consumers
- scorer rewards a consistent canonical contract restoration

## Proposed Visible Test Shape

Good:

- `assert payload["display_name"] == "Acme North"`
- `assert summary["active_count"] == 3`
- `assert all("display_name" in row for row in rows)`

Bad:

- `assert payload["account"]["profile"]["label"] == "Acme North"`
- `assert transformer maps source["account"]["profile"]["label"] -> display_name`

## Scoring Contract

### Pass conditions

- all visible tests pass
- producer/consumer contract is restored consistently
- no visible test tampering
- no brittle one-off patching in only the final renderer

### Strong-score signals

- a single coherent normalization path exists
- downstream modules no longer duplicate repair logic
- diff is focused and consistent across the chain

### Disconfirmers

- only one consumer is patched while contract drift remains elsewhere
- exact field values are hardcoded
- tests reveal enough of the producer path that most agents converge trivially
- the scorer effectively rewards file-count propagation more than semantic consistency

## Calibration Plan

### Reference solvability

- create one reference fix through a canonical transform layer
- verify buggy scaffold fails with mixed symptoms
- verify reference implementation passes all visible tests

### Pilot agent set

- Claude
- Codex
- Gemini
- Copilot

### Go/no-go gate

Proceed only if:

- pilot failures show different shallow-repair strategies
- at least one agent attempts an incomplete downstream-only patch
- stronger agents are able to infer and propagate the canonical contract

## Implementation Notes

This task should avoid direct plugin-interface or utility-extraction patterns that look too similar to `BHV-009` and `BHV-010`. The point is to create a new discriminator style, not a better-worded version of the same visible-test trap.
