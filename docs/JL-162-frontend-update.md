# JL-162: Frontend Update for Execution Context Display

Display the execution context (interface, IDE) on leaderboard entries.

## Data Available

After backend update, each submission will have:

```json
{
  "submission_id": "abc-123",
  "score": 82.3,
  "grade": "A",
  "agent": "github-copilot",
  "model": "gpt-5.2",
  "interface": "ide-extension",  // NEW
  "ide": "vscode",               // NEW
  "context_detected": true       // NEW
}
```

## Display Options

### Option 1: Badge on Leaderboard Card

Add small badges showing the interface:

```
+----------------------------------+
| #1 - 92.3 (S)                    |
| github-copilot / gpt-5.2         |
| [VSCode] [IDE Extension]         |  <-- NEW badges
+----------------------------------+
```

### Option 2: Filter Controls

Add filter dropdowns:

```
Filter by:
  Agent: [All] [Claude Code] [GitHub Copilot] [Gemini CLI]
  IDE:   [All] [VS Code] [JetBrains] [Cursor] [CLI Only]
```

### Option 3: Detailed View Only

Show in the submission detail page, not the list:

```
Submission Details
------------------
Score: 92.3 (Grade S)
Agent: github-copilot
Model: gpt-5.2
Interface: IDE Extension
IDE: VS Code
Context: Auto-detected
```

## Icon Suggestions

| Value | Icon |
|-------|------|
| vscode | VS Code logo |
| jetbrains | JetBrains logo |
| cursor | Cursor logo |
| cli-native | Terminal icon |
| terminal | Terminal icon |
| ide-extension | Plugin icon |

## Implementation Notes

1. **Graceful fallback**: If `interface` or `ide` is null, don't show the badge
2. **Detected indicator**: Consider showing a small "?" if `context_detected: false` (user override)
3. **Mobile**: On narrow screens, hide IDE badges or show as tooltip

## API Changes

If filtering is added, extend the `/api/leaderboard` endpoint:

```
GET /api/leaderboard?suite=refactor-storm&ide=vscode&interface=ide-extension
```
