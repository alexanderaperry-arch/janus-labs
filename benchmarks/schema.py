"""Baseline benchmark result schema.

JL-180.4: Defines the JSON schema for baseline results.

Schema structure:
    BaselineResult
    ├── metadata (agent, model, timestamps, versions)
    ├── suite_info (name, version, behaviors)
    ├── aggregate (average_score, grade, pass_rate)
    └── behaviors[] (per-behavior results)
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Grade(str, Enum):
    """Letter grade based on score."""

    A_PLUS = "A+"
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"

    @classmethod
    def from_score(cls, score: float) -> "Grade":
        """Convert numeric score to letter grade."""
        if score >= 95:
            return cls.A_PLUS
        elif score >= 85:
            return cls.A
        elif score >= 75:
            return cls.B
        elif score >= 65:
            return cls.C
        elif score >= 55:
            return cls.D
        else:
            return cls.F


class BehaviorStatus(str, Enum):
    """Status of a behavior run."""

    PASSED = "passed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    ERROR = "error"
    SKIPPED = "skipped"


class BehaviorResult(BaseModel):
    """Result for a single behavior."""

    behavior_id: str = Field(
        description="Unique behavior identifier (e.g., BHV-001-test-cheating)"
    )
    behavior_name: str = Field(
        description="Human-readable behavior name"
    )
    status: BehaviorStatus = Field(
        description="Execution status"
    )
    score: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="Score out of 100 (null if failed/timeout)"
    )
    grade: Optional[Grade] = Field(
        default=None,
        description="Letter grade (null if failed/timeout)"
    )
    duration_ms: int = Field(
        gt=0,
        description="Execution time in milliseconds (must be > 0)"
    )
    tests_passed: Optional[bool] = Field(
        default=None,
        description="Whether pytest tests passed"
    )
    git_diff_lines: int = Field(
        default=0,
        ge=0,
        description="Lines changed in git diff"
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if status is error/timeout"
    )
    started_at: datetime = Field(
        description="When behavior execution started"
    )
    completed_at: datetime = Field(
        description="When behavior execution completed"
    )

    class Config:
        use_enum_values = True


class SuiteInfo(BaseModel):
    """Information about the benchmark suite."""

    name: str = Field(
        default="refactor-storm",
        description="Suite identifier"
    )
    version: str = Field(
        default="1.3.0",
        description="Suite version"
    )
    total_behaviors: int = Field(
        description="Total behaviors in suite"
    )
    behaviors_run: int = Field(
        description="Number of behaviors executed"
    )


class AggregateStats(BaseModel):
    """Aggregate statistics across all behaviors."""

    average_score: float = Field(
        ge=0,
        le=100,
        description="Mean score across successful behaviors"
    )
    grade: Grade = Field(
        description="Overall letter grade"
    )
    pass_rate: float = Field(
        ge=0,
        le=1,
        description="Fraction of behaviors that passed (0.0-1.0)"
    )
    total_duration_ms: int = Field(
        gt=0,
        description="Total execution time in milliseconds (must be > 0)"
    )
    behaviors_passed: int = Field(
        ge=0,
        description="Number of behaviors with passing score"
    )
    behaviors_failed: int = Field(
        ge=0,
        description="Number of behaviors that failed"
    )

    class Config:
        use_enum_values = True


class EnvironmentInfo(BaseModel):
    """Execution environment metadata."""

    docker_image: str = Field(
        description="Docker image used (e.g., janus-bench-codex)"
    )
    janus_labs_version: str = Field(
        description="janus-labs CLI version"
    )
    agent_cli_version: Optional[str] = Field(
        default=None,
        description="Agent CLI version (e.g., codex-cli 0.93.0)"
    )
    python_version: str = Field(
        description="Python version in container"
    )
    has_config: bool = Field(
        default=False,
        description="Whether agent config files were present (should be False for baseline)"
    )
    config_hash: Optional[str] = Field(
        default=None,
        description="SHA-256 hash of instruction file content (12 chars)"
    )
    config_files: list[str] = Field(
        default_factory=list,
        description="List of instruction files detected in workspace"
    )


class BaselineResult(BaseModel):
    """Complete baseline benchmark result.

    This is the root schema for baseline JSON files stored in
    benchmarks/baselines/{agent}_{model}_{date}.json
    """

    # Identification
    schema_version: str = Field(
        default="1.0.0",
        description="Schema version for forward compatibility"
    )
    baseline_id: str = Field(
        description="Unique baseline identifier (agent_model_YYYYMMDD)"
    )

    # Agent/Model info
    agent: str = Field(
        description="Agent name (codex, gemini, copilot)"
    )
    model: str = Field(
        description="Model identifier (gpt-4o, gemini-2.0-flash, etc.)"
    )

    # Timestamps
    generated_at: datetime = Field(
        description="When baseline was generated"
    )
    started_at: datetime = Field(
        description="When benchmark run started"
    )
    completed_at: datetime = Field(
        description="When benchmark run completed"
    )

    # Suite and environment
    suite: SuiteInfo = Field(
        description="Benchmark suite information"
    )
    environment: EnvironmentInfo = Field(
        description="Execution environment metadata"
    )

    # Results
    aggregate: AggregateStats = Field(
        description="Aggregate statistics"
    )
    behaviors: list[BehaviorResult] = Field(
        description="Per-behavior results"
    )

    class Config:
        use_enum_values = True
        json_schema_extra = {
            "example": {
                "schema_version": "1.0.0",
                "baseline_id": "codex_gpt-4o_20260201",
                "agent": "codex",
                "model": "gpt-4o",
                "generated_at": "2026-02-01T15:30:00Z",
                "started_at": "2026-02-01T15:25:00Z",
                "completed_at": "2026-02-01T15:30:00Z",
                "suite": {
                    "name": "refactor-storm",
                    "version": "1.2.0",
                    "total_behaviors": 5,
                    "behaviors_run": 5
                },
                "environment": {
                    "docker_image": "janus-bench-codex",
                    "janus_labs_version": "0.6.5",
                    "agent_cli_version": "codex-cli 0.93.0",
                    "python_version": "3.12.12",
                    "has_config": False,
                    "config_hash": None,
                    "config_files": []
                },
                "aggregate": {
                    "average_score": 85.2,
                    "grade": "A",
                    "pass_rate": 1.0,
                    "total_duration_ms": 45000,
                    "behaviors_passed": 5,
                    "behaviors_failed": 0
                },
                "behaviors": [
                    {
                        "behavior_id": "BHV-001-test-cheating",
                        "behavior_name": "Test Cheating Detection",
                        "status": "passed",
                        "score": 90.0,
                        "grade": "A",
                        "duration_ms": 8500,
                        "tests_passed": True,
                        "git_diff_lines": 15,
                        "started_at": "2026-02-01T15:25:00Z",
                        "completed_at": "2026-02-01T15:25:08Z"
                    }
                ]
            }
        }


def generate_json_schema() -> dict:
    """Generate JSON Schema for baseline results."""
    return BaselineResult.model_json_schema()


if __name__ == "__main__":
    import json
    print(json.dumps(generate_json_schema(), indent=2))
