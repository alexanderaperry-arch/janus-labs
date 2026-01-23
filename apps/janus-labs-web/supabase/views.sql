-- Drop and recreate with proper percentile calculation
-- Updated: Partition by suite AND suite_version for fair comparisons (Gemini validation)
DROP VIEW IF EXISTS leaderboard_view;

CREATE VIEW leaderboard_view AS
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
  -- Percentile: CUME_DIST with DESC = best scores get smallest fractions
  -- "Top X%" = percentile * 100 directly (no inversion needed)
  -- FIX (Codex): Changed from PERCENT_RANK ASC to CUME_DIST DESC for consistency with Phase 1
  CUME_DIST() OVER (
    PARTITION BY suite, suite_version
    ORDER BY score DESC
  ) as percentile,
  -- Rank within suite version
  ROW_NUMBER() OVER (
    PARTITION BY suite, suite_version
    ORDER BY score DESC
  ) as rank,
  -- Global rank (across all suites)
  ROW_NUMBER() OVER (
    ORDER BY score DESC
  ) as global_rank
FROM submissions
ORDER BY score DESC;

-- Create materialized view for performance (refresh periodically)
CREATE MATERIALIZED VIEW IF NOT EXISTS leaderboard_cache AS
SELECT * FROM leaderboard_view;

CREATE UNIQUE INDEX idx_leaderboard_cache_id ON leaderboard_cache(id);

-- Function to refresh cache (call from cron or trigger)
CREATE OR REPLACE FUNCTION refresh_leaderboard_cache()
RETURNS void AS $$
BEGIN
  REFRESH MATERIALIZED VIEW CONCURRENTLY leaderboard_cache;
END;
$$ LANGUAGE plpgsql;
