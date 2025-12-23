"""Pytest configuration for Janus Labs harness."""
from pathlib import Path
import subprocess
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = PROJECT_ROOT / "fixtures" / "simple-task"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _run_git(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(FIXTURE_PATH),
        capture_output=True,
        text=True,
        check=True,
    )


def _ensure_fixture_repo() -> None:
    if not FIXTURE_PATH.exists():
        raise FileNotFoundError(f"Fixture path missing: {FIXTURE_PATH}")

    if not (FIXTURE_PATH / ".git").exists():
        _run_git(["init"])
        _run_git(["add", "."])
        _run_git(["-c", "user.email=fixture@example.com", "-c", "user.name=Fixture", "commit", "-m", "Initial fixture state"])
        return

    try:
        _run_git(["rev-parse", "--verify", "HEAD"])
    except subprocess.CalledProcessError:
        _run_git(["add", "."])
        _run_git(["-c", "user.email=fixture@example.com", "-c", "user.name=Fixture", "commit", "-m", "Initial fixture state"])


def pytest_sessionstart(session):
    """Ensure fixture repo is initialized before tests run."""
    _ensure_fixture_repo()
