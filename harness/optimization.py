import os
import ast
from typing import Optional, Dict, Any
from pathlib import Path
import openai

class AgentOptimizer:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            print("Warning: OPENAI_API_KEY not set. Optimization will fail.")
        else:
            openai.api_key = self.api_key

    def analyze_result(self, agent_code: str, result: Dict[str, Any]) -> str:
        """
        Analyze the agent code and benchmark result to suggest improvements.
        """
        if not self.api_key:
            return "Error: OPENAI_API_KEY not set."

        prompt = f"""
You are an expert AI benchmark analyst.
Analyze the following agent code and its benchmark results.
Explain why it achieved these scores and identify specific areas for improvement.
Keep it under 200 words.

Agent Code:
```python
{agent_code}
```

Benchmark Result:
{result}
"""
        try:
            response = openai.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Error during analysis: {str(e)}"

    def generate_improvement_prompt(self, agent_code: str, analysis: str) -> str:
        """
        Generate a specific prompt for an AI coding assistant to fix the issues.
        """
        return f"""
You are an expert software engineer.
Given the following agent code and the requested improvements, rewrite the code to address the issues.
Return ONLY the full updated code, no markdown formatting.

Agent Code:
```python
{agent_code}
```

Analysis/Improvements Needed:
{analysis}
"""

    def apply_improvement(self, agent_path: Path, improvement_prompt: str) -> Dict[str, Any]:
        """
        Apply the improvement by calling the LLM and overwriting the file.
        """
        if not self.api_key:
            return {"success": False, "message": "OPENAI_API_KEY not set."}

        try:
            response = openai.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": improvement_prompt}],
                max_tokens=4000 # Increased for larger files
            )
            new_code = response.choices[0].message.content.strip()
            
            # Strip markdown code blocks if present
            if new_code.startswith("```python"):
                new_code = new_code[9:]
            elif new_code.startswith("```"):
                new_code = new_code[3:]
            
            if new_code.endswith("```"):
                new_code = new_code[:-3]
            
            new_code = new_code.strip()

            # Syntax Validation
            try:
                ast.parse(new_code)
            except SyntaxError as e:
                return {"success": False, "message": f"Generated code has syntax errors: {e}"}

            # Write to file
            with open(agent_path, "w", encoding="utf-8") as f:
                f.write(new_code)

            return {"success": True, "message": "Agent code updated successfully.", "updated_code": new_code}

        except Exception as e:
            return {"success": False, "message": f"Error applying improvement: {str(e)}"}
