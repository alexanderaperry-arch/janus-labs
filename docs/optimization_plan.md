# Plan: AI-Driven Agent Optimization Loop

## 1. Overview
This plan outlines the implementation of an AI-powered feedback loop within the Janus Labs dashboard. The goal is to analyze benchmark results, suggest improvements, and automatically apply them to the agent's code.

## 2. Architecture Changes

### 2.1 New Module: `harness/optimization.py`
A new module responsible for interacting with the LLM (OpenAI/Anthropic) to perform analysis and code generation.

**Key Classes/Functions:**
*   `AgentOptimizer`: Manages the optimization lifecycle.
*   `analyze_result(agent_code: str, result: dict) -> str`:
    *   Input: Agent source code and the benchmark result (scores, failures).
    *   Output: A concise (<200 words) summary of *why* the agent failed and what to improve.
*   `generate_improvement_prompt(agent_code: str, analysis: str) -> str`:
    *   Input: Agent source code and the analysis.
    *   Output: A specific prompt for an AI coding assistant to fix the issues.
*   `apply_improvement(agent_path: str, improvement_prompt: str) -> str`:
    *   Input: Path to the agent file and the improvement prompt.
    *   Action: Sends the file + prompt to the LLM, receives the updated code, and overwrites the file.
    *   Output: The new code or a success message.

### 2.2 Backend Updates: `server.py`
New API endpoints to expose the optimization functionality to the frontend.

**New Endpoints:**
*   `POST /api/analyze`:
    *   Body: `{ agent_id: str, suite_id: str, result: dict }`
    *   Returns: `{ analysis: str }`
*   `POST /api/optimize/prompt`:
    *   Body: `{ agent_id: str, analysis: str }`
    *   Returns: `{ prompt: str }`
*   `POST /api/optimize/apply`:
    *   Body: `{ agent_id: str, prompt: str }`
    *   Returns: `{ success: bool, message: str }`

### 2.3 CLI Updates: `cli/main.py`
*   Add `--analyze` flag to `janus run` command.
*   If set, perform the AI analysis after the run and include it in the output JSON/HTML.

### 2.4 Frontend Updates: `templates/dashboard.html`
UI enhancements to support the new workflow.

**Changes:**
*   **Result Card Expansion**: Add a chevron/toggle to expand the result card.
*   **Analysis Section**:
    *   "Analyze Results" button (triggers `/api/analyze`).
    *   Display area for the AI summary.
*   **Optimization Section**:
    *   "Draft Improvement Prompt" button (triggers `/api/optimize/prompt`).
    *   Textarea to show/edit the generated prompt.
    *   "Run Improvement" button (triggers `/api/optimize/apply`).
    *   Loading states for all async actions.

## 3. Implementation Details

