# Plan: Interactive Benchmark Dashboard

## 1. Objective
Enable users to interactively select agents and benchmark suites, run tests, and view results directly from a web interface, replacing the static HTML report workflow. This aligns with the goal of making Janus Labs a user-friendly "3DMark for AI Agents".

## 2. Functional Specification

### 2.1 User Stories
-   **US-001:** As a **Developer**, I want to **see a list of all available AI Agents** so that I can choose which ones to benchmark.
-   **US-002:** As a **Developer**, I want to **select a specific Benchmark Suite** (e.g., `refactor-storm`) so that I can test specific capabilities.
-   **US-003:** As a **Developer**, I want to **select multiple agents or "Select All"** so that I can compare performance across different configurations in one go.
-   **US-004:** As a **Developer**, I want to **click a "Run Benchmark" button** and see a visual indicator (loading spinner) so that I know the system is processing.
-   **US-005:** As a **Developer**, I want to **view the results immediately** on the same page after the run completes, without manually refreshing or opening files.
-   **US-006:** As a **QA Engineer**, I want to **see the detailed breakdown** (Score, Grade, Pass/Fail) for each agent so I can verify compliance.

### 2.2 Functional Requirements
#### Dashboard Interface
-   **FR-001:** The dashboard MUST be accessible via a web browser at a local URL (e.g., `http://localhost:8000`).
-   **FR-002:** The interface MUST adhere to the existing "Dark Mode" aesthetic (Background: `#0f1117`, Cards: `#151922`).
-   **FR-003:** The "Control Panel" section MUST be fixed at the top or clearly distinct from results.

#### Selection Controls
-   **FR-004:** **Agent Selector:**
    -   Display a checkbox list of agents found in `.github/agents/*.agent.md`.
    -   Include a "Select All" / "Deselect All" master toggle.
    -   Default state: All agents selected.
-   **FR-005:** **Suite Selector:**
    -   Display a dropdown (Select) of suites registered in `suite.registry`.
    -   Default selection: `refactor-storm`.

#### Execution & Feedback
-   **FR-006:** **Run Action:**
    -   Button labeled "Run Benchmark".
    -   Disabled if 0 agents are selected.
-   **FR-007:** **Loading State:**
    -   When "Run" is active, display a modal overlay.
    -   Message: "Running Benchmark Suite '{suite_name}' on {count} agents...".
    -   Spinner animation.
    -   Prevent double-submission.

#### Result Visualization
-   **FR-008:** **Result Cards:**
    -   Display one card per agent.
    -   Header: Agent Name + Headline Score + Grade.
    -   Body: Behavior Breakdown Table (ID, Name, Score, Grade, Passed, Halted).
    -   Footer: Governance Summary (Rollouts, Halted Count).
-   **FR-009:** **Data Fidelity:**
    -   Scores must be formatted to 1 decimal place.
    -   Grades must use the standard coloring (Green for A/B, etc.).

### 2.3 Acceptance Criteria
-   [ ] **AC-001:** Launching `python -m cli serve` starts the server and opens the dashboard.
-   [ ] **AC-002:** The "Agents" list accurately reflects files in `.github/agents/`.
-   [ ] **AC-003:** Selecting "Dev" and "QA" and running `refactor-storm` returns results for *only* those two agents.
-   [ ] **AC-004:** The UI does not freeze during execution (async handling or simulated delay).
-   [ ] **AC-005:** Results are identical to the static HTML report values for the same run inputs.
-   [ ] **AC-006:** If an error occurs during execution (e.g., agent file missing), an error message is displayed in the UI instead of crashing.

### 2.4 Edge Cases & Error Handling
-   **EC-001: No Agents Found:** Display a warning message "No agent definitions found in .github/agents". Disable Run button.
-   **EC-002: Backend Timeout:** If a run takes > 60s, the frontend should handle the timeout gracefully.
-   **EC-003: Partial Failure:** If one agent fails but others succeed, display the successful results and an error card for the failed one.

### 2.5 Business Logic Alignment
-   **BL-001:** **Trust Elasticity:** The dashboard must present the "Trust Elasticity" score as the primary metric.
-   **BL-002:** **Governance:** Halted behaviors must be clearly visible (Red flag or "Halted: Yes") to ensure compliance breaches are noticed.

### 2.6 Data Requirements
#### 2.6.1 API Data Models (Pydantic)
The backend will expose the following data structures via FastAPI, mirroring the internal `dataclasses` in `suite/result.py`.

**Core Entities:**
-   **`AgentMetadata`**:
    -   `id`: string (filename stem, e.g., "dev")
    -   `name`: string (from frontmatter or filename)
    -   `path`: string (absolute path to agent file)
