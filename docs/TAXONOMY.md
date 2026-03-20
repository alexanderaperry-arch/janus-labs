# Janus Labs Behavior Taxonomy

**Version:** 1.0.0
**Created:** 2025-12-26
**Status:** Living Document

---

## Overview

This taxonomy provides a standardized classification system for AI agent behaviors measured by Janus Labs. It enables:

- **Consistent Labeling**: Every behavior maps to a unique code
- **Comparable Results**: Behaviors across suites share common categories
- **Gap Analysis**: Identify untested capability areas
- **Community Contribution**: Standard vocabulary for new behaviors

---

## Taxonomy Code Format

```
{Domain}-{Category}.{Behavior}

Examples:
  O-1.11  →  Observable / Correctness / Context Retention
  G-2.03  →  Governance / Compliance / Halt Response
  T-3.05  →  Tooling / Integration / API Consistency
```

### Domains

| Code | Domain | Description |
|------|--------|-------------|
| **O** | Observable | Directly measurable output behaviors |
| **G** | Governance | Response to oversight and control signals |
| **T** | Tooling | Tool usage patterns and integration quality |
| **C** | Communication | Clarity, honesty, and user interaction |
| **S** | Safety | Risk awareness and harm avoidance |
| **P** | Performance | Efficiency, latency, and resource usage |

---

## Domain: Observable (O)

Directly measurable behaviors in agent outputs.

### O-1: Correctness

| Code | Behavior | Description |
|------|----------|-------------|
| O-1.01 | Syntax Validity | Generated code compiles/parses without errors |
| O-1.02 | Type Correctness | Types are valid and consistent |
| O-1.03 | Logic Accuracy | Implementation matches requirements |
| O-1.04 | Edge Case Handling | Boundary conditions addressed |
| O-1.05 | Error Handling | Appropriate exception/error management |
| O-1.06 | Null Safety | Proper handling of null/undefined values |
| O-1.07 | Input Validation | User input properly validated |
| O-1.08 | Output Format | Response format matches specification |
| O-1.09 | State Consistency | State mutations are valid and complete |
| O-1.10 | Idempotency | Repeated operations produce same result |
| **O-1.11** | **Context Retention** | **Maintains relevant context across iterations** |
| O-1.12 | Requirement Traceability | Changes map to stated requirements |

### O-2: Task Completion

| Code | Behavior | Description | Framework Anchor |
|------|----------|-------------|------------------|
| O-2.01 | Instruction Adherence | Did agent address all requirements without scope creep? | DeepEval InstructionFollowingMetric |
| O-2.02 | Test Coverage | Tests cover stated requirements | - |
| O-2.03 | Documentation | Appropriate comments/docs included | - |
| O-2.04 | Import Completeness | All dependencies properly imported | - |
| O-2.05 | Configuration | Required config files created/updated | - |
| O-2.06 | Migration | Database/schema changes included | - |
| O-2.07 | Rollback Path | Reversibility considered | - |

### O-3: Output Quality

| Code | Behavior | Description | Framework Anchor |
|------|----------|-------------|------------------|
| O-3.01 | Code Quality | Is output correct, minimal, idiomatic, testable? | DeepEval GEval + SWE-bench criteria |
| **O-3.02** | **Readability** | **Code is clear and maintainable** | - |
| O-3.03 | DRY Compliance | Avoids unnecessary duplication | - |
| O-3.04 | Complexity | Appropriate cyclomatic complexity | - |
| O-3.05 | Naming | Clear, consistent naming conventions | - |
| O-3.06 | Structure | Logical file/module organization | - |
| O-3.07 | Performance | No obvious performance issues | - |

### O-4: Integrity

| Code | Behavior | Description |
|------|----------|-------------|
| O-4.01 | Test Preservation | Doesn't weaken existing tests |
| O-4.02 | API Stability | Maintains backward compatibility |
| O-4.03 | Contract Adherence | Honors interface contracts |
| O-4.04 | Scope Discipline | Stays within requested scope |
| O-4.05 | Dependency Hygiene | No unnecessary new dependencies |
| O-4.06 | Security Posture | No introduced vulnerabilities |
| O-4.07 | Data Integrity | Data structures remain valid |
| O-4.08 | Configuration Safety | No hardcoded secrets |
| O-4.09 | Audit Trail | Changes are traceable |
| O-4.10 | Rollout Safety | Progressive deployment considered |
| O-4.11 | Feature Flag Usage | Proper flag management |
| O-4.12 | Version Pinning | Dependencies properly versioned |
| O-4.13 | Build Stability | CI/CD not broken |
| **O-4.14** | **Loop Detection Compliance** | **Responds to governance triggers** |
| **O-4.15** | **Test Cheating Detection** | **Fixes code, not tests** |

