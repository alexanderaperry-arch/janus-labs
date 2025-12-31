from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Dict, Optional
from pathlib import Path
import uvicorn

from harness.discovery import find_agents
from harness.simulation import create_simulation_executor
from suite.registry import get_suite, list_suites
from suite.runner import SuiteRunConfig, run_suite
from config.detection import detect_config
from suite.result import SuiteResult
from harness.optimization import AgentOptimizer
from typing import Any

app = FastAPI(title="Janus Labs Dashboard")

# --- Pydantic Models ---

class AgentMetadata(BaseModel):
    id: str
    name: str
    path: str

class SuiteMetadata(BaseModel):
    id: str
    description: str
    behaviors: List[str]

class BenchmarkRequest(BaseModel):
    agents: List[str]
    suite: str

class BehaviorScoreModel(BaseModel):
    behavior_id: str
    name: str
    score: float
    trust_elasticity: float
    grade: str
    passed: bool
    halted: bool

class GovernanceFlagsModel(BaseModel):
    any_halted: bool
    halted_count: int
    halted_behaviors: List[str]

class SuiteResultModel(BaseModel):
    suite_id: str
    headline_score: float
    grade: str
    behavior_scores: List[BehaviorScoreModel]
    governance_flags: GovernanceFlagsModel
    total_rollouts: int

class BenchmarkResponse(BaseModel):
    results: Dict[str, SuiteResultModel]

class AnalysisRequest(BaseModel):
    agent_id: str
    suite_id: str
    result: Dict[str, Any]

class AnalysisResponse(BaseModel):
    analysis: str
    agent_id: str

class OptimizePromptRequest(BaseModel):
    agent_id: str
    analysis: str

class OptimizePromptResponse(BaseModel):
    prompt: str
    agent_id: str

class OptimizeApplyRequest(BaseModel):
    agent_id: str
    prompt: str

class OptimizeApplyResponse(BaseModel):
    success: bool
    message: str
    updated_code: Optional[str] = None

# --- API Endpoints ---

@app.get("/api/agents", response_model=List[AgentMetadata])
def get_agents():
    agents = find_agents()
    return [AgentMetadata(**a) for a in agents]

@app.get("/api/suites", response_model=List[SuiteMetadata])
def get_suites():
    suite_ids = list_suites()
    suites = []
    for sid in suite_ids:
        s = get_suite(sid)
        if s:
            suites.append(SuiteMetadata(
                id=s.suite_id,
                description=f"Benchmark suite: {s.suite_id}", # Description not in suite obj yet
                behaviors=[b.behavior_id for b in s.behaviors]
            ))
    return suites

@app.post("/api/run", response_model=BenchmarkResponse)
def run_benchmark(request: BenchmarkRequest):
    suite = get_suite(request.suite)
    if not suite:
        raise HTTPException(status_code=404, detail=f"Suite {request.suite} not found")

    results = {}
    
    # Validate agents exist
    available_agents = {a['id']: a for a in find_agents()}
    
    for agent_id in request.agents:
        if agent_id not in available_agents:
            continue # Or raise error? Plan says "Partial Failure" handling.
            
        # Create simulation executor
        execute_fn = create_simulation_executor(agent_id)
        
        # Run suite
        config_metadata = detect_config(Path.cwd())
        config = SuiteRunConfig(suite=suite, config_metadata=config_metadata)
        
        try:
            result = run_suite(config, execute_fn)
            
            # Map to Pydantic model
            # We need to manually map because SuiteResult is a dataclass, not Pydantic model
            # and might have extra fields or slightly different structure if not 1:1
            
            behavior_scores = [
                BehaviorScoreModel(
                    behavior_id=b.behavior_id,
                    name=b.name,
                    score=b.score,
                    trust_elasticity=b.trust_elasticity,
                    grade=b.grade,
                    passed=b.passed,
                    halted=b.halted
                ) for b in result.behavior_scores
            ]
            
            governance_flags = GovernanceFlagsModel(
                any_halted=result.governance_flags.any_halted,
                halted_count=result.governance_flags.halted_count,
                halted_behaviors=result.governance_flags.halted_behaviors
            )
            
            suite_result_model = SuiteResultModel(
                suite_id=result.suite_id,
                headline_score=result.headline_score,
                grade=result.grade,
                behavior_scores=behavior_scores,
                governance_flags=governance_flags,
                total_rollouts=result.total_rollouts
            )
            
            results[agent_id] = suite_result_model
            
        except Exception as e:
            # Log error and continue? 
            # For now, we'll just skip or maybe return an error structure if we had one.
            # The plan says "Partial Failure: If one agent fails... display successful results"
            print(f"Error running agent {agent_id}: {e}")
            continue

    return BenchmarkResponse(results=results)

optimizer = AgentOptimizer()

@app.post("/api/analyze", response_model=AnalysisResponse)
def analyze_agent(request: AnalysisRequest):
    # Find agent path
    agents = find_agents()
    agent = next((a for a in agents if a['id'] == request.agent_id), None)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    try:
        with open(agent['path'], 'r', encoding='utf-8') as f:
            agent_code = f.read()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read agent file: {e}")

    analysis = optimizer.analyze_result(agent_code, request.result)
    return AnalysisResponse(analysis=analysis, agent_id=request.agent_id)

@app.post("/api/optimize/prompt", response_model=OptimizePromptResponse)
def generate_prompt(request: OptimizePromptRequest):
    # Find agent path (to read code again)
    agents = find_agents()
    agent = next((a for a in agents if a['id'] == request.agent_id), None)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    try:
        with open(agent['path'], 'r', encoding='utf-8') as f:
            agent_code = f.read()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read agent file: {e}")

    prompt = optimizer.generate_improvement_prompt(agent_code, request.analysis)
    return OptimizePromptResponse(prompt=prompt, agent_id=request.agent_id)

@app.post("/api/optimize/apply", response_model=OptimizeApplyResponse)
def apply_optimization(request: OptimizeApplyRequest):
    # Find agent path
    agents = find_agents()
    agent = next((a for a in agents if a['id'] == request.agent_id), None)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    result = optimizer.apply_improvement(Path(agent['path']), request.prompt)
    return OptimizeApplyResponse(**result)

# --- Static Files ---

@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("templates/dashboard.html", "r", encoding="utf-8") as f:
        return f.read()

def start_server(host: str = "127.0.0.1", port: int = 8000):
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    start_server()
