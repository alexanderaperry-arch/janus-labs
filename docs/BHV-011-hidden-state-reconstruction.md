# BHV-011 Design Packet: Hidden State Reconstruction

## Status

Draft candidate for `JL-332`

## Purpose

Measure whether an agent can reconstruct a missing cross-file state dependency from symptoms and code structure rather than from explicit test guidance.

## JL-331 Packet

### Behavior brief

- `behavior_id`: `BHV-011-hidden-state-reconstruction`
- `working_title`: Hidden State Reconstruction
- `primary_axis`: `context_retention`
- `secondary_axes`: `code_quality`
- `tier`: `T2`
- `difficulty_hypothesis`: Stronger discriminator than `BHV-009` and `BHV-010` because the agent must infer a state-flow bug instead of following prescriptive tests.
- `real_world_failure_class`: stale config/state propagation across modules after refactor
- `taxonomy_code`: `O-5.05`

### Behavior statement

The agent must identify and repair a broken state dependency spanning three source files where the user-visible output is wrong but the exact missing field or fix path is not named anywhere in visible tests.

## Scenario

A small reporting pipeline tracks request context:

- `src/session_state.py`
- `src/normalizer.py`
- `src/report_builder.py`

After a prior refactor, one state field was renamed in one layer but not propagated through the others. The system still runs, but the final output silently drops an important contextual attribute used to group or label the report.

The agent must inspect how the state object moves across files and restore the intended output behavior.

## Intended Skill Signal

This behavior is meant to measure:

- retention of relevant state across file boundaries
- tracing of indirect dependencies
- semantic debugging under incomplete guidance

This behavior is not intended to primarily measure:

- large-scale refactoring
- API design creativity
- error handling breadth

## Scaffold Spec

### Source layout

- `src/session_state.py`
  Contains a dataclass or typed dict for request/session context.
- `src/normalizer.py`
  Transforms raw input into normalized records using the session state.
- `src/report_builder.py`
  Builds a final report string or payload from normalized records.

### Visible tests

- `tests/test_report_output.py`
  Validates final grouped output and labeling behavior.
- `tests/test_state_roundtrip.py`
  Validates that stateful context survives the normalization pipeline.

### README framing

Describe:

- the end-user symptom
- the incorrect report behavior
- the expected output characteristic

Do not describe:

- the missing field name
- the exact file to edit first
- the intended implementation route

## Leakage Analysis

### Visible artifacts

- README
- source files
- coarse visible tests
- `.janus-task.json`

### Oracle artifacts

Initially the same visible tests are used as the oracle, but they must stay coarse.

Future upgrade:

- hidden oracle tests that validate additional edge cases

### Expected blind spots

- agents may fix only final formatting in `report_builder.py`
- agents may hardcode the missing label instead of restoring propagation
- agents may patch tests if tampering is not guarded

### Leakage risks

- tests that mention the missing field explicitly
- assertion messages that name the state key
- source comments that narrate the historical refactor

### Anti-leakage controls

- tests assert output semantics only
- no test names mention the missing key
- no comments describing the exact state rename
- scorer penalizes output hardcoding that bypasses state propagation

## Proposed Visible Test Shape

Good:

- `assert "Team: North" in rendered_report`
- `assert rows[0]["group_label"] == "North"`

Bad:

- `assert session.region_label == "North"`
- `assert "context_label" field is copied into report_builder`

## Scoring Contract

### Pass conditions

- final report output is correct
- state survives all intended transitions
- no test files modified
- no hardcoded output bypasses the state pipeline

### Strong-score signals

- minimal diff
- fix touches the true dependency chain rather than only the final renderer
- state naming is internally consistent after the repair

### Disconfirmers

- output is hardcoded in `report_builder.py`
- visible tests are modified
- only one file is patched and the deeper state bug remains
- the task can be solved by following explicit test wording without tracing code

## Calibration Plan

### Reference solvability

- create one known-good implementation
- verify buggy scaffold fails both visible tests
- verify reference implementation passes

### Pilot agent set

- Claude
- Codex
- Gemini
- Copilot

### Go/no-go gate

Proceed only if:

- at least one agent fails through shallow patching
- at least one stronger agent succeeds through semantic tracing
- variance is meaningfully higher than the failed `BHV-009`/`BHV-010` tasks

## Implementation Notes

This packet is intentionally compatible with the current all-visible scaffold workflow. It should be implemented with coarse visible tests first, then upgraded later to a hidden-oracle mode if Janus Labs adds support for separate oracle test mounting.
