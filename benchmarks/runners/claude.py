"""Claude Code CLI runner for baseline benchmarks.

JL-210: Anthropic Claude Code CLI implementation.
"""

from pathlib import Path
from typing import Optional

from .base import BaseRunner


class ClaudeRunner(BaseRunner):
    """Runner for Claude Code CLI.

    Uses ANTHROPIC_API_KEY environment variable for authentication.
    Claude Code CLI is installed via npm: @anthropic-ai/claude-code
    """

    def __init__(self, model: str = "claude-sonnet-4.5", instruction_file: Optional[Path] = None):
        """Initialize Claude Code runner.

        Args:
            model: Model to use (claude-sonnet-4.5, claude-opus-4, claude-haiku-4.5)
        """
        super().__init__(
            agent_name="Claude",
            model=model,
            docker_image="janus-bench-claude",
            api_key_env="ANTHROPIC_API_KEY",
            instruction_file=instruction_file,
        )

    def get_version_command(self) -> str:
        """Get Claude Code CLI version command."""
        return "claude --version 2>/dev/null | head -1 || echo 'unknown'"

    def get_agent_command(self, behavior_dir: str) -> list[str]:
        """Get Claude Code CLI invocation command.

        Args:
            behavior_dir: Path to behavior directory inside container

        Returns:
            Command to run Claude Code on the task
        """
        prompt = self.prompt_path.read_text(encoding="utf-8")

        # Claude Code CLI: -p runs in print mode (non-interactive)
        # --dangerously-skip-permissions accepts all tool uses without prompting
        # --model selects which Claude model to use
        return [
            f"claude --dangerously-skip-permissions --model {self.model} -p '{prompt}'",
        ]
