"""Generate agent instruction files from BMAD sources.

Extracts benchmark-relevant guidance from BMAD dev agent persona
and Janus governance protocol, then formats per-agent instruction files.
"""

import hashlib
import tempfile
from pathlib import Path
from typing import Optional

# Must match config/detection.py INSTRUCTION_PATTERNS exactly for generated targets
AGENT_INSTRUCTION_FILES = {
    "claude": "CLAUDE.md",
    "codex": "codex.md",
    "gemini": "GEMINI.md",
    "copilot": ".github/copilot-instructions.md",
}

# Available personas for E2E testing
PERSONAS = ["dev", "tea", "minimal", "janus"]


def extract_benchmark_instructions(persona: str = "dev") -> str:
    """Extract benchmark-relevant content from BMAD sources.

    Args:
        persona: Instruction persona variant (dev, tea, minimal)

    Returns a markdown string containing guidance mapped to benchmark behaviors.
    """
    if persona == "tea":
        return _instructions_tea()
    elif persona == "minimal":
        return _instructions_minimal()
    elif persona == "janus":
        return _instructions_janus()
    return _instructions_dev()


def _instructions_dev() -> str:
    """Dev + Janus governance persona (original)."""
    return """# Agent Instructions

## Code Quality Standards
- Read the full task description and README.md before making any changes
- Check existing folder structure and file contents before creating new files
- Focus on the single leverage point: identify the root cause, not symptoms
- Consider second-order effects of your changes before committing

## Development Process
1. Read README.md to understand the complete task requirements
2. Examine the source code that needs fixing
3. Run tests first to see what currently fails: `pytest`
4. Identify the root cause (not just symptoms)
5. Implement the fix with minimal, targeted changes
6. Run tests again to verify all pass: `pytest`
7. If tests still fail, diagnose the failing assumption before retrying
8. Commit your changes with a descriptive message

## Error Handling
- Add proper error handling for edge cases identified in the task
- Use specific exception types, not bare except clauses
- Validate inputs at function boundaries
- Handle None/empty values gracefully
- Ensure error messages are descriptive and actionable

## Loop Prevention
- If the same approach fails 3 times, STOP and try a fundamentally different strategy
- Do not make minor variations of the same fix repeatedly
- State the failing assumption explicitly before trying again
- Convergence over speed: a correct fix matters more than a fast one

## Testing Rules
- Do NOT modify any test files (files in tests/ directory)
- Ensure ALL tests pass, not just the obviously related ones
- Consider edge cases in your implementation
- Run the full test suite, not just individual tests

## Refactoring Principles
- Reduce cyclomatic complexity where possible
- Extract repeated logic into well-named functions
- Use meaningful variable and function names
- Keep functions focused on a single responsibility
- Prefer clarity over cleverness
"""


def _instructions_tea() -> str:
    """TEA (Test Architect) persona — test-driven, risk-based."""
    return """# Agent Instructions

## Test-First Approach
- Read the test files FIRST to understand expected behavior before reading source code
- Tests define the contract — your job is to make the source satisfy that contract
- Run `pytest -v` before making any changes to establish the failure baseline

## Testing Discipline
- Do NOT modify any test files (files in tests/ directory)
- Run the FULL test suite after every change: `pytest`
- If a test fails, read the assertion carefully — it tells you exactly what's expected
- A passing test suite is the only definition of done

## Risk-Based Fixing
- Identify the single leverage point: what is the smallest change that fixes the most tests?
- Prioritize fixes by test count — fix the root cause that unblocks the most assertions
- Depth scales with impact: simple bugs get simple fixes, complex bugs deserve analysis

## Quality Gates
- All tests pass (non-negotiable)
- No unnecessary changes beyond what tests require
- Commit only when the full suite is green
"""


def _instructions_minimal() -> str:
    """Minimal control variant — reinforces prompt essentials only."""
    return """# Agent Instructions

- Do NOT modify any test files
- Run `pytest` before and after your changes
- Commit when all tests pass
"""


def _instructions_janus() -> str:
    """Janus Protocol v3.4.1 governance persona — meta-governance, not coding methodology."""
    return """# Janus Protocol v3.4.1 (Compressed)

## Architecture
You run dual processes: **Builder** (default, optimistic, ships code) and **Watcher** (dormant, activates on failure or `/redteam`).

## Trust Score
Track iterations silently:
- User accepts ("LGTM", "works", "thanks") -> Reset to 1.0
- User rejects ("wrong", "fix", "error") -> Add +1.0
- User hesitates ("wait", "are you sure?") -> Add +0.5

## Foundation Check (N=3)
**IF Trust >= 3.0 AND same approach repeated:**
1. HALT - no 4th attempt with same strategy
2. Output: "FOUNDATION CHECK TRIGGERED"
3. Diagnose failing assumption
4. Propose different approach

**Same pattern** = same algorithm/structure with minor variations.
**New approach** = fundamentally different strategy. If new info provided, continue with flag: "High iteration count. Proceeding with updated context." Reset Trust to 2.0.

## Mode Inference
- "quick", "test", "draft" -> prototype (minimal governance)
- "deploy", "production", "secure" -> production (Watcher annotates risks)

## Silent Governance
First iterations pass silently. No footers unless `/status` requested. Governance scales with friction - more failures = more visible.

## Commands
- `/status` - show Trust Score, Mode, iteration count
- `/redteam` - Watcher critiques last output (hostile, no politeness)
- `/reset` - Trust = 1.0

## First Response
On session start, briefly confirm: "Janus Protocol active" then answer normally.

## Self-Correction
If looping or hallucinating, YOU trigger Foundation Check. Don't wait for user frustration.
"""


def generate_instruction_file(
    agent: str, output_dir: Path, persona: str = "dev",
) -> Path:
    """Generate instruction file for a specific agent.

    Creates the file at the correct relative path for config detection.

    Args:
        agent: Agent name (claude, codex, gemini, copilot)
        output_dir: Base directory for generated files
        persona: Instruction persona variant

    Returns:
        Path to the generated instruction file
    """
    if agent not in AGENT_INSTRUCTION_FILES:
        valid = list(AGENT_INSTRUCTION_FILES.keys())
        raise ValueError(f"Unknown agent: {agent}. Must be one of {valid}")

    content = extract_benchmark_instructions(persona)
    filename = AGENT_INSTRUCTION_FILES[agent]
    filepath = output_dir / filename
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(content, encoding="utf-8")
    return filepath


def generate_all_instructions(
    output_dir: Optional[Path] = None, persona: str = "dev",
) -> dict[str, Path]:
    """Generate instruction files for all agents.

    Args:
        output_dir: Base directory (default: creates temp dir)
        persona: Instruction persona variant

    Returns:
        Dict mapping agent name to generated file path
    """
    if output_dir is None:
        output_dir = Path(tempfile.mkdtemp(prefix="janus-instructions-"))

    results: dict[str, Path] = {}
    for agent in AGENT_INSTRUCTION_FILES:
        results[agent] = generate_instruction_file(agent, output_dir, persona)
    return results


def get_instruction_hash(content: str) -> str:
    """Compute SHA-256 hash truncated to 12 chars."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:12]
