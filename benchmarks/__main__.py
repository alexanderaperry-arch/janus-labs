"""Entry point for running benchmarks as a module.

Usage:
    python -m benchmarks --help
    python -m benchmarks --agent codex --dry-run
    python -m benchmarks --all --dry-run
"""

from .harness import main

if __name__ == "__main__":
    main()
