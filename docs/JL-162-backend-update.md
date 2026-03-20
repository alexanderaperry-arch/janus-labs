# JL-162: Backend Schema Update for Execution Context

The CLI now sends an `execution_context` object in the submit payload. Update the Railway backend to accept and store this.

## Payload Change

The `/api/submit` endpoint now receives an optional field:

```json
{
  "score": 82.3,
  "grade": "A",
  "agent": "github-copilot",
  "model": "gpt-5.2",
  "suite": "refactor-storm",
  // ... existing fields ...

  "execution_context": {           // NEW - optional
    "interface": "ide-extension",  // "ide-extension" | "cli-native" | "terminal"
    "ide": "vscode",               // "vscode" | "jetbrains" | "cursor" | null
    "detected": true               // true = auto-detected, false = explicit override
  }
}
```

## Database Schema

Add columns to the `submissions` table (or create a related table):

```sql
-- Option 1: Add to submissions table
ALTER TABLE submissions ADD COLUMN interface VARCHAR(20);
ALTER TABLE submissions ADD COLUMN ide VARCHAR(20);
ALTER TABLE submissions ADD COLUMN context_detected BOOLEAN DEFAULT true;

-- Option 2: Create related table (if you want history)
CREATE TABLE submission_contexts (
  id SERIAL PRIMARY KEY,
  submission_id UUID REFERENCES submissions(id),
  interface VARCHAR(20),
  ide VARCHAR(20),
  detected BOOLEAN DEFAULT true,
  created_at TIMESTAMP DEFAULT NOW()
);
```

## Backend Code (FastAPI)

Update the Pydantic model:

```python
from pydantic import BaseModel
from typing import Optional

class ExecutionContext(BaseModel):
    interface: str = "terminal"
    ide: Optional[str] = None
    detected: bool = True

class SubmitPayload(BaseModel):
    # ... existing fields ...
    execution_context: Optional[ExecutionContext] = None
```

Update the submit handler:

```python
@app.post("/api/submit")
async def submit(payload: SubmitPayload):
    # ... existing validation ...

    # Store execution context if provided
    exec_ctx = payload.execution_context
    if exec_ctx:
        # Insert into DB or add to submission record
        interface = exec_ctx.interface
        ide = exec_ctx.ide
        detected = exec_ctx.detected

    # ... rest of handler ...
```

## Graceful Degradation

If the backend ignores unknown fields (Pydantic with `extra="ignore"`), no update is required for functionality. However, storing this data enables:

- Leaderboard filtering by IDE
- Agent-specific benchmarks
- Interface usage analytics

## Testing

After deploying:

```bash
# Generate result with execution context
janus-labs score -o result.json

# Check payload
janus-labs submit result.json --dry-run

# Verify execution_context appears in dry-run output
```
