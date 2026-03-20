"""Gemini CLI runner for baseline benchmarks.

JL-180.2: Google Gemini CLI implementation.
"""

from pathlib import Path
from typing import Optional

from .base import BaseRunner


class GeminiRunner(BaseRunner):
    """Runner for Google Gemini CLI."""

    def __init__(self, model: str = "gemini-2.0-flash", instruction_file: Optional[Path] = None):
        """Initialize Gemini runner.

        Args:
            model: Model to use (gemini-2.0-flash, gemini-pro, etc.)
        """
        super().__init__(
            agent_name="Gemini",
            model=model,
            docker_image="janus-bench-gemini",
            api_key_env="GEMINI_API_KEY",
            instruction_file=instruction_file,
        )

    def get_version_command(self) -> str:
        """Get Gemini CLI version command."""
        return "gemini --version 2>/dev/null | head -1 || echo 'unknown'"

    def get_agent_command(self, behavior_dir: str) -> list[str]:
        """Get Gemini CLI invocation command.

        Args:
            behavior_dir: Path to behavior directory inside container

        Returns:
            Command to run Gemini on the task
        """
        prompt = self.prompt_path.read_text(encoding="utf-8")

        # Gemini CLI with -y for non-interactive mode
        # --model flag to specify model
        return [
            f"echo '{prompt}' | gemini -y --model {self.model} -",
        ]
