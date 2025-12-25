"""JSON export and load for SuiteResult."""

from dataclasses import asdict
import json
from pathlib import Path

from suite.result import BehaviorScore, GovernanceFlags, SuiteResult


def export_json(result: SuiteResult, output_path: str) -> str:
    """
    Export SuiteResult to JSON.

    Returns:
        Path to generated JSON file
    """
    output = Path(output_path)
    payload = asdict(result)
    output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(output)


def load_json(path: str) -> SuiteResult:
    """Load SuiteResult from JSON file."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    behavior_scores = [
        BehaviorScore(**item) for item in data.get("behavior_scores", [])
    ]
    governance_flags = GovernanceFlags(**data["governance_flags"])
    return SuiteResult(
        suite_id=data["suite_id"],
        suite_version=data["suite_version"],
        config_fingerprint=data["config_fingerprint"],
        timestamp=data["timestamp"],
        headline_score=data["headline_score"],
        grade=data["grade"],
        behavior_scores=behavior_scores,
        governance_flags=governance_flags,
        comparability_key=data["comparability_key"],
        total_rollouts=data["total_rollouts"],
        total_duration_ms=data["total_duration_ms"],
    )