-   **`SuiteMetadata`**:
    -   `id`: string (e.g., "refactor-storm")
    -   `description`: string
    -   `behaviors`: List[string] (IDs of behaviors in suite)

**Request/Response:**
-   **`BenchmarkRequest`**:
    -   `agents`: List[str] (List of agent IDs to run)
    -   `suite`: str (Suite ID)
-   **`BenchmarkResponse`**:
    -   `results`: Dict[str, SuiteResultModel] (Keyed by Agent ID)

**Result Models (DTOs):**
-   **`BehaviorScoreModel`** (Maps to `BehaviorScore`):
    -   `behavior_id`: str
    -   `name`: str
    -   `score`: float
    -   `trust_elasticity`: float
    -   `grade`: str (A, B, C, D, F)
    -   `passed`: bool
    -   `halted`: bool
-   **`GovernanceFlagsModel`** (Maps to `GovernanceFlags`):
    -   `any_halted`: bool
    -   `halted_count`: int
    -   `halted_behaviors`: List[str]
-   **`SuiteResultModel`** (Maps to `SuiteResult`):
    -   `suite_id`: str
    -   `headline_score`: float
    -   `grade`: str
    -   `behavior_scores`: List[BehaviorScoreModel]
    -   `governance_flags`: GovernanceFlagsModel
    -   `total_rollouts`: int

#### 2.6.2 Frontend State (Store)
The frontend will maintain a simple store (e.g., React State or Vanilla JS Object) to manage:
-   `availableAgents`: List<AgentMetadata>
-   `availableSuites`: List<SuiteMetadata>
-   `selectedAgentIds`: Set<string>
-   `selectedSuiteId`: string
-   `executionStatus`: 'idle' | 'running' | 'complete' | 'error'
-   `results`: Map<string, SuiteResultModel>

#### 2.6.3 Persistence & Migrations
-   **Database:** None required for V1.
-   **Persistence:** Results are transient (in-memory) for this iteration.
-   **Future:** JSON export to `results/` directory is already handled by the suite runner logic.

### 2.7 Component Specification
The UI will be constructed using a **Atomic Design** methodology, utilizing **Tailwind CSS** to replicate the **Shadcn/UI** aesthetic.

#### 2.7.1 Atoms (Primitives)
-   **Button (`<Button />`)**:
    -   Variants: `default` (Primary - White/Black), `outline` (Secondary - Bordered), `ghost` (Icon only).
    -   State: `disabled` (during run), `loading` (spinner).
    -   *Shadcn Equivalent:* `Button`.
-   **Badge (`<Badge />`)**:
    -   Variants: `default` (Gray), `success` (Green-500), `destructive` (Red-500), `outline`.
    -   Usage: Grades (A/B), Pass/Fail status.
    -   *Shadcn Equivalent:* `Badge`.
-   **Checkbox (`<Checkbox />`)**:
    -   State: `checked`, `unchecked`, `indeterminate` (for "Select All").
    -   *Shadcn Equivalent:* `Checkbox`.
-   **Select (`<Select />`)**:
    -   Usage: Benchmark Suite selection.
    -   *Shadcn Equivalent:* `Select`.

#### 2.7.2 Molecules (Composites)
-   **AgentRow (`<AgentRow />`)**:
    -   Composition: `Checkbox` + Agent Name + Path (muted text).
    -   Interaction: Toggles selection state.
-   **ScoreCard (`<ScoreCard />`)**:
    -   Composition: Label + Value (Large Text) + Trend Indicator.
    -   Usage: Headline Score, Trust Elasticity.
-   **BehaviorTable (`<BehaviorTable />`)**:
    -   Composition: HTML Table with styled headers and rows.
    -   Columns: ID, Name, Score, Grade, Status.

#### 2.7.3 Organisms (Sections)
-   **ControlPanel (`<ControlPanel />`)**:
    -   Layout: Flex row/grid.
    -   Contains: `SuiteSelector`, `AgentList` (Dropdown or ScrollArea), `RunButton`.
    -   Behavior: Sticky top or prominent header.
-   **ResultGrid (`<ResultGrid />`)**:
    -   Layout: Responsive Grid (1 col mobile, 2 col tablet, 3 col desktop).
    -   Contains: List of `AgentResultCard`.
-   **RunModal (`<RunModal />`)**:
    -   Type: Overlay / Dialog.
    -   Contains: Progress Spinner, Current Status Text.
    -   *Shadcn Equivalent:* `Dialog` / `AlertDialog`.

