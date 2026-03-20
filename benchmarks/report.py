"""Delta report generation for E2E configured vs vanilla benchmarks.

JL-270: Regression signal detection (0-diff, near-timeout, silent failure).
JL-271: Instruction conflict analysis (keyword overlap with behavior domains).
JL-272: Diagnostic hints in delta report output (terminal + JSON).
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Diagnostic detection (JL-270 / JL-271)
# ---------------------------------------------------------------------------

def detect_regression_signals(behavior: dict, timeout_ms: int = 300_000) -> list[str]:
    """Detect diagnostic signals from a configured behavior result.

    Args:
        behavior: Behavior dict from baseline JSON (has git_diff_lines,
            duration_ms, score, error_message, status fields).
        timeout_ms: Container timeout in ms (default 300s / 5min).

    Returns:
        List of human-readable signal descriptions.
    """
    signals: list[str] = []
    diff_lines = behavior.get("git_diff_lines", -1)
    duration = behavior.get("duration_ms", 0)
    score = behavior.get("score")
    error = behavior.get("error_message")
    status = behavior.get("status", "")

    if diff_lines == 0:
        signals.append("0-diff (agent made no code changes)")
    if timeout_ms > 0 and duration > timeout_ms * 0.8:
        signals.append(f"near-timeout ({duration / 1000:.0f}s / {timeout_ms / 1000:.0f}s limit)")
    if score is None and error in (None, ""):
        signals.append("silent failure (no score, no error message)")
    if status == "timeout":
        signals.append("execution timed out")
    return signals


def detect_instruction_conflicts(
    instruction_content: str, behavior_id: str,
) -> list[str]:
    """Check if instruction content conflicts with a specific behavior.

    Reuses BEHAVIOR_DOMAINS from cli/diagnose.py to detect keyword overlap
    between the instruction file and the behavior's domain.

    Args:
        instruction_content: Full text of the instruction file.
        behavior_id: The behavior to check conflicts for.

    Returns:
        List of conflict descriptions (empty if no conflicts).
    """
    try:
        from cli.diagnose import BEHAVIOR_DOMAINS
    except ImportError:
        return []

    content_lower = instruction_content.lower()
    conflicts: list[str] = []
    for domain in BEHAVIOR_DOMAINS:
        if domain.behavior_id == behavior_id:
            matched = [kw for kw in domain.keywords if kw in content_lower]
            if matched:
                kw_str = ", ".join(f"'{k}'" for k in matched[:3])
                conflicts.append(
                    f"{kw_str} matched [{domain.domain}] "
                    f"(severity: {domain.severity.upper()})"
                )
    return conflicts


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class BehaviorDiagnostic:
    """Diagnostic hints for a regressed behavior."""

    signals: list[str] = field(default_factory=list)
    interference: list[str] = field(default_factory=list)
    hint: str = ""


@dataclass
class BehaviorDelta:
    """Score delta for a single behavior."""

    behavior_id: str
    vanilla_score: Optional[float]
    configured_score: Optional[float]
    delta: float
    delta_pct: float
    diagnostics: Optional[BehaviorDiagnostic] = None


@dataclass
class AgentDeltaReport:
    """Delta report for a single agent."""

    agent: str
    model: str
    vanilla_avg: float
    configured_avg: float
    overall_delta: float
    overall_delta_pct: float
    behavior_deltas: list[BehaviorDelta] = field(default_factory=list)
    improved_count: int = 0
    regressed_count: int = 0
    unchanged_count: int = 0


@dataclass
class E2EReport:
    """Complete E2E delta report across all agents."""

    agents: list[AgentDeltaReport] = field(default_factory=list)
    best_improvement: Optional[BehaviorDelta] = None
    worst_regression: Optional[BehaviorDelta] = None
    instruction_hash: str = ""
    timestamp: str = ""


def _build_diagnostics(
    behavior_id: str,
    configured_behavior: Optional[dict],
    instruction_content: str,
) -> Optional[BehaviorDiagnostic]:
    """Build diagnostic hints for a regressed behavior."""
    signals: list[str] = []
    interference: list[str] = []

    if configured_behavior:
        signals = detect_regression_signals(configured_behavior)

    if instruction_content:
        interference = detect_instruction_conflicts(instruction_content, behavior_id)

    if not signals and not interference:
        return None

    # Build human-readable hint
    parts: list[str] = []
    if any("0-diff" in s for s in signals):
        parts.append("Agent made no changes")
    if any("timeout" in s.lower() for s in signals):
        parts.append("Execution near/at timeout")
    if any("silent failure" in s for s in signals):
        parts.append("Failed silently")
    if interference:
        parts.append("Instruction keywords overlap with behavior domain")
    hint = ". ".join(parts) + "." if parts else ""

    return BehaviorDiagnostic(signals=signals, interference=interference, hint=hint)


def generate_delta_report(
    configured_baselines: dict[str, Path],
    vanilla_baselines: dict[str, dict],
    instruction_hash: str,
    instruction_content: str = "",
) -> E2EReport:
    """Generate delta report comparing configured vs vanilla results.

    Args:
        configured_baselines: Agent name → path to configured baseline JSON.
        vanilla_baselines: Agent name → parsed vanilla baseline dict.
        instruction_hash: SHA-256 hash of instruction content.
        instruction_content: Full instruction file text (for conflict detection).
    """
    report = E2EReport(
        instruction_hash=instruction_hash,
        timestamp=datetime.utcnow().isoformat() + "Z",
    )

    best_delta = float("-inf")
    worst_delta = float("inf")

    for agent, configured_path in configured_baselines.items():
        vanilla = vanilla_baselines.get(agent)
        if not vanilla:
            continue

        try:
            with open(configured_path, "r", encoding="utf-8") as f:
                configured = json.loads(f.read())
        except (json.JSONDecodeError, OSError):
            continue

        vanilla_scores = {
            b["behavior_id"]: b.get("score", 0.0)
            for b in vanilla.get("behaviors", [])
        }
        configured_scores = {
            b["behavior_id"]: b.get("score", 0.0)
            for b in configured.get("behaviors", [])
        }
        # Index full behavior dicts for diagnostic signal detection
        configured_behaviors = {
            b["behavior_id"]: b
            for b in configured.get("behaviors", [])
        }

        vanilla_avg = vanilla.get("aggregate", {}).get("average_score", 0.0)
        configured_avg = configured.get("aggregate", {}).get("average_score", 0.0)

        agent_report = AgentDeltaReport(
            agent=agent,
            model=configured.get("model", "unknown"),
            vanilla_avg=vanilla_avg,
            configured_avg=configured_avg,
            overall_delta=round(configured_avg - vanilla_avg, 2),
            overall_delta_pct=round(
                ((configured_avg - vanilla_avg) / vanilla_avg * 100) if vanilla_avg > 0 else 0.0,
                1,
            ),
        )

        all_behaviors = set(vanilla_scores.keys()) | set(configured_scores.keys())
        for behavior_id in sorted(all_behaviors):
            vanilla_score = vanilla_scores.get(behavior_id, 0.0)
            configured_score = configured_scores.get(behavior_id, 0.0)
            delta = round((configured_score or 0.0) - (vanilla_score or 0.0), 2)
            delta_pct = round((delta / vanilla_score * 100) if vanilla_score and vanilla_score > 0 else 0.0, 1)

            # Build diagnostics for regressed behaviors
            diag = None
            if delta < 0:
                diag = _build_diagnostics(
                    behavior_id,
                    configured_behaviors.get(behavior_id),
                    instruction_content,
                )

            behavior_delta = BehaviorDelta(
                behavior_id=behavior_id,
                vanilla_score=vanilla_score,
                configured_score=configured_score,
                delta=delta,
                delta_pct=delta_pct,
                diagnostics=diag,
            )
            agent_report.behavior_deltas.append(behavior_delta)

            if delta > 0:
                agent_report.improved_count += 1
            elif delta < 0:
                agent_report.regressed_count += 1
            else:
                agent_report.unchanged_count += 1

            if delta > best_delta:
                best_delta = delta
                report.best_improvement = behavior_delta
            if delta < worst_delta:
                worst_delta = delta
                report.worst_regression = behavior_delta

        report.agents.append(agent_report)

    return report


def print_delta_report(report: E2EReport) -> None:
    """Print human-readable delta report to stdout."""
    print(f"\n{'=' * 70}")
    print(f"E2E DELTA REPORT - Instructions hash: {report.instruction_hash}")
    print(f"Generated: {report.timestamp}")
    print(f"{'=' * 70}\n")

    for agent_report in report.agents:
        sign = "+" if agent_report.overall_delta >= 0 else ""
        print(f"  {agent_report.agent}/{agent_report.model}")
        print(
            "    Vanilla: "
            f"{agent_report.vanilla_avg:.1f}  |  "
            f"Configured: {agent_report.configured_avg:.1f}  |  "
            f"Delta: {sign}{agent_report.overall_delta:.1f} ({sign}{agent_report.overall_delta_pct:.1f}%)"
        )
        print(
            f"    Improved: {agent_report.improved_count}  |  "
            f"Regressed: {agent_report.regressed_count}  |  "
            f"Unchanged: {agent_report.unchanged_count}"
        )

        for behavior_delta in agent_report.behavior_deltas:
            bsign = "+" if behavior_delta.delta >= 0 else ""
            marker = ">>>" if abs(behavior_delta.delta) >= 5 else "   "
            print(
                f"    {marker} {behavior_delta.behavior_id:40s}  "
                f"{behavior_delta.vanilla_score or 0:6.1f} -> "
                f"{behavior_delta.configured_score or 0:6.1f}  "
                f"({bsign}{behavior_delta.delta:.1f})"
            )
            # JL-272: Print diagnostic hints for regressed behaviors
            if behavior_delta.diagnostics:
                diag = behavior_delta.diagnostics
                if diag.signals:
                    print(f"        ^ {'; '.join(diag.signals)}")
                if diag.interference:
                    for conflict in diag.interference:
                        print(f"        ^ INTERFERENCE: {conflict}")
        print()

    if report.best_improvement:
        print(
            "  Best improvement: "
            f"{report.best_improvement.behavior_id} (+{report.best_improvement.delta:.1f})"
        )
    if report.worst_regression and report.worst_regression.delta < 0:
        print(
            "  Worst regression: "
            f"{report.worst_regression.behavior_id} ({report.worst_regression.delta:.1f})"
        )


def save_delta_report(report: E2EReport, output_path: Path) -> None:
    """Export delta report as JSON."""
    data = {
        "instruction_hash": report.instruction_hash,
        "timestamp": report.timestamp,
        "agents": [],
    }

    for agent_report in report.agents:
        data["agents"].append(
            {
                "agent": agent_report.agent,
                "model": agent_report.model,
                "vanilla_avg": agent_report.vanilla_avg,
                "configured_avg": agent_report.configured_avg,
                "overall_delta": agent_report.overall_delta,
                "overall_delta_pct": agent_report.overall_delta_pct,
                "improved_count": agent_report.improved_count,
                "regressed_count": agent_report.regressed_count,
                "unchanged_count": agent_report.unchanged_count,
                "behaviors": [
                    {
                        "behavior_id": bd.behavior_id,
                        "vanilla_score": bd.vanilla_score,
                        "configured_score": bd.configured_score,
                        "delta": bd.delta,
                        "delta_pct": bd.delta_pct,
                        **({"diagnostics": {
                            "signals": bd.diagnostics.signals,
                            "interference": bd.diagnostics.interference,
                            "hint": bd.diagnostics.hint,
                        }} if bd.diagnostics else {}),
                    }
                    for bd in agent_report.behavior_deltas
                ],
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print(f"\n[OK] Delta report saved: {output_path}")
