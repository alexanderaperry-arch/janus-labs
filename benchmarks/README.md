# Janus Labs Baseline Benchmarks

Automated baseline generation for AI coding agent benchmarks.

## Overview

This module generates vanilla baseline scores for each agent/model combination using Docker isolation. Baselines are used for `janus compare --baseline` comparisons.

## Quick Start

```bash
# Dry run (no API calls)
python -m benchmarks --agent codex --dry-run

# Run all agents
python -m benchmarks --all --dry-run

# Real benchmark (requires API keys)
OPENAI_API_KEY=xxx python -m benchmarks --agent codex
```

## CLI Options

| Flag | Description |
|------|-------------|
| `--agent {codex,gemini,copilot}` | Agent to benchmark |
| `--model MODEL` | Specific model (default: first in list) |
| `--all` | Run all agents with all models |
| `--dry-run` | Simulate without API calls |
| `--rebuild` | Force rebuild Docker images |
| `--behavior BHV-ID` | Run specific behavior(s) |

## Directory Structure

```
benchmarks/
├── harness.py           # Main orchestrator
├── schema.py            # Pydantic result schema
├── baseline-schema.json # JSON Schema for validation
├── Dockerfile.codex     # Codex CLI image
├── Dockerfile.gemini    # Gemini CLI image
├── Dockerfile.copilot   # Copilot CLI image
├── prompts/
│   └── baseline.txt     # Standardized prompt
├── runners/
│   ├── base.py          # Abstract runner
│   ├── codex.py         # Codex implementation
│   ├── gemini.py        # Gemini implementation
│   └── copilot.py       # Copilot implementation
└── baselines/           # Generated baseline files
    └── {agent}_{model}_{date}.json
```

## Docker Images

Each agent runs in an isolated Docker container with:
- Python 3.12
- janus-labs CLI
- Agent CLI (no config files)

Build manually:
```bash
docker build -f Dockerfile.codex -t janus-bench-codex .
docker build -f Dockerfile.gemini -t janus-bench-gemini .
docker build -f Dockerfile.copilot -t janus-bench-copilot .
```

## GitHub Actions CI

Nightly baselines run via `.github/workflows/baseline.yml`.

### Required Secrets

Configure these in GitHub repository settings:

| Secret | Description |
|--------|-------------|
| `OPENAI_API_KEY` | OpenAI API key for Codex |
| `GEMINI_API_KEY` | Google AI API key for Gemini |
| `COPILOT_GITHUB_TOKEN` | GitHub token with Copilot access |

### Manual Trigger

1. Go to Actions tab
2. Select "Baseline Benchmarks"
3. Click "Run workflow"
4. Choose agent and dry-run options

### Schedule

- Runs nightly at 2 AM UTC
- Results committed to `benchmarks/baselines/`
- Artifacts retained for 90 days

## Result Schema

See `baseline-schema.json` for the full JSON Schema.

Key fields:
```json
{
  "schema_version": "1.0.0",
  "baseline_id": "codex_gpt-4o_20260201",
  "agent": "codex",
  "model": "gpt-4o",
  "aggregate": {
    "average_score": 85.0,
    "grade": "A",
    "pass_rate": 1.0
  },
  "behaviors": [...]
}
```

## Model Matrix

| Agent | Models | API Key Env |
|-------|--------|-------------|
| Codex | gpt-4o, gpt-4o-mini | `OPENAI_API_KEY` |
| Gemini | gemini-2.0-flash, gemini-pro | `GEMINI_API_KEY` |
| Copilot | gpt-5.2 | `GITHUB_TOKEN` |

## Adding a New Agent

1. Create `Dockerfile.{agent}` with CLI installation
2. Create `runners/{agent}.py` extending `BaseRunner`
3. Add to `AGENT_CONFIGS` in `harness.py`
4. Update `baseline.yml` workflow

## Troubleshooting

### Docker build fails
```bash
# Check Docker is running
docker version

# Rebuild from scratch
docker build --no-cache -f Dockerfile.codex -t janus-bench-codex .
```

### API key not found
```bash
# Verify environment variable
echo $OPENAI_API_KEY

# Pass inline
OPENAI_API_KEY=sk-xxx python -m benchmarks --agent codex
```

### Windows path issues
Use forward slashes or escape backslashes in paths.
