"""Upload baselines to Janus Labs API.

JL-180.6: Baseline storage integration.
"""

import json
import os
from pathlib import Path
from typing import Optional

import httpx

# Load .env file if present
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass  # dotenv not installed, rely on environment variables

# API configuration
API_BASE_URL = os.getenv(
    "JANUS_LABS_API_URL",
    "https://fulfilling-courtesy-production-9c2c.up.railway.app"
)


def transform_baseline_for_api(data: dict) -> dict:
    """Transform nested baseline file format to flat API format.

    The baseline files use nested structure (suite, environment, aggregate),
    but the API expects a flat structure with specific field names.
    """
    # Extract generated_date from generated_at datetime
    generated_at = data.get("generated_at", "")
    generated_date = generated_at.split("T")[0] if generated_at else None

    # Build flat structure for API
    api_data = {
        "baseline_id": data.get("baseline_id"),
        "agent": data.get("agent"),
        "model": data.get("model"),
        "generated_date": generated_date,
        "schema_version": data.get("schema_version", "1.0.0"),
        "started_at": data.get("started_at"),
        "completed_at": data.get("completed_at"),
    }

    # Flatten suite info
    suite = data.get("suite", {})
    api_data["suite"] = suite.get("name", "refactor-storm")
    api_data["suite_version"] = suite.get("version", "1.0.0")

    # Flatten environment info
    env = data.get("environment", {})
    api_data["docker_image"] = env.get("docker_image", "")
    api_data["janus_labs_version"] = env.get("janus_labs_version", "")
    api_data["agent_cli_version"] = env.get("agent_cli_version")
    api_data["python_version"] = env.get("python_version", "3.12")

    # Flatten aggregate stats
    agg = data.get("aggregate", {})
    api_data["average_score"] = agg.get("average_score", 0.0)
    api_data["grade"] = agg.get("grade", "F")
    api_data["pass_rate"] = agg.get("pass_rate", 0.0)
    api_data["total_duration_ms"] = agg.get("total_duration_ms", 0)
    api_data["behaviors_passed"] = agg.get("behaviors_passed", 0)
    api_data["behaviors_failed"] = agg.get("behaviors_failed", 0)

    # Transform behaviors (remove fields the API doesn't expect)
    behaviors = data.get("behaviors", [])
    api_behaviors = []
    for b in behaviors:
        api_behaviors.append({
            "behavior_id": b.get("behavior_id"),
            "behavior_name": b.get("behavior_name"),
            "status": b.get("status"),
            "score": b.get("score"),
            "grade": b.get("grade"),
            "duration_ms": b.get("duration_ms", 0),
            "tests_passed": b.get("tests_passed"),
            "git_diff_lines": b.get("git_diff_lines", 0),
            "error_message": b.get("error_message"),
        })
    api_data["behaviors"] = api_behaviors

    return api_data


def upload_baseline(
    baseline_path: Path,
    ci_token: Optional[str] = None,
    ci_run_id: Optional[str] = None,
    ci_commit_sha: Optional[str] = None,
) -> dict:
    """Upload a baseline file to the Janus Labs API.

    Args:
        baseline_path: Path to baseline JSON file
        ci_token: CI authentication token (from CI_UPLOAD_TOKEN env)
        ci_run_id: GitHub Actions run ID
        ci_commit_sha: Git commit SHA

    Returns:
        API response as dict

    Raises:
        httpx.HTTPStatusError: If upload fails
    """
    ci_token = ci_token or os.getenv("CI_UPLOAD_TOKEN")
    if not ci_token:
        raise ValueError("CI_UPLOAD_TOKEN not set")

    # Read baseline file
    with open(baseline_path) as f:
        baseline_data = json.load(f)

    # Transform to API format
    api_data = transform_baseline_for_api(baseline_data)

    # Add CI metadata
    if ci_run_id:
        api_data["ci_run_id"] = ci_run_id
    if ci_commit_sha:
        api_data["ci_commit_sha"] = ci_commit_sha

    # Upload to API
    response = httpx.post(
        f"{API_BASE_URL}/baselines/",
        json=api_data,
        headers={"X-CI-Token": ci_token},
        timeout=30,
    )
    response.raise_for_status()

    return response.json()


def upload_all_baselines(
    baselines_dir: Optional[Path] = None,
    ci_token: Optional[str] = None,
) -> list[dict]:
    """Upload all baseline files in a directory.

    Args:
        baselines_dir: Directory containing baseline JSON files
        ci_token: CI authentication token

    Returns:
        List of API responses
    """
    baselines_dir = baselines_dir or Path(__file__).parent / "baselines"

    results = []
    for baseline_file in baselines_dir.glob("*.json"):
        try:
            result = upload_baseline(baseline_file, ci_token)
            print(f"[OK] Uploaded {baseline_file.name}")
            results.append({"file": baseline_file.name, "status": "success", "data": result})
        except Exception as e:
            print(f"[FAIL] Failed to upload {baseline_file.name}: {e}")
            results.append({"file": baseline_file.name, "status": "error", "error": str(e)})

    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Upload baselines to Janus Labs API")
    parser.add_argument("--file", type=Path, help="Single baseline file to upload")
    parser.add_argument("--dir", type=Path, help="Directory of baselines to upload")
    parser.add_argument("--token", help="CI upload token (or set CI_UPLOAD_TOKEN)")

    args = parser.parse_args()

    if args.file:
        result = upload_baseline(args.file, args.token)
        print(json.dumps(result, indent=2))
    elif args.dir:
        results = upload_all_baselines(args.dir, args.token)
        print(json.dumps(results, indent=2))
    else:
        # Default: upload all from baselines/
        results = upload_all_baselines(ci_token=args.token)
        print(f"\nUploaded {len([r for r in results if r['status'] == 'success'])} baselines")