### 2.8 UI/UX & Interactions
#### 2.8.1 State Management
-   **Global State (Store):**
    -   `agents`: Array of Agent objects.
    -   `selectedAgents`: Set of IDs.
    -   `suite`: Selected suite ID.
    -   `status`: `IDLE` | `RUNNING` | `SUCCESS` | `ERROR`.
    -   `results`: Object mapping Agent ID to Result.
-   **Local State:**
    -   Dropdown open/close.
    -   Modal visibility.

#### 2.8.2 User Flows
1.  **Selection:** User toggles "Select All" -> Updates `selectedAgents` -> "Run" button enables.
2.  **Execution:** User clicks "Run" -> `status` becomes `RUNNING` -> Modal opens -> Backend API called.
3.  **Completion:** API returns -> `status` becomes `SUCCESS` -> Modal closes -> `results` populated -> Cards render.
4.  **Drill-down:** User clicks "Details" on a card -> Card expands or Modal opens with full JSON/Logs (Future).

#### 2.8.3 Visual Feedback
-   **Loading:** Pulse animation on the "Run" button or a full-screen backdrop with a spinner.
-   **Success:** Green toast notification or subtle flash on result cards.
-   **Error:** Red toast notification with error message.

### 2.9 Styling Guide
The design system mimics **Shadcn/UI** in "Dark Mode", utilizing a specific Zinc-based palette to match the existing Janus Labs aesthetic.

#### 2.9.1 Design Tokens (Tailwind Config)
These tokens must be configured in the Tailwind CDN script.

-   **Colors:**
    -   `bg-background`: `#0f1117` (Deep Space)
    -   `bg-card`: `#151922` (Obsidian)
    -   `border-border`: `#2a2f3a` (Gunmetal)
    -   `text-primary`: `#e6e6e6` (Off-white)
    -   `text-muted`: `#9aa3b2` (Slate)
    -   `text-success`: `#8dd18f` (Sage)
    -   `text-destructive`: `#ef4444` (Red-500)
-   **Typography:**
    -   Font: `Segoe UI`, `Inter`, sans-serif.
    -   Weights: Regular (400), Medium (500), Bold (700).
-   **Radius:**
    -   `rounded-xl` (12px) for Cards/Containers.
    -   `rounded-md` (6px) for Buttons/Inputs.

#### 2.9.2 Component Styling Classes
-   **Page Container:** `min-h-screen bg-background text-primary p-8 font-sans`
-   **Card:** `bg-card border border-border rounded-xl p-6 shadow-lg`
-   **Button (Primary):** `bg-primary text-background hover:bg-white/90 h-9 px-4 py-2 rounded-md font-medium transition-colors disabled:opacity-50`
-   **Button (Outline):** `border border-border bg-transparent hover:bg-border/50 text-primary h-9 px-4 py-2 rounded-md`
-   **Input/Select:** `flex h-9 w-full rounded-md border border-border bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary`

#### 2.9.3 Responsive Strategy
-   **Mobile (< 768px):**
    -   Control Panel: Stacked vertically (Select -> List -> Button).
    -   Results: Single column card list.
-   **Desktop (>= 768px):**
    -   Control Panel: Flex row with "Space Between".
    -   Results: Grid layout (`grid-cols-2` or `grid-cols-3`).

#### 2.9.4 Accessibility (WCAG 2.1 AA)
-   **Contrast:** All text combinations must meet 4.5:1 ratio (verified by color choices).
-   **Focus States:** All interactive elements must have `focus-visible:ring-1`.
-   **Semantic HTML:** Use `<main>`, `<header>`, `<section>`, `<button>` tags appropriately.

### 2.10 Security & Routing Plan
#### 2.10.1 Routing Architecture
-   **Client-Side Routing:**
    -   The application uses **State-Based Routing** (Single Page Application).
    -   **Views:**
        -   `VIEW_DASHBOARD`: Default view (Control Panel + Results).
        -   `VIEW_RUNNING`: Modal overlay during execution.
-   **Server-Side Routing (FastAPI):**
    -   Prefix: `/api/v1` for all data endpoints.
    -   Static: `/` serves `dashboard.html`.

#### 2.10.2 Security Policies
-   **SP-001: Network Isolation:**
    -   The server MUST bind to `127.0.0.1` (localhost) by default to prevent exposure on the local network.
    -   CLI flag `--host 0.0.0.0` required to override.
-   **SP-002: Input Validation (Sanitization):**
    -   **Agent IDs:** Must be validated against the loaded `AgentRegistry`. Reject any ID not in the active set.
    -   **Suite IDs:** Must be validated against `suite.registry`.
    -   **Path Traversal:** When resolving agent file paths, ensure they resolve to children of the `.github/agents` directory.
