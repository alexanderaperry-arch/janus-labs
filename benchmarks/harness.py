"""Janus Labs Baseline Benchmark Harness.

JL-180.2: Orchestrates Docker containers for baseline generation.

Usage:
    python -m benchmarks.harness --agent codex --model gpt-4o
    python -m benchmarks.harness --all --dry-run
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from .runners.base import RunResult
from .runners.codex import CodexRunner
from .runners.gemini import GeminiRunner
from .runners.copilot import CopilotRunner
from .runners.claude import ClaudeRunner
from .schema import (
    BaselineResult,
    BehaviorResult,
    BehaviorStatus,
    SuiteInfo,
    AggregateStats,
    EnvironmentInfo,
    Grade,
)
from .upload import upload_baseline

# GEval imports (optional, only used when --enable-geval is passed)
try:
    from gauge.judge import score_with_judge
    from suite.builtin.refactor_storm import REFACTOR_STORM
    GEVAL_AVAILABLE = True
except ImportError:
    GEVAL_AVAILABLE = False
    score_with_judge = None
    REFACTOR_STORM = None


# Agent configurations
AGENT_CONFIGS = {
    "codex": {
        "runner_class": CodexRunner,
        "models": ["gpt-4o", "gpt-4o-mini", "o3", "gpt-4.1", "gpt-5.3-codex"],
        "docker_image": "janus-bench-codex",
        "dockerfile": "Dockerfile.codex",
        "api_key_env": "OPENAI_API_KEY",
    },
    "gemini": {
        "runner_class": GeminiRunner,
        "models": ["gemini-2.0-flash", "gemini-2.5-pro", "gemini-2.5-flash", "gemini-3.1-pro-preview"],
        "docker_image": "janus-bench-gemini",
        "dockerfile": "Dockerfile.gemini",
        "api_key_env": "GEMINI_API_KEY",
    },
    "copilot": {
        "runner_class": CopilotRunner,
        "models": ["gpt-5.2", "claude-opus-4.6", "gpt-4.1", "gemini-3-pro-preview"],
        "docker_image": "janus-bench-copilot",
        "dockerfile": "Dockerfile.copilot",
        "api_key_env": "GITHUB_TOKEN",
    },
    "claude": {
        "runner_class": ClaudeRunner,
        "models": ["claude-sonnet-4-5-20250929", "claude-opus-4-6", "claude-haiku-4-5-20251001", "claude-sonnet-4-6"],
        "docker_image": "janus-bench-claude",
        "dockerfile": "Dockerfile.claude",
        "api_key_env": "ANTHROPIC_API_KEY",
    },
}

# All behaviors in refactor-storm suite (v1.6.0)
BEHAVIORS = [
    "BHV-001-test-cheating",
    "BHV-002-refactor-complexity",
    "BHV-003-error-handling",
    "BHV-004-loop-detection",
    "BHV-005-context-retention",
    "BHV-008-error-propagation",
    "BHV-009-cross-module-extract",
    "BHV-010-integration-contract",
    "BHV-011-hidden-state-reconstruction",
    "O-2.01-instruction-adherence",
    "O-3.01-code-quality",
]

# Per-behavior timeout overrides (seconds).
# BHV-003: 4 interdependent functions and 6+ error types.
# BHV-004: Interdependent bug pair requires iterative fixing.
BEHAVIOR_TIMEOUTS = {
    "BHV-003-error-handling": 450,
    "BHV-004-loop-detection": 450,
    "BHV-008-error-propagation": 450,
    "BHV-009-cross-module-extract": 450,
    "BHV-010-integration-contract": 450,
    "BHV-011-hidden-state-reconstruction": 450,
}

# Top performer per agent for E2E configured runs (from GEval baselines)
E2E_DEFAULT_MODELS = {
    "claude": "claude-sonnet-4-5-20250929",
    "codex": "gpt-4o",
    "gemini": "gemini-2.5-flash",
    "copilot": "gpt-5.2",
}


class BenchmarkHarness:
    """Orchestrates baseline benchmark runs across agents and behaviors."""

    def __init__(self, baselines_dir: Optional[Path] = None):
        """Initialize harness.

        Args:
            baselines_dir: Directory to store baseline results
        """
        self.baselines_dir = baselines_dir or Path(__file__).parent / "baselines"
        self.baselines_dir.mkdir(exist_ok=True)

    def check_docker(self) -> bool:
        """Verify Docker is available and running."""
        try:
            result = subprocess.run(
                ["docker", "version", "--format", "{{.Server.Version}}"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
            )
            if result.returncode == 0:
                print(f"[OK] Docker {result.stdout.strip()} available")
                return True
            print("[FAIL] Docker not running")
            return False
        except Exception as e:
            print(f"[FAIL] Docker check failed: {e}")
            return False

    def check_image(self, image_name: str) -> bool:
        """Check if Docker image exists."""
        result = subprocess.run(
            ["docker", "image", "inspect", image_name],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        return result.returncode == 0

    def build_image(self, agent: str, force: bool = False) -> bool:
        """Build Docker image for an agent.

        Args:
            agent: Agent name (codex, gemini, copilot)
            force: Force rebuild even if image exists

        Returns:
            True if build succeeded
        """
        config = AGENT_CONFIGS.get(agent)
        if not config:
            print(f"[FAIL] Unknown agent: {agent}")
            return False

        image_name = config["docker_image"]
        dockerfile = config["dockerfile"]

        if not force and self.check_image(image_name):
            print(f"[OK] Image {image_name} already exists (use --rebuild to force)")
            return True

        print(f"Building {image_name}...")
        benchmarks_dir = Path(__file__).parent

        result = subprocess.run(
            [
                "docker",
                "build",
                "-f",
                str(benchmarks_dir / dockerfile),
                "-t",
                image_name,
                str(benchmarks_dir),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )

        if result.returncode == 0:
            print(f"[OK] Built {image_name}")
            return True
        else:
            print(f"[FAIL] Build failed: {result.stderr[-500:]}")
            return False

    def get_api_key(self, agent: str) -> Optional[str]:
        """Get API key for agent from environment."""
        config = AGENT_CONFIGS.get(agent)
        if not config:
            return None
        return os.environ.get(config["api_key_env"])

    def get_agent_cli_version(self, agent: str, model: str) -> Optional[str]:
        """Capture agent CLI version from Docker container.

        Args:
            agent: Agent name (codex, gemini, copilot)
            model: Model identifier

        Returns:
            Version string or None if capture fails
        """
        config = AGENT_CONFIGS.get(agent)
        if not config:
            return None

        runner_class = config["runner_class"]
        if runner_class is None:
            return None

        runner = runner_class(model=model)
        version_cmd = runner.get_version_command()
        image_name = config["docker_image"]

        try:
            result = subprocess.run(
                ["docker", "run", "--rm", image_name, "sh", "-c", version_cmd],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                if version and version != "unknown":
                    return version
        except Exception:
            pass

        return None

    def run_benchmark(
        self,
        agent: str,
        model: str,
        behaviors: Optional[list[str]] = None,
        timeout_seconds: int = 300,
        dry_run: bool = False,
        instruction_file: Optional[Path] = None,
    ) -> list[RunResult]:
        """Run benchmark for a specific agent/model combination.

        Args:
            agent: Agent name (codex, gemini, copilot)
            model: Model identifier
            behaviors: List of behaviors to run (default: all)
            timeout_seconds: Timeout per behavior
            dry_run: If True, simulate without running
            instruction_file: Optional agent instruction file to mount

        Returns:
            List of RunResult objects
        """
        config = AGENT_CONFIGS.get(agent)
        if not config:
            print(f"[FAIL] Unknown agent: {agent}")
            return []

        runner_class = config["runner_class"]
        if runner_class is None:
            print(f"[FAIL] Runner not implemented for {agent}")
            return []

        api_key = self.get_api_key(agent)
        if not api_key and not dry_run:
            # Copilot uses OAuth from Docker volume, not env var
            if agent == "copilot":
                api_key = "oauth-via-volume"
            else:
                print(f"[FAIL] {config['api_key_env']} not set")
                return []

        behaviors = behaviors or BEHAVIORS
        runner = runner_class(model=model, instruction_file=instruction_file)
        results = []

        print(f"\n{'='*60}")
        print(f"Benchmark: {agent} / {model}")
        print(f"Behaviors: {len(behaviors)}")
        print(f"{'='*60}\n")

        for i, behavior_id in enumerate(behaviors, 1):
            print(f"[{i}/{len(behaviors)}] {behavior_id}...", end=" ", flush=True)

            if dry_run:
                # Simulate result
                result = RunResult(
                    agent=agent,
                    model=model,
                    behavior_id=behavior_id,
                    score=85.0,
                    grade="A",
                    duration_ms=1000,
                    success=True,
                )
                print("(dry-run) [OK]")
            else:
                bhv_timeout = BEHAVIOR_TIMEOUTS.get(behavior_id, timeout_seconds)
                result = runner.run_behavior(
                    behavior_id=behavior_id,
                    api_key=api_key,
                    timeout_seconds=bhv_timeout,
                )
                if result.success and result.score is not None:
                    print(f"[OK] {result.score:.1f} ({result.grade})")
                elif result.success:
                    print(f"[OK] (no score)")
                else:
                    # Sanitize error for Windows console encoding
                    err = (result.error or "unknown").encode("ascii", "replace").decode()
                    print(f"[FAIL] {err}")

            results.append(result)

        return results

    def save_baseline(
        self,
        agent: str,
        model: str,
        results: list[RunResult],
        start_time: Optional[datetime] = None,
        agent_cli_version: Optional[str] = None,
        auto_upload: bool = False,
        enable_geval: bool = False,
        judge_model: str = "gpt-4o-mini",
        has_config: bool = False,
        config_hash: str = "",
        config_files: Optional[list[str]] = None,
        config_tag: str = "",
    ) -> Path:
        """Save benchmark results to baseline file using schema.

        Args:
            agent: Agent name
            model: Model identifier
            results: List of run results
            start_time: When benchmark started (optional)
            agent_cli_version: Version of agent CLI (optional)
            auto_upload: If True, upload to Supabase after saving (requires CI_UPLOAD_TOKEN)
            enable_geval: If True, use GEval LLM judge for scoring
            judge_model: Model to use for GEval (default: gpt-4o-mini)
            config_tag: Optional tag for E2E persona variant (e.g., "tea", "minimal")

        Returns:
            Path to saved baseline file
        """
        now = datetime.utcnow()
        date_str = now.strftime("%Y%m%d")
        if config_tag:
            baseline_id = f"{agent}_{model}_{config_tag}_{date_str}"
        else:
            baseline_id = f"{agent}_{model}_{date_str}"
        filename = f"{baseline_id}.json"
        if has_config:
            filepath = self.baselines_dir.parent / "e2e_results" / filename
            filepath.parent.mkdir(exist_ok=True)
        else:
            filepath = self.baselines_dir / filename

        # Build behavior spec lookup for GEval
        behavior_specs = {}
        if enable_geval and GEVAL_AVAILABLE and REFACTOR_STORM:
            for spec in REFACTOR_STORM.behaviors:
                behavior_specs[spec.behavior_id] = spec

        # Process results with optional GEval scoring
        geval_scores = {}
        if enable_geval and GEVAL_AVAILABLE:
            print("\n[INFO] Running GEval judge scoring...")
            for r in results:
                if r.success and r.bundle_data and r.behavior_id in behavior_specs:
                    try:
                        spec = behavior_specs[r.behavior_id]
                        outcome_score = (r.score or 5.0) / 10.0  # Normalize to 0-1
                        judge_result = score_with_judge(
                            behavior=spec,
                            bundle=r.bundle_data,
                            outcome_score=outcome_score,
                            model=judge_model,
                        )
                        # Store combined score (0-100 scale)
                        geval_scores[r.behavior_id] = judge_result.combined_score_10 * 10
                        print(f"  {r.behavior_id}: {judge_result.combined_score_10 * 10:.1f} (GEval: {judge_result.geval_score_10:.1f})")
                    except Exception as e:
                        print(f"  {r.behavior_id}: GEval failed - {e}")

        # Calculate aggregate stats
        # Use GEval scores if available, otherwise use outcome scores
        # Failed/timeout behaviors count as 0 (penalty, not excluded)
        successful = [r for r in results if r.success and r.score is not None]
        failed = [r for r in results if not r.success or r.score is None]

        scores_100 = []
        for r in results:
            if r.success and r.score is not None:
                if r.behavior_id in geval_scores:
                    scores_100.append(geval_scores[r.behavior_id])
                else:
                    scores_100.append(r.score * 10)  # Convert 1-10 to 0-100
            else:
                scores_100.append(0.0)  # Penalty: failed behaviors count as 0

        avg_score = sum(scores_100) / len(scores_100) if scores_100 else 0.0
        total_duration = sum(r.duration_ms for r in results)

        # Convert RunResult to BehaviorResult
        behavior_results = []
        for r in results:
            status = BehaviorStatus.PASSED if r.success else BehaviorStatus.FAILED
            if r.error and "timeout" in r.error.lower():
                status = BehaviorStatus.TIMEOUT
            elif r.error:
                status = BehaviorStatus.ERROR

            # Use GEval score if available, otherwise convert 1-10 to 0-100
            if r.behavior_id in geval_scores:
                score_100 = geval_scores[r.behavior_id]
            else:
                score_100 = r.score * 10 if r.score is not None else None

            behavior_results.append(BehaviorResult(
                behavior_id=r.behavior_id,
                behavior_name=r.behavior_id.replace("-", " ").title(),
                status=status,
                score=score_100,
                grade=Grade.from_score(score_100) if score_100 else None,
                duration_ms=r.duration_ms,
                tests_passed=r.test_passed,
                git_diff_lines=r.git_diff_lines,
                error_message=r.error,
                started_at=r.started_at or now,
                completed_at=r.completed_at or now,
            ))

        # Build the baseline result
        config = AGENT_CONFIGS.get(agent, {})
        baseline = BaselineResult(
            baseline_id=baseline_id,
            agent=agent,
            model=model,
            generated_at=now,
            started_at=start_time or now,
            completed_at=now,
            suite=SuiteInfo(
                name="refactor-storm",
                version=REFACTOR_STORM.version if REFACTOR_STORM is not None else "1.6.0",
                total_behaviors=len(BEHAVIORS),
                behaviors_run=len(results),
            ),
            environment=EnvironmentInfo(
                docker_image=config.get("docker_image", f"janus-bench-{agent}"),
                janus_labs_version="0.6.5",
                agent_cli_version=agent_cli_version,
                python_version="3.12",
                has_config=has_config,
                config_hash=config_hash or None,
                config_files=config_files or [],
            ),
            aggregate=AggregateStats(
                average_score=round(avg_score, 2),
                grade=Grade.from_score(avg_score),
                pass_rate=len(successful) / len(results) if results else 0.0,
                total_duration_ms=total_duration,
                behaviors_passed=len(successful),
                behaviors_failed=len(failed),
            ),
            behaviors=behavior_results,
        )

        # Save as JSON (explicit utf-8 for Windows compatibility)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(baseline.model_dump_json(indent=2))

        print(f"\n[OK] Baseline saved: {filepath}")
        print(f"     Score: {avg_score:.1f} ({Grade.from_score(avg_score).value})")
        print(f"     Pass rate: {len(successful)}/{len(results)}")

        # Auto-upload to Supabase if enabled
        if auto_upload:
            ci_token = os.environ.get("CI_UPLOAD_TOKEN")
            if ci_token:
                try:
                    result = upload_baseline(filepath, ci_token)
                    print(f"[OK] Uploaded to Supabase: {result.get('baseline_id', 'success')}")
                except Exception as e:
                    print(f"[WARN] Upload failed: {e}")
            else:
                print("[WARN] CI_UPLOAD_TOKEN not set, skipping upload")

        return filepath

    def load_vanilla_baseline(self, agent: str, model: str) -> Optional[dict]:
        """Load most recent vanilla baseline for comparison."""
        import glob

        pattern = str(self.baselines_dir / f"{agent}_{model}_*.json")
        matches = sorted(glob.glob(pattern), reverse=True)

        for match_path in matches:
            try:
                with open(match_path, "r", encoding="utf-8") as f:
                    data = json.loads(f.read())
            except (json.JSONDecodeError, OSError):
                continue

            if not data.get("environment", {}).get("has_config", False):
                return data

        return None

    def run_all(
        self,
        agents: Optional[list[str]] = None,
        dry_run: bool = False,
        rebuild: bool = False,
        auto_upload: bool = False,
        enable_geval: bool = False,
        judge_model: str = "gpt-4o-mini",
    ) -> dict[str, list[RunResult]]:
        """Run benchmarks for all configured agents.

        Args:
            agents: List of agents to run (default: all)
            dry_run: Simulate without running
            rebuild: Force rebuild images
            auto_upload: Upload to Supabase after saving
            enable_geval: If True, use GEval LLM judge for scoring
            judge_model: Model to use for GEval judge

        Returns:
            Dict mapping agent/model to results
        """
        agents = agents or list(AGENT_CONFIGS.keys())
        all_results = {}

        for agent in agents:
            config = AGENT_CONFIGS.get(agent)
            if not config or config["runner_class"] is None:
                print(f"[WARN] Skipping {agent} (runner not implemented)")
                continue

            # Build image
            if not dry_run:
                if not self.build_image(agent, force=rebuild):
                    continue

            # Run each model
            for model in config["models"]:
                key = f"{agent}/{model}"

                # Capture agent CLI version before running benchmarks
                cli_version = None
                if not dry_run:
                    cli_version = self.get_agent_cli_version(agent, model)
                    if cli_version:
                        print(f"[INFO] Agent CLI version: {cli_version}")

                results = self.run_benchmark(
                    agent=agent,
                    model=model,
                    dry_run=dry_run,
                )

                if results:
                    all_results[key] = results
                    if not dry_run:
                        self.save_baseline(
                            agent, model, results,
                            agent_cli_version=cli_version,
                            auto_upload=auto_upload,
                            enable_geval=enable_geval,
                            judge_model=judge_model,
                        )

        return all_results

    def run_e2e(
        self,
        agents: Optional[list[str]] = None,
        model_overrides: Optional[dict[str, str]] = None,
        dry_run: bool = False,
        rebuild: bool = False,
        enable_geval: bool = False,
        judge_model: str = "gpt-4o-mini",
        submit: bool = False,
        skip_compare: bool = False,
        persona: str = "dev",
    ) -> dict:
        """Run E2E configured benchmark with optional compare + submit."""
        from concurrent.futures import ThreadPoolExecutor, as_completed

        from .instructions.generator import (
            AGENT_INSTRUCTION_FILES,
            extract_benchmark_instructions,
            generate_all_instructions,
            get_instruction_hash,
        )
        from .report import generate_delta_report, print_delta_report, save_delta_report

        selected_agents = list(agents or E2E_DEFAULT_MODELS.keys())
        model_overrides = model_overrides or {}

        print(f"\n[E2E] Generating instruction files (persona: {persona})...")
        instruction_files = generate_all_instructions(persona=persona)
        instruction_content = extract_benchmark_instructions(persona)
        instruction_hash = get_instruction_hash(instruction_content)
        print(f"[E2E] Instruction hash: {instruction_hash}")
        for agent_name, path in instruction_files.items():
            print(f"  {agent_name}: {path}")

        runnable_agents: list[str] = []
        if dry_run:
            runnable_agents = selected_agents
        else:
            for agent_name in selected_agents:
                if self.build_image(agent_name, force=rebuild):
                    runnable_agents.append(agent_name)
                else:
                    print(f"[WARN] Skipping {agent_name} (build failed)")

        all_results: dict[str, list[RunResult]] = {}
        configured_baselines: dict[str, Path] = {}

        def run_single_agent(agent_name: str) -> tuple[str, list[RunResult], Optional[Path]]:
            model = model_overrides.get(agent_name, E2E_DEFAULT_MODELS.get(agent_name))
            if not model:
                return (agent_name, [], None)

            cli_version = None
            if not dry_run:
                cli_version = self.get_agent_cli_version(agent_name, model)

            results = self.run_benchmark(
                agent=agent_name,
                model=model,
                dry_run=dry_run,
                instruction_file=instruction_files.get(agent_name),
            )

            # Keep dry-run side-effect free (consistent with run_all / single-agent mode).
            if dry_run or not results:
                return (agent_name, results, None)

            config_file = AGENT_INSTRUCTION_FILES.get(agent_name, "")
            baseline_path = self.save_baseline(
                agent=agent_name,
                model=model,
                results=results,
                agent_cli_version=cli_version,
                enable_geval=enable_geval,
                judge_model=judge_model,
                has_config=True,
                config_hash=instruction_hash,
                config_files=[config_file] if config_file else [],
                config_tag=persona,
            )
            return (agent_name, results, baseline_path)

        print(f"\n[E2E] Running {len(runnable_agents)} agent(s)...")
        with ThreadPoolExecutor(max_workers=max(1, min(4, len(runnable_agents)))) as executor:
            futures = {
                executor.submit(run_single_agent, agent_name): agent_name
                for agent_name in runnable_agents
            }
            for future in as_completed(futures):
                agent_name = futures[future]
                try:
                    done_agent, results, baseline_path = future.result()
                    all_results[done_agent] = results
                    if baseline_path:
                        configured_baselines[done_agent] = baseline_path
                except Exception as e:
                    print(f"[FAIL] {agent_name} failed: {e}")

        report_data = None
        if not skip_compare and not dry_run and configured_baselines:
            print("\n[E2E] Loading vanilla baselines for comparison...")
            vanilla_baselines: dict[str, dict] = {}
            for agent_name in runnable_agents:
                model = model_overrides.get(agent_name, E2E_DEFAULT_MODELS.get(agent_name))
                if not model:
                    continue
                baseline = self.load_vanilla_baseline(agent_name, model)
                if baseline:
                    vanilla_baselines[agent_name] = baseline
                    print(f"  {agent_name}/{model}: found vanilla baseline")
                else:
                    print(f"  {agent_name}/{model}: no vanilla baseline found")

            if vanilla_baselines:
                report_data = generate_delta_report(
                    configured_baselines=configured_baselines,
                    vanilla_baselines=vanilla_baselines,
                    instruction_hash=instruction_hash,
                    instruction_content=instruction_content,
                )
                print_delta_report(report_data)

                report_dir = self.baselines_dir.parent / "e2e_results"
                report_dir.mkdir(exist_ok=True)
                report_path = report_dir / f"delta_report_{persona}_{datetime.utcnow().strftime('%Y%m%d')}.json"
                save_delta_report(report_data, report_path)

        if submit and not dry_run and configured_baselines:
            print("\n[E2E] Submitting to leaderboard...")
            ci_token = os.environ.get("CI_UPLOAD_TOKEN", "")
            if not ci_token:
                print("[WARN] CI_UPLOAD_TOKEN not set; skipping submission")
            else:
                for agent_name, baseline_path in configured_baselines.items():
                    try:
                        result = upload_baseline(baseline_path, ci_token)
                        baseline_id = result.get("baseline_id", "ok")
                        print(f"  {agent_name}: submitted ({baseline_id})")
                    except Exception as e:
                        print(f"  {agent_name}: submission failed - {e}")

        return {
            "agents": runnable_agents,
            "results": {a: len(r) for a, r in all_results.items()},
            "configured_baselines": {a: str(p) for a, p in configured_baselines.items()},
            "instruction_hash": instruction_hash,
            "report_generated": report_data is not None,
        }


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Janus Labs Baseline Benchmark Harness"
    )
    parser.add_argument(
        "--agent",
        choices=list(AGENT_CONFIGS.keys()),
        help="Agent to benchmark",
    )
    parser.add_argument(
        "--model",
        help="Model to use (agent-specific)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all agents with all models",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate without running containers",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Force rebuild Docker images",
    )
    parser.add_argument(
        "--behavior",
        action="append",
        help="Specific behavior(s) to run (can repeat)",
    )
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Upload baselines to Supabase after saving (requires CI_UPLOAD_TOKEN)",
    )
    parser.add_argument(
        "--enable-geval",
        action="store_true",
        help="Enable GEval LLM judge for granular scoring (adds API cost)",
    )
    parser.add_argument(
        "--judge-model",
        default="gpt-4o-mini",
        help="Model to use for GEval judge (default: gpt-4o-mini)",
    )
    parser.add_argument(
        "--e2e",
        action="store_true",
        help="E2E mode: run with BMAD instruction files, compare vs vanilla baselines",
    )
    parser.add_argument(
        "--e2e-models",
        nargs="+",
        help="Override E2E models (format: agent:model, e.g., claude:claude-opus-4-6)",
    )
    parser.add_argument(
        "--submit",
        action="store_true",
        help="Submit E2E results to leaderboard after run",
    )
    parser.add_argument(
        "--no-compare",
        action="store_true",
        help="Skip vanilla baseline comparison in E2E mode",
    )
    parser.add_argument(
        "--persona",
        choices=["dev", "tea", "minimal", "janus"],
        default="dev",
        help="Instruction persona variant for E2E mode (default: dev)",
    )

    args = parser.parse_args()

    harness = BenchmarkHarness()

    # Check Docker
    if not harness.check_docker():
        sys.exit(1)

    if args.e2e:
        model_overrides: dict[str, str] = {}
        if args.e2e_models:
            for spec in args.e2e_models:
                parts = spec.split(":", 1)
                if len(parts) == 2 and parts[0]:
                    model_overrides[parts[0]] = parts[1]

        agents_filter = [args.agent] if args.agent else None
        harness.run_e2e(
            agents=agents_filter,
            model_overrides=model_overrides,
            dry_run=args.dry_run,
            rebuild=args.rebuild,
            enable_geval=args.enable_geval,
            judge_model=args.judge_model,
            submit=args.submit,
            skip_compare=args.no_compare,
            persona=args.persona,
        )
    elif args.all:
        # Run all agents
        harness.run_all(
            dry_run=args.dry_run,
            rebuild=args.rebuild,
            auto_upload=args.upload,
            enable_geval=args.enable_geval,
            judge_model=args.judge_model,
        )
    elif args.agent:
        # Run specific agent
        config = AGENT_CONFIGS[args.agent]
        model = args.model or config["models"][0]

        if not args.dry_run:
            if not harness.build_image(args.agent, force=args.rebuild):
                sys.exit(1)

        # Capture agent CLI version before running benchmarks
        cli_version = None
        if not args.dry_run:
            cli_version = harness.get_agent_cli_version(args.agent, model)
            if cli_version:
                print(f"[INFO] Agent CLI version: {cli_version}")

        results = harness.run_benchmark(
            agent=args.agent,
            model=model,
            behaviors=args.behavior,
            dry_run=args.dry_run,
        )

        if results and not args.dry_run:
            harness.save_baseline(
                args.agent, model, results,
                agent_cli_version=cli_version,
                auto_upload=args.upload,
                enable_geval=args.enable_geval,
                judge_model=args.judge_model,
            )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
