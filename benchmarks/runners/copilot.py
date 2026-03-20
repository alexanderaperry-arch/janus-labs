"""GitHub Copilot CLI runner for baseline benchmarks.

JL-180.2: GitHub Copilot CLI implementation.
"""

from pathlib import Path
from typing import Optional

from .base import BaseRunner


class CopilotRunner(BaseRunner):
    """Runner for GitHub Copilot CLI.

    Uses OAuth device-flow auth persisted in a Docker volume (copilot-auth).
    Pre-requisite: run `docker run -it -v copilot-auth:/root/.copilot janus-bench-copilot copilot login`
    """

    # Docker volume containing OAuth auth state from `copilot login`
    AUTH_VOLUME = "copilot-auth"

    def __init__(self, model: str = "gpt-5.2", instruction_file: Optional[Path] = None):
        """Initialize Copilot runner.

        Args:
            model: Model to use (default: gpt-5.2)
        """
        super().__init__(
            agent_name="Copilot",
            model=model,
            docker_image="janus-bench-copilot",
            api_key_env="GITHUB_TOKEN",
            instruction_file=instruction_file,
        )

    def get_version_command(self) -> str:
        """Get Copilot CLI version command."""
        return "copilot --version 2>/dev/null | head -1 || echo 'unknown'"

    def get_extra_docker_args(self) -> list[str]:
        """Mount copilot-auth plus any configured instruction volume."""
        return [
            "-v",
            f"{self.AUTH_VOLUME}:/root/.copilot",
            *super().get_extra_docker_args(),
        ]

    def get_agent_command(self, behavior_dir: str) -> list[str]:
        """Get Copilot CLI invocation command.

        Args:
            behavior_dir: Path to behavior directory inside container

        Returns:
            Command to run Copilot on the task
        """
        prompt = self.prompt_path.read_text(encoding="utf-8")

        # Standalone GitHub Copilot CLI with --yolo for full permissions
        # --model to specify the target model explicitly
        return [
            f"copilot -p '{prompt}' --yolo --model {self.model}",
        ]
