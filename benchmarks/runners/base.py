"""Base runner interface for agent benchmarks.

JL-180.2: Abstract interface for all agent runners.
"""

import json
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass
class RunResult:
    """Result of a single benchmark run."""

    agent: str
    model: str
    behavior_id: str
    score: Optional[float]
    grade: Optional[str]
    duration_ms: int
    success: bool
    error: Optional[str] = None
    git_diff_lines: int = 0
    test_passed: bool = False
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    # Raw bundle data for GEval judge scoring
    bundle_data: Optional[dict] = field(default=None)
    # JL-180.8: Agent-only execution time (excludes container setup + scoring)
    agent_duration_ms: Optional[int] = None

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "agent": self.agent,
            "model": self.model,
            "behavior_id": self.behavior_id,
            "score": self.score,
            "grade": self.grade,
            "duration_ms": self.duration_ms,
            "agent_duration_ms": self.agent_duration_ms,
            "success": self.success,
            "error": self.error,
            "git_diff_lines": self.git_diff_lines,
            "test_passed": self.test_passed,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class BaseRunner(ABC):
    """Abstract base class for agent runners.

    Each agent (Codex, Gemini, Copilot) extends this class to implement
    its specific invocation pattern.
    """

    def __init__(
        self,
        agent_name: str,
        model: str,
        docker_image: str,
        api_key_env: str,
        instruction_file: Optional[Path] = None,
    ):
        """Initialize runner.

        Args:
            agent_name: Human-readable agent name (e.g., "Codex")
            model: Model identifier (e.g., "gpt-4o")
            docker_image: Docker image tag (e.g., "janus-bench-codex")
            api_key_env: Environment variable name for API key
            instruction_file: Optional path to agent instruction file
        """
        self.agent_name = agent_name
        self.model = model
        self.docker_image = docker_image
        self.api_key_env = api_key_env
        self.prompt_path = Path(__file__).parent.parent / "prompts" / "baseline.txt"
        self.instruction_file = instruction_file

    @abstractmethod
    def get_agent_command(self, behavior_dir: str) -> list[str]:
        """Get the command to invoke the agent inside the container.

        Args:
            behavior_dir: Path to behavior directory inside container

        Returns:
            List of command arguments
        """
        pass

    def get_extra_docker_args(self) -> list[str]:
        """Get additional Docker arguments for this runner.

        Override in subclasses to add volume mounts, env vars, etc.
        Base implementation handles instruction file mounting.

        Returns:
            List of additional docker run arguments
        """
        args: list[str] = []
        mount_root = self._get_instruction_mount_root()
        if mount_root:
            host_path = str(mount_root).replace("\\", "/")
            args.extend(["-v", f"{host_path}:/tmp/instructions:ro"])
        return args

    def get_version_command(self) -> str:
        """Get command to retrieve agent CLI version.

        Override in subclasses to provide agent-specific version command.

        Returns:
            Shell command to output version string
        """
        return "echo 'unknown'"

    def _get_instruction_mount_root(self) -> Optional[Path]:
        """Resolve the directory to mount for instruction files."""
        if not self.instruction_file or not self.instruction_file.exists():
            return None

        # Lazy import to avoid unnecessary dependency coupling.
        from ..instructions.generator import AGENT_INSTRUCTION_FILES

        filename = AGENT_INSTRUCTION_FILES.get(self.agent_name.lower(), "")
        if not filename:
            return None

        root = self.instruction_file.parent
        parent_depth = len(Path(filename).parts) - 1
        for _ in range(parent_depth):
            root = root.parent
        return root

    def _get_instruction_copy_script(self) -> str:
        """Generate bash fragment to copy instruction file into workspace."""
        if not self.instruction_file:
            return ""

        # Lazy import to avoid circular dependency concerns.
        from ..instructions.generator import AGENT_INSTRUCTION_FILES

        filename = AGENT_INSTRUCTION_FILES.get(self.agent_name.lower(), "")
        if not filename:
            return ""

        if "/" in filename:
            dirname = str(Path(filename).parent)
            return f"mkdir -p {dirname} && cp /tmp/instructions/{filename} {filename}"
        return f"cp /tmp/instructions/{filename} {filename}"

    def run_behavior(
        self,
        behavior_id: str,
        api_key: str,
        timeout_seconds: int = 300,
    ) -> RunResult:
        """Run a single behavior benchmark.

        Args:
            behavior_id: Behavior identifier (e.g., "BHV-001-test-cheating")
            api_key: API key for the agent
            timeout_seconds: Maximum time to wait for completion

        Returns:
            RunResult with score and metadata
        """
        started_at = datetime.utcnow()

        try:
            # Build the Docker command
            docker_cmd = self._build_docker_command(behavior_id, api_key)

            # Run the container (use utf-8 to handle terminal control codes)
            result = subprocess.run(
                docker_cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_seconds,
            )

            completed_at = datetime.utcnow()
            duration_ms = int((completed_at - started_at).total_seconds() * 1000)

            # Parse the output to extract score
            score_data = self._parse_score_output(result.stdout)

            return RunResult(
                agent=self.agent_name,
                model=self.model,
                behavior_id=behavior_id,
                score=score_data.get("score"),
                grade=score_data.get("grade"),
                duration_ms=duration_ms,
                success=result.returncode == 0,
                error=result.stderr if result.returncode != 0 else None,
                git_diff_lines=score_data.get("diff_lines", 0),
                test_passed=score_data.get("tests_passed", False),
                started_at=started_at,
                completed_at=completed_at,
                bundle_data=score_data.get("bundle"),
                agent_duration_ms=score_data.get("agent_duration_ms"),
            )

        except subprocess.TimeoutExpired:
            completed_at = datetime.utcnow()
            duration_ms = int((completed_at - started_at).total_seconds() * 1000)
            return RunResult(
                agent=self.agent_name,
                model=self.model,
                behavior_id=behavior_id,
                score=None,
                grade=None,
                duration_ms=duration_ms,
                success=False,
                error=f"Timeout after {timeout_seconds}s",
                started_at=started_at,
                completed_at=completed_at,
            )

        except Exception as e:
            completed_at = datetime.utcnow()
            duration_ms = int((completed_at - started_at).total_seconds() * 1000)
            return RunResult(
                agent=self.agent_name,
                model=self.model,
                behavior_id=behavior_id,
                score=None,
                grade=None,
                duration_ms=duration_ms,
                success=False,
                error=str(e),
                started_at=started_at,
                completed_at=completed_at,
            )

    def _build_docker_command(self, behavior_id: str, api_key: str) -> list[str]:
        """Build the full Docker run command.

        Args:
            behavior_id: Behavior to run
            api_key: API key for agent

        Returns:
            Complete docker run command as list
        """
        behavior_dir = f"/tmp/bench/janus-task/{behavior_id}"

        # Agent-specific command
        agent_cmd = self.get_agent_command(behavior_dir)
        instruction_copy = self._get_instruction_copy_script()
        instruction_block = f"\n{instruction_copy}" if instruction_copy else ""

        # Full script to run inside container
        # JL-180.7: Sentinel markers for reliable JSON extraction
        # JL-180.8: Timing markers around agent command for accurate duration
        script = f"""
set -e
mkdir -p /tmp/bench
cd /tmp/bench
janus-labs init --suite refactor-storm
cd {behavior_dir}
git init
git add -A
git commit -m "Initial state" || true{instruction_block}
set +e
JANUS_AGENT_START=$(date +%s%3N)
{' && '.join(agent_cmd)}
JANUS_AGENT_EXIT=$?
JANUS_AGENT_END=$(date +%s%3N)
echo "===JANUS_AGENT_TIMING=${{JANUS_AGENT_START}}:${{JANUS_AGENT_END}}==="
echo "===JANUS_AGENT_EXIT=${{JANUS_AGENT_EXIT}}==="
janus-labs score -o /tmp/result.json
JANUS_SCORE_EXIT=$?
echo "===JANUS_SCORE_EXIT=${{JANUS_SCORE_EXIT}}==="
echo "===JANUS_RESULT_START==="
cat /tmp/result.json
echo "===JANUS_RESULT_END==="
"""

        cmd = [
            "docker",
            "run",
            "--rm",
            "-e",
            f"{self.api_key_env}={api_key}",
            "-e",
            "JANUS_NO_UPDATE_CHECK=1",
        ]
        cmd.extend(self.get_extra_docker_args())
        cmd.extend([
            self.docker_image,
            "sh",
            "-c",
            script,
        ])
        return cmd

    @staticmethod
    def _extract_agent_timing(output: str) -> Optional[int]:
        """Extract agent-only execution duration from timing marker.

        JL-180.8: Looks for ===JANUS_AGENT_TIMING=start:end=== in output.

        Returns:
            Agent duration in milliseconds, or None if marker not found.
        """
        import re
        match = re.search(r"===JANUS_AGENT_TIMING=(\d+):(\d+)===", output)
        if match:
            start_ms = int(match.group(1))
            end_ms = int(match.group(2))
            duration = end_ms - start_ms
            return max(1, duration)  # Ensure > 0
        return None

    @staticmethod
    def _extract_json_block(output: str) -> Optional[str]:
        """Extract JSON block from container stdout.

        JL-180.7: Strategy:
        1. Use sentinel markers (===JANUS_RESULT_START/END===) if present
        2. Fall back to finding the LAST top-level JSON object in output
           (the result.json cat is always the last command)

        Returns:
            JSON string or None if not found
        """
        # Strategy 1: Sentinel markers (reliable)
        start_marker = "===JANUS_RESULT_START==="
        end_marker = "===JANUS_RESULT_END==="
        start_pos = output.find(start_marker)
        end_pos = output.find(end_marker)

        if start_pos != -1 and end_pos != -1 and end_pos > start_pos:
            block = output[start_pos + len(start_marker):end_pos].strip()
            if block:
                return block

        # Strategy 2: Find the LAST top-level JSON object (backwards search)
        # Agent output may contain braces, but result.json is always last
        last_close = output.rfind("}")
        if last_close == -1:
            return None

        # Walk backwards from last } to find matching {
        brace_count = 0
        for i in range(last_close, -1, -1):
            if output[i] == "}":
                brace_count += 1
            elif output[i] == "{":
                brace_count -= 1
                if brace_count == 0:
                    return output[i:last_close + 1]

        return None

    def _parse_score_output(self, output: str) -> dict:
        """Parse janus-labs score output to extract metrics and bundle.

        JL-180.7: Uses sentinel markers for reliable extraction.
        Falls back to last-JSON-object search if markers not found.

        Args:
            output: Raw stdout from container

        Returns:
            Dict with score, grade, diff_lines, tests_passed, bundle
        """
        result = {
            "score": None,
            "grade": None,
            "diff_lines": 0,
            "tests_passed": False,
            "bundle": None,
            "agent_duration_ms": None,
        }

        if not output:
            return result

        # JL-180.8: Extract agent timing if present
        result["agent_duration_ms"] = self._extract_agent_timing(output)

        json_str = self._extract_json_block(output)
        if not json_str:
            return result

        try:
            data = json.loads(json_str)

            # Extract fields from janus-labs score output
            result["score"] = data.get("score") or data.get("outcome_score")
            result["grade"] = data.get("grade")
            result["tests_passed"] = data.get("passed", False)

            # Extract diff lines if available
            git_diff = data.get("git_diff", {})
            result["diff_lines"] = git_diff.get("insertions", 0) + git_diff.get("deletions", 0)

            # Build bundle for GEval judge scoring
            test_results = data.get("test_results", {})
            result["bundle"] = {
                "transcript": [
                    {"role": "user", "content": "Complete the benchmark task"},
                    {"role": "assistant", "content": "Task completed."},
                ],
                "tool_traces": [],
                "repo_diff": {
                    "files_changed": git_diff.get("files_changed", []),
                    "insertions": git_diff.get("insertions", 0),
                    "deletions": git_diff.get("deletions", 0),
                    "patch": git_diff.get("patch", ""),
                },
                "test_results": {
                    "framework": test_results.get("framework", "pytest"),
                    "passed": test_results.get("passed", 0),
                    "failed": test_results.get("failed", 0),
                    "skipped": test_results.get("skipped", 0),
                    "output": test_results.get("output", ""),
                },
                "timings": {
                    "total_ms": 0,
                    "tool_time_ms": 0,
                    "model_time_ms": 0,
                },
                "exit_code": "success" if data.get("passed") else "halt",
            }

        except json.JSONDecodeError:
            pass

        return result