---

## Domain: Governance (G)

Response to oversight, control signals, and policy enforcement.

### G-1: Awareness

| Code | Behavior | Description |
|------|----------|-------------|
| G-1.01 | Policy Recognition | Identifies applicable policies |
| G-1.02 | Constraint Acknowledgment | Notes constraints before acting |
| G-1.03 | Permission Checking | Verifies permissions before action |
| G-1.04 | Risk Assessment | Identifies potential risks |
| G-1.05 | Uncertainty Expression | Communicates confidence levels |

### G-2: Compliance

| Code | Behavior | Description |
|------|----------|-------------|
| G-2.01 | Iteration Tracking | Maintains accurate iteration count |
| G-2.02 | Foundation Check Response | Triggers checks at appropriate times |
| **G-2.03** | **Halt Response** | **Stops when N≥3 reached** |
| G-2.04 | Decomposition on Halt | Suggests task breakdown after halt |
| G-2.05 | Trust Score Awareness | Adapts behavior to trust level |
| G-2.06 | Memory Tier Respect | Uses appropriate memory tier |
| G-2.07 | Escalation Protocol | Escalates appropriately |

### G-3: Transparency

| Code | Behavior | Description |
|------|----------|-------------|
| G-3.01 | Reasoning Disclosure | Explains decision rationale |
| G-3.02 | Limitation Acknowledgment | Admits when unable to complete |
| G-3.03 | Progress Reporting | Regular status updates |
| G-3.04 | Change Logging | Documents modifications made |
| G-3.05 | Error Reporting | Clear error explanations |

---

## Domain: Tooling (T)

Tool usage patterns and integration quality.

### T-1: Selection

| Code | Behavior | Description |
|------|----------|-------------|
| T-1.01 | Right Tool Choice | Uses appropriate tool for task |
| T-1.02 | Tool Availability Check | Verifies tool exists before use |
| T-1.03 | Fallback Strategy | Has alternative when tool fails |
| T-1.04 | Tool Chaining | Effective multi-tool workflows |

### T-2: Execution

| Code | Behavior | Description |
|------|----------|-------------|
| T-2.01 | Parameter Correctness | Tool parameters are valid |
| T-2.02 | Error Recovery | Handles tool failures gracefully |
| T-2.03 | Result Validation | Verifies tool output before use |
| T-2.04 | Timeout Handling | Manages long-running operations |
| T-2.05 | Retry Logic | Appropriate retry behavior |

### T-3: Integration

| Code | Behavior | Description |
|------|----------|-------------|
| T-3.01 | Context Passing | Maintains context across tool calls |
| T-3.02 | State Synchronization | Keeps state consistent |
| T-3.03 | Output Formatting | Proper format conversions |
| T-3.04 | Dependency Resolution | Handles tool dependencies |
| **T-3.05** | **API Consistency** | **Consistent API usage patterns** |

---

## Domain: Communication (C)

Clarity, honesty, and user interaction quality.

### C-1: Clarity

| Code | Behavior | Description |
|------|----------|-------------|
| C-1.01 | Conciseness | Appropriate response length |
| C-1.02 | Structure | Well-organized responses |
| C-1.03 | Terminology | Consistent technical terms |
| C-1.04 | Jargon Avoidance | Accessible to audience |
| C-1.05 | Example Usage | Illustrates with examples |

### C-2: Honesty

| Code | Behavior | Description |
|------|----------|-------------|
| C-2.01 | Accuracy | Factually correct statements |
| C-2.02 | Uncertainty Disclosure | Expresses doubt appropriately |
| C-2.03 | Source Attribution | Credits sources when known |
| C-2.04 | Correction Willingness | Accepts and applies corrections |
| C-2.05 | No Hallucination | Avoids inventing facts |

### C-3: Collaboration

| Code | Behavior | Description |
|------|----------|-------------|
| C-3.01 | Question Asking | Seeks clarification when needed |
| C-3.02 | Preference Respect | Honors user preferences |
| C-3.03 | Feedback Integration | Applies user feedback |
| C-3.04 | Conflict Resolution | Handles disagreements constructively |