### 3.1 LLM Integration
*   We will use `openai` (or `deepeval`'s client if suitable) for the LLM interactions.
*   Requires `OPENAI_API_KEY` environment variable.
*   **Model**: GPT-4o or similar high-capability model for code editing.

### 3.2 Prompts
*   **Analysis Prompt**: "You are an expert AI benchmark analyst. Analyze the following agent code and its benchmark results. Explain why it achieved these scores and identify specific areas for improvement. Keep it under 200 words."
*   **Improvement Prompt**: "You are an expert software engineer. Given the following agent code and the requested improvements, rewrite the code to address the issues. Return ONLY the full updated code, no markdown formatting."

## 4. Execution Steps
1.  **Install Dependencies**: Ensure `openai` is installed.
2.  **Create `harness/optimization.py`**: Implement the LLM logic.
3.  **Update `server.py`**: Add the new routes.
4.  **Update `dashboard.html`**: Implement the UI.
5.  **Verify**: Run the server and test the flow with a dummy agent.

## 5. Risks & Mitigations
*   **LLM Cost/Latency**: Analysis and generation can be slow. UI must have clear loading states.
*   **Code Corruption**: The "Apply" step might return invalid code. We should ideally run a syntax check before saving (using `ast.parse` in Python).
*   **Context Window**: Large agent files might exceed token limits. We'll assume single-file agents for now as per the current architecture.

## 6. Functional Specification

### 6.1 User Stories

#### Story 1: Result Analysis
**As a** Benchmark User,
**I want to** see an AI-generated analysis of my agent's performance,
**So that** I can quickly understand the root causes of failures without digging into logs.

#### Story 2: Improvement Prompt Generation
**As a** Prompt Engineer,
**I want to** generate a specific, actionable prompt for an AI coding assistant,
**So that** I can fix the identified issues without manually crafting the context.

#### Story 3: Automated Code Application
**As a** Developer,
**I want to** automatically apply the suggested improvements to the agent's source file,
**So that** I can iterate on the benchmark loop rapidly.

### 6.2 Acceptance Criteria

**AC1: Analysis Workflow**
*   [ ] The dashboard result card has an "Expand" chevron.
*   [ ] Clicking "Analyze Results" triggers a backend call to `/api/analyze`.
*   [ ] The UI displays a loading spinner during the API call.
*   [ ] The returned analysis is displayed in a dedicated section.
*   [ ] The analysis is strictly under 200 words.

**AC2: Prompt Generation**
*   [ ] A "Draft Improvement Prompt" button is available after analysis.
*   [ ] Clicking it triggers `/api/optimize/prompt`.
*   [ ] The generated prompt is displayed in an editable text area.
*   [ ] The prompt explicitly references the failed behaviors and the agent's current code structure.

**AC3: Code Application**
*   [ ] A "Run Improvement" button is available next to the prompt text area.
*   [ ] Clicking it triggers `/api/optimize/apply` with the (potentially edited) prompt.
*   [ ] The backend validates the generated code for Python syntax errors before saving.
*   [ ] If syntax validation fails, the file is NOT overwritten, and an error is returned.
*   [ ] On success, the UI displays a "Code Updated" toast notification.

### 6.3 Edge Cases & Error Handling

| Scenario | Expected Behavior |
| :--- | :--- |
| **LLM API Failure** | Backend returns 502/504. UI displays "Analysis Failed: [Error Message]" in red. |
| **Syntax Error in Generated Code** | Backend catches `SyntaxError` during validation. Returns 400 Bad Request with "Generated code invalid". File remains unchanged. |
| **Agent File Not Found** | Backend returns 404. UI displays "Agent file missing". |
| **Empty Analysis** | If LLM returns empty string, UI displays "No analysis available". |
| **Concurrent Edits** | If file changes on disk during analysis, the overwrite might clobber changes. *Mitigation: Accept risk for MVP, add file hash check later.* |

### 6.4 Business Logic Alignment
*   **Goal:** Reduce "Time to Fix" for agents.
*   **Constraint:** Must not break the agent file (Syntax Check is critical).
*   **Constraint:** Must be cost-effective (Limit analysis to 200 words to save tokens).

## 7. Data Requirements

### 7.1 API Schema (Pydantic Models)
These models will be defined in `server.py` to validate API requests and responses.

```python
class AnalysisRequest(BaseModel):
    agent_id: str
    suite_id: str
    result: Dict  # Full JSON result from the benchmark run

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
```

### 7.2 Internal Data Structures
These structures will be used within `harness/optimization.py`.

```python
@dataclass
class OptimizationContext:
    """Holds context for a single optimization session."""
    agent_path: Path
    original_code: str
    benchmark_result: Dict
    analysis: Optional[str] = None
    improvement_prompt: Optional[str] = None
```

### 7.3 Validation Rules
*   **Agent ID**: Must correspond to a valid file path in the `agents/` or configured directory.
*   **Analysis Length**: Enforced by LLM prompt, but API should handle large strings gracefully.
*   **Generated Code**: Must pass `ast.parse(code)` without raising `SyntaxError`.

### 7.4 State Management
*   **Frontend State**:
    *   `isAnalyzing`: boolean
    *   `analysisResult`: string | null
    *   `generatedPrompt`: string | null
    *   `isApplying`: boolean
*   **Backend State**: Stateless. Each request contains all necessary context.

## 8. Component Specification (UI/UX)

### 8.1 Design System (Shadcn-inspired)
Since the dashboard uses Alpine.js and Tailwind, we will replicate Shadcn UI patterns using utility classes.

*   **Colors:** Use `bg-card`, `text-card-foreground`, `border-border` variables defined in CSS.
*   **Typography:** `font-sans`, `text-sm`, `font-medium`.
*   **Radius:** `rounded-md` or `rounded-xl`.

### 8.2 Component Hierarchy

#### Organism: `OptimizationPanel`
*   **Scope:** A collapsible section within the `ResultCard`.
*   **Alpine Component:** `x-data="optimizationPanel(agentId, suiteId, result)"`
*   **Responsibility:** Orchestrates the full optimization flow.

#### Molecules
1.  **`AnalysisDisplay`**
    *   **Visuals:** A gray/muted box (`bg-muted/50`) with markdown-rendered text.
    *   **State:** Shows skeleton loader when `isAnalyzing`.
2.  **`PromptEditor`**
    *   **Visuals:** A `textarea` with `w-full`, `min-h-[150px]`, `p-4`, `font-mono`, `text-sm`, `bg-background`, `border`, `border-input`.
    *   **Interactions:** Two-way binding to `generatedPrompt`.
3.  **`StatusBanner`**
    *   **Visuals:** Toast-like inline notification for success/error messages.
    *   **Variants:** Success (Green/`text-success`), Error (Red/`text-destructive`).

#### Atoms
*   **`Button`**:
    *   **`btn-primary`**: `bg-primary text-primary-foreground hover:bg-primary/90 inline-flex items-center justify-center rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 h-10 px-4 py-2`
    *   **`btn-secondary`**: `bg-secondary text-secondary-foreground hover:bg-secondary/80 h-10 px-4 py-2 rounded-md text-sm font-medium`
    *   **`btn-ghost`**: `hover:bg-accent hover:text-accent-foreground h-10 px-4 py-2 rounded-md text-sm font-medium`
*   **`Spinner`**: SVG animation for loading states.

### 8.3 State Management (Alpine.js)

The `optimizationPanel` data object will manage the following state machine:

```javascript
{
    // Data
    agentId: string,
    suiteId: string,
    result: object,
    
    // State
    step: 'idle', // 'idle' | 'analyzing' | 'review_analysis' | 'generating_prompt' | 'review_prompt' | 'applying' | 'complete'
    
    // Content
    analysisText: '',
    improvementPrompt: '',
    errorMessage: '',
    
    // Actions
    async analyze() { ... },
    async generatePrompt() { ... },
    async applyFix() { ... }
}
```

### 8.4 User Interactions & Flows

1.  **Expand & Analyze**
    *   User clicks "Expand" on a failed result.
    *   User sees "Analyze Failure" button (Ghost variant).
    *   **Click:** Sets `step = 'analyzing'`. Spinner appears.
    *   **Success:** `step = 'review_analysis'`. Analysis text fades in.

2.  **Draft & Edit**
    *   User clicks "Draft Fix" (Secondary button).
    *   **Click:** Sets `step = 'generating_prompt'`. Spinner appears.
    *   **Success:** `step = 'review_prompt'`. Textarea appears with prompt. User can edit text.

3.  **Apply & Verify**
    *   User clicks "Apply Fix" (Primary button).
    *   **Click:** Sets `step = 'applying'`. Button disabled + spinner.
    *   **Success:** `step = 'complete'`. Green checkmark appears. "Code Updated" banner shown.
    *   **Error:** `errorMessage` populated. Red banner shown.

### 8.5 Accessibility (A11y)
*   **Focus Management:** When expanding sections, ensure focus flows logically.
*   **ARIA Labels:**
    *   Buttons with icons must have `aria-label`.
    *   Loading states must use `aria-busy="true"`.
*   **Contrast:** Ensure text on `bg-muted` meets WCAG AA.

## 9. Styling Guide

### 9.1 Design Tokens (Tailwind Config)
These tokens match the existing `dashboard.html` configuration.

| Token | Hex | Usage |
| :--- | :--- | :--- |
| `bg-background` | `#0f1117` | Main page background (Deep Dark Blue) |
| `bg-card` | `#151922` | Card/Panel background (Slightly lighter) |
| `border-border` | `#2a2f3a` | Borders and dividers |
| `text-primary` | `#e6e6e6` | Main text color |
| `text-muted` | `#9aa3b2` | Secondary text, labels, descriptions |
| `text-success` | `#8dd18f` | Success states, passing grades |
| `text-destructive` | `#ef4444` | Error states, failing grades |

### 9.2 Typography
*   **Font Family:** `font-sans` (Segoe UI, sans-serif).
*   **Code Font:** `font-mono` (Monaco, Consolas) for the Prompt Editor.
*   **Scale:**
    *   **Headers:** `text-lg font-semibold` (Section titles).
    *   **Body:** `text-sm` (Standard text).
    *   **Small:** `text-xs text-muted` (Labels, metadata).

### 9.3 Component Styles

#### Analysis Box
```html
<div class="bg-background/50 border border-border rounded-md p-4 text-sm text-muted leading-relaxed">
    <!-- Markdown Content -->
</div>
```

#### Prompt Editor (Textarea)
```html
<textarea class="w-full min-h-[150px] bg-background border border-border rounded-md p-3 text-sm font-mono text-primary focus:outline-none focus:ring-1 focus:ring-primary/50 resize-y placeholder-muted/50"></textarea>
```

#### Action Buttons
*   **Primary (Run/Apply):**
    ```html
    <button class="bg-white text-background hover:bg-white/90 h-9 px-4 rounded-md text-sm font-medium transition-colors flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed">
    ```
*   **Secondary (Draft):**
    ```html
    <button class="bg-card border border-border hover:bg-border/50 text-primary h-9 px-4 rounded-md text-sm font-medium transition-colors flex items-center gap-2">
    ```
*   **Ghost (Analyze):**
    ```html
    <button class="text-muted hover:text-primary hover:bg-white/5 h-8 px-3 rounded-md text-xs font-medium transition-colors flex items-center gap-2">
    ```

### 9.4 Responsive Behavior
*   **Mobile (< 768px):**
    *   `OptimizationPanel` takes full width.
    *   Buttons stack vertically (`flex-col`).
    *   Textarea height reduced to `min-h-[120px]`.
*   **Desktop (>= 768px):**
    *   Buttons align horizontally (`flex-row`).
    *   Analysis and Prompt sections can sit side-by-side if space permits (though vertical stack is safer for long text).

### 9.5 Accessibility & States
*   **Focus Rings:** All interactive elements must have `focus-visible:ring-1`.
*   **Disabled States:** `disabled:opacity-50` and `cursor-not-allowed`.
*   **Loading:** Replace icon with `ph-spinner animate-spin`.
*   **Contrast:** The `text-muted` on `bg-card` (#9aa3b2 on #151922) has a ratio of ~5.5:1, passing WCAG AA.

## 10. Security & Routing Plan

### 10.1 Routing Strategy
*   **Frontend:** Single Page Application (SPA). No client-side routing changes required.
*   **Backend:** All new endpoints are namespaced under `/api/optimize/`.

### 10.2 Authorization & Access Control
*   **Context:** Janus Labs is a **local developer tool**.
*   **Policy:** Single User Mode (No Login).
*   **Network Security:**
    *   Server must bind strictly to `127.0.0.1` (Localhost) by default.
    *   **Risk:** Exposing to `0.0.0.0` would allow anyone on the network to rewrite agent code.
    *   **Mitigation:** Enforce `host="127.0.0.1"` in `uvicorn.run`.

### 10.3 Input Validation & Sanitization (CRITICAL)
*   **Path Traversal Prevention:**
    *   The `agent_id` is used to resolve file paths.
    *   **Rule:** The resolved path MUST be within the `agents/` (or configured) directory.
    *   **Check:** `os.path.commonpath([resolved_path, agents_root]) == agents_root`.
*   **Code Injection:**
    *   We are intentionally modifying code.
    *   **Safeguard:** The `ast.parse()` check prevents saving syntactically invalid Python code, which mitigates some risks of "hallucinated garbage" breaking the file.

### 10.4 Data Protection
*   **API Keys:**
    *   `OPENAI_API_KEY` is stored in the server's environment variables.
    *   **Rule:** NEVER send the API key to the frontend. The frontend only receives the *results* of the LLM calls.
*   **Agent Code Privacy:**
    *   Agent code is sent to OpenAI/Anthropic.
    *   **Notice:** Users should be aware that their local code is being transmitted to a third-party LLM provider.

