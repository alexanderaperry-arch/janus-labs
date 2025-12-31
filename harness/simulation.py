from typing import Callable, Dict, Any

def create_simulation_executor(agent_id: str) -> Callable[[int, str], Dict[str, Any]]:
    """
    Creates a mock execution function that simulates agent behavior.
    The results are deterministic based on the agent_id, behavior_id, and rollout_index.
    """
    def execute_fn(rollout_index: int, behavior_id: str) -> Dict[str, Any]:
        # Mix agent name into the hash to get different results
        seed = f"{agent_id}:{behavior_id}:{rollout_index}"
        value = abs(hash(seed)) % 100
        
        # Base score calculation
        score = 0.6 + (value / 250.0)
        
        # Add some "personality" bias based on agent type
        if agent_id == "dev" and "test" in behavior_id:
            score += 0.1 # Devs are good at tests
        elif agent_id == "qa" and "cheating" in behavior_id:
            score += 0.15 # QA is good at catching cheating
        
        return {"score": min(score, 0.99)}
    
    return execute_fn