-   **SP-003: CORS Policy:**
    -   Strictly allow origins matching the host (e.g., `http://localhost:8000`).

#### 2.10.3 Error Handling & Data Protection
-   **Exception Masking:** API responses must NOT return raw Python stack traces to the frontend. Use standard HTTP error codes (400, 404, 500) with user-friendly messages.
-   **Read-Only Filesystem:** The dashboard is **Read-Only** regarding agent definitions. It cannot modify or delete agent files.

#### 2.10.4 Authorization Strategy
-   **Current Scope (V1):** Single-User Local Execution (Admin privileges implied).
-   **Future Scope (Hosted):**
    -   Implement `RequireAuth` middleware.
    -   Role-Based Access Control (RBAC): `Viewer` (Read Results) vs `Runner` (Execute Benchmarks).

## 3. Technical Architecture
We will transition from a static CLI-generated HTML report to a lightweight web application using **FastAPI**.

-   **Backend**: `server.py` (FastAPI) to handle benchmark execution and serve the frontend.
-   **Frontend**: Single-page application (HTML/JS) with a control panel and dynamic result rendering.

## 4. Implementation Steps

### 4.1 Dependencies
-   Ensure `fastapi` and `uvicorn` are explicitly listed in `requirements.txt`.
-   (They are currently present in the environment via `arize-phoenix`, but explicit is better).

### 4.2 Backend (`server.py`)
Create a new file `server.py` in the root directory.

**Endpoints:**
-   `GET /`: Serve the main dashboard HTML.
-   `GET /api/agents`: Return list of available agents (scanned from `.github/agents/*.agent.md`).
-   `GET /api/suites`: Return list of available benchmark suites (using `suite.registry.list_suites()`).
-   `POST /api/run`: Trigger a benchmark run.
    -   **Body**: `{ "agents": ["dev", "qa"], "suite": "refactor-storm" }`
    -   **Response**: JSON object with results for each agent.

**Logic:**
-   Reuse the execution logic from `scripts/run_agents.py` but adapted for API usage.
-   **Validation:** Implement Pydantic models to strictly validate incoming JSON payloads against `SP-002`.
-   Ensure runs are non-blocking or handle long-running requests appropriately (for now, synchronous might be okay if runs are simulated/fast, otherwise use background tasks).

### 4.3 Frontend (`templates/dashboard.html`)
Create a new HTML template that includes:

**Technology Stack:**
-   **Tailwind CSS (CDN):** For styling, strictly adhering to Shadcn/UI design tokens (Zinc colors, rounded-md, etc.).
-   **Alpine.js (CDN):** For reactive state management (`x-data`, `x-bind`, `x-for`) to keep the implementation lightweight and single-file without a build step.
-   **Phosphor Icons / Lucide (CDN):** For iconography.

**Tailwind Configuration (Script Block):**
```html
<script>
    tailwind.config = {
      darkMode: 'class',
      theme: {
        extend: {
          colors: {
            background: '#0f1117',
            card: '#151922',
            border: '#2a2f3a',
            primary: '#e6e6e6',
            muted: '#9aa3b2',
            success: '#8dd18f',
            destructive: '#ef4444',
          },
          fontFamily: {
            sans: ['Segoe UI', 'sans-serif'],
          }
        }
      }
    }
</script>
```

**Control Panel (Top Section):**
-   **Agent Selection**:
    -   List of checkboxes for each agent found.
    -   "Select All" / "Deselect All" toggle.
-   **Suite Selection**:
    -   Dropdown menu populated from `/api/suites`.
-   **Run Button**:
    -   Triggers the benchmark process.

**Feedback UI:**
-   **Modal/Overlay**:
    -   Appears when "Run" is clicked.
    -   Shows "Running Benchmarks..." with a spinner.
    -   (Optional) Real-time progress logs if possible.

**Results Section:**
-   Container to display the generated reports.
-   Dynamically renders the HTML tables/cards for each agent's result returned by the API.

### 4.4 Integration
-   Update `cli/main.py` or add a new `serve` command to the CLI to start the web server easily.
    -   `python -m cli serve --port 8000`

## 5. Testing Strategy
### 5.1 Unit Tests
-   `test_server_api.py`:
    -   `GET /api/agents`: Verify list parsing.
    -   `GET /api/suites`: Verify registry access.
    -   `POST /api/run`: Mock `run_suite` and verify JSON response structure.

### 5.2 E2E Tests (Playwright)
-   `dashboard.spec.ts`:
    -   Load page.
    -   Verify title "Janus Labs Dashboard".
    -   Select "Dev" agent.
    -   Click Run.
    -   Wait for `.result-card`.
    -   Assert Score text exists.
