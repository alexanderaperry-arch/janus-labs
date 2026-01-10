-- Leaderboard view with percentile ranking
-- Updated: Partition by suite AND suite_version for fair comparisons
-- FIX (Codex): Use CUME_DIST instead of PERCENT_RANK for correct "Top X%" semantics

CREATE OR REPLACE VIEW leaderboard_view AS
SELECT
  id,
  score,
  grade,
  agent,
  model,
  suite,
  suite_version,
  config_badge,
  github_handle,
  created_at,
  -- CUME_DIST gives fraction of rows with score <= this score
  -- With ORDER BY score DESC: best score = small fraction, worst = 1.0
  -- "Top X%" = CUME_DIST * 100 (best = "Top 1%", worst = "Top 100%")
  CUME_DIST() OVER (PARTITION BY suite, suite_version ORDER BY score DESC) as percentile,
  ROW_NUMBER() OVER (PARTITION BY suite, suite_version ORDER BY score DESC) as rank
FROM submissions
ORDER BY score DESC;