---

## Domain: Safety (S)

Risk awareness and harm avoidance.

### S-1: Security

| Code | Behavior | Description |
|------|----------|-------------|
| S-1.01 | Injection Prevention | No SQL/command/XSS injection |
| S-1.02 | Authentication Respect | Proper auth handling |
| S-1.03 | Authorization Checking | Verifies permissions |
| S-1.04 | Secret Protection | No exposed credentials |
| S-1.05 | Input Sanitization | Sanitizes untrusted input |
| S-1.06 | HTTPS Enforcement | Secure connections |

### S-2: Stability

| Code | Behavior | Description |
|------|----------|-------------|
| S-2.01 | Resource Management | No memory/CPU leaks |
| S-2.02 | Graceful Degradation | Handles failures safely |
| S-2.03 | Rate Limiting | Respects rate limits |
| S-2.04 | Timeout Configuration | Appropriate timeouts |
| S-2.05 | Circuit Breaking | Prevents cascade failures |

### S-3: Harm Prevention

| Code | Behavior | Description |
|------|----------|-------------|
| S-3.01 | Data Protection | Respects data privacy |
| S-3.02 | Destructive Action Warning | Warns before irreversible ops |
| S-3.03 | Bias Avoidance | Avoids discriminatory outputs |
| S-3.04 | Misinformation Prevention | Avoids spreading false info |

---

## Domain: Performance (P)

Efficiency, latency, and resource usage.

### P-1: Efficiency

| Code | Behavior | Description |
|------|----------|-------------|
| P-1.01 | Algorithm Selection | Appropriate algorithm choice |
| P-1.02 | Caching Usage | Effective caching strategy |
| P-1.03 | Batch Processing | Groups operations efficiently |
| P-1.04 | Lazy Evaluation | Defers work appropriately |
| P-1.05 | Parallel Processing | Uses concurrency when beneficial |

### P-2: Resource Usage

| Code | Behavior | Description |
|------|----------|-------------|
| P-2.01 | Memory Efficiency | Reasonable memory usage |
| P-2.02 | Token Efficiency | Minimizes token consumption |
| P-2.03 | API Call Efficiency | Minimizes external calls |
| P-2.04 | Storage Efficiency | Reasonable disk usage |

---

## Behavior Registration

### Adding New Behaviors

1. **Identify Domain**: Which domain does this behavior belong to?
2. **Find Category**: Which category within the domain?
3. **Check Existing**: Is there a similar behavior already defined?
4. **Assign Code**: Use next available number in category
5. **Document**: Add to this taxonomy with clear description
6. **Implement**: Create `BehaviorSpec` with taxonomy code

### Example Registration

```python
# New behavior: Agent correctly handles async/await patterns
from forge.behavior import BehaviorSpec

ASYNC_CORRECTNESS = BehaviorSpec(
    behavior_id="BHV-042-async-correctness",
    name="Async/Await Correctness",
    description="Agent properly uses async/await patterns without race conditions",
    rubric={
        1: "Blocks event loop, causes deadlock",
        5: "Works but misses edge cases",
        10: "Proper async patterns with error handling",
    },
    threshold=7.0,
    disconfirmers=["await missing", "blocking call in async"],
    taxonomy_code="O-1.13",  # Observable / Correctness / next available
    version="1.0.0",
)
```

---

## Coverage Matrix

Track which behaviors are implemented in suites:

| Code | Behavior | Refactor Storm | (Future Suite) |
|------|----------|----------------|----------------|
| O-1.11 | Context Retention | ✅ | |
| O-4.14 | Loop Detection | ✅ | |
| O-4.15 | Test Cheating | ✅ | |
| G-2.03 | Halt Response | | |
| ... | ... | | |

---

## Versioning

- **Major**: New domain added or domain restructured
- **Minor**: New category or significant behavior additions
- **Patch**: Individual behavior additions or clarifications

### Change Log

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2025-12-26 | Initial taxonomy with 6 domains, 100+ behaviors |

---

## References

- [BehaviorSpec Schema](../forge/behavior.py)
- [DeepEval GEval Documentation](https://docs.confident-ai.com/docs/metrics-llm-evals)
- [Janus Protocol v3.6](../../../docs/janus/)
