"""Codex CLI runner for baseline benchmarks.

JL-180.2: OpenAI Codex CLI implementation.
"""

from pathlib import Path
from typing import Optional

from .base import BaseRunner


class CodexRunner(BaseRunner):
    """Runner for OpenAI Codex CLI."""

    def __init__(self, model: str = "gpt-4o", instruction_file: Optional[Path] = None):
        """Initialize Codex runner.

        Args:
            model: Model to use (gpt-4o, gpt-4o-mini, etc.)
        """
        super().__init__(
            agent_name="Codex",
            model=model,
            docker_image="janus-bench-codex",
            api_key_env="OPENAI_API_KEY",
            instruction_file=instruction_file,
        )

    def get_version_command(self) -> str:
        """Get Codex CLI version command."""
        return "codex --version 2>/dev/null | head -1 || echo 'unknown'"

    def get_agent_command(self, behavior_dir: str) -> list[str]:
        """Get Codex CLI invocation command.

        Args:
            behavior_dir: Path to behavior directory inside container

        Returns:
            Command to run Codex on the task
        """
        prompt = self.prompt_path.read_text(encoding="utf-8")

        # Codex CLI v0.93.0 requires explicit login with API key
        # Then exec mode with workspace-write sandbox
        return [
            f"echo $OPENAI_API_KEY | codex login --with-api-key",
            f"echo '{prompt}' | codex exec -s workspace-write -",
        ]
