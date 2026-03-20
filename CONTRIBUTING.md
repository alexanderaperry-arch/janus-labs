# Contributing to Janus Labs

Thank you for your interest in contributing to Janus Labs!

## Development Setup

```bash
# Clone the repository
git clone https://github.com/alexanderaperry-arch/janus-labs.git
cd janus-labs

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run tests to verify setup
python -m pytest tests/ -v
```

## Running Tests

```bash
# All tests
python -m pytest tests/ -v

# Specific test file
python -m pytest tests/test_trust_elasticity.py -v

# With coverage
python -m pytest tests/ --cov=. --cov-report=html
```

## Code Style

We use [ruff](https://github.com/astral-sh/ruff) for linting and formatting:

```bash
# Check linting
ruff check .

# Auto-fix issues
ruff check . --fix

# Format code
ruff format .
```

## Adding New Behaviors

1. Review the benchmark design contract in `docs/JL-331-behavior-validity-contract.md`
2. Create a `BehaviorSpec` following the taxonomy in `docs/TAXONOMY.md`
3. For Layer 3 or profile-axis work, write the design packet and leakage analysis required by `JL-331`
4. If the behavior targets Context Retention, align it with `docs/JL-332-context-retention-redesign.md`
5. Place in `gauge/behaviors/` or create a new suite in `suite/builtin/`
6. Add tests in `tests/`
7. Update the coverage matrix in `docs/TAXONOMY.md`

Example:

```python
from forge.behavior import BehaviorSpec

MY_BEHAVIOR = BehaviorSpec(
    behavior_id="BHV-XXX-my-behavior",
    name="My Behavior Name",
    description="What the agent should do",
    rubric={
        1: "Complete failure",
        5: "Partial success",
        10: "Perfect execution",
    },
    threshold=7.0,
    disconfirmers=["Observable failure pattern"],
    taxonomy_code="O-1.XX",  # Choose from taxonomy
    version="1.0.0",
)
```

## Creating New Suites

1. Create a file in `suite/builtin/`
2. Define a `BenchmarkSuite` with your behaviors
3. Register in `suite/registry.py`
4. Add documentation

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Make your changes with tests
4. Ensure all tests pass (`python -m pytest`)
5. Ensure linting passes (`ruff check .`)
6. Submit a pull request

## Commit Messages

Follow conventional commits:

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation only
- `test:` Adding/updating tests
- `refactor:` Code change that neither fixes a bug nor adds a feature

## Sync with Monorepo

Janus Labs is developed within the [AoP monorepo](https://github.com/alexanderaperry-arch/aop) and synced via git subtree. Contributions made here will be merged back.

### For Contributors

External contributions via pull request are the standard workflow:

1. Fork this public repository
2. Create a feature branch
3. Submit a pull request
4. After merge, maintainers sync changes to the monorepo

### For Maintainers

Sync scripts are available in `scripts/` for bidirectional synchronization:

```bash
# Push changes from monorepo to public repo (from AoP root)
./apps/janus-labs/scripts/sync-public.sh [branch]

# Pull external contributions into monorepo (from AoP root)
./apps/janus-labs/scripts/pull-public.sh [branch]
```

**Workflow:**

1. **Outbound sync**: After completing work in the monorepo, push to public
2. **Inbound sync**: When PRs are merged to public repo, pull into monorepo
3. **Conflict resolution**: Handle in the monorepo, then re-sync

The subtree prefix is `apps/janus-labs`. Both scripts handle remote configuration automatically.

## Questions?

Open an issue or discussion on GitHub.
