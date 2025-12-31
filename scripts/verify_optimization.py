import requests
import json
import sys
import time

BASE_URL = "http://127.0.0.1:8000"
AGENT_ID = "test_code"

def test_analyze():
    print(f"Testing /api/analyze for {AGENT_ID}...")
    payload = {
        "agent_id": AGENT_ID,
        "suite_id": "test-suite",
        "result": {
            "headline_score": 0.5,
            "behavior_scores": [
                {"name": "Accuracy", "score": 0.5, "passed": False}
            ]
        }
    }
    try:
        res = requests.post(f"{BASE_URL}/api/analyze", json=payload)
        res.raise_for_status()
        data = res.json()
        print("Analysis Result:", json.dumps(data, indent=2))
        return data["analysis"]
    except Exception as e:
        print(f"Analyze failed: {e}")
        if hasattr(e, 'response') and e.response:
            print(e.response.text)
        sys.exit(1)

def test_generate_prompt(analysis):
    print(f"\nTesting /api/optimize/prompt...")
    payload = {
        "agent_id": AGENT_ID,
        "analysis": analysis
    }
    try:
        res = requests.post(f"{BASE_URL}/api/optimize/prompt", json=payload)
        res.raise_for_status()
        data = res.json()
        print("Generated Prompt:", data["prompt"])
        return data["prompt"]
    except Exception as e:
        print(f"Generate Prompt failed: {e}")
        sys.exit(1)

def test_apply_fix(prompt):
    print(f"\nTesting /api/optimize/apply...")
    payload = {
        "agent_id": AGENT_ID,
        "prompt": prompt
    }
    try:
        res = requests.post(f"{BASE_URL}/api/optimize/apply", json=payload)
        res.raise_for_status()
        data = res.json()
        print("Apply Result:", json.dumps(data, indent=2))
        return data["success"]
    except Exception as e:
        print(f"Apply Fix failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Wait for server to start
    print("Waiting for server...")
    for _ in range(5):
        try:
            requests.get(f"{BASE_URL}/")
            break
        except:
            time.sleep(1)
    
    analysis = test_analyze()
    prompt = test_generate_prompt(analysis)
    success = test_apply_fix(prompt)
    
    if success:
        print("\n✅ Optimization Loop Verified Successfully!")
    else:
        print("\n❌ Optimization Loop Failed.")
