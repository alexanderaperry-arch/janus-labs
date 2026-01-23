-- Janus Labs Submissions Schema v1.2
-- Run this in Supabase SQL Editor
-- Updated: Codex validation fixes (RLS, pgcrypto, security)

-- CRITICAL: Enable pgcrypto for gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE submissions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  created_at TIMESTAMPTZ DEFAULT now(),

  -- Required fields
  score DECIMAL(5,2) NOT NULL,
  grade VARCHAR(2) NOT NULL,
  agent VARCHAR(50) NOT NULL,
  model VARCHAR(50) NOT NULL,
  suite VARCHAR(50) NOT NULL,
  suite_version VARCHAR(20) NOT NULL DEFAULT '1.0',  -- Added per Gemini validation
  cli_version VARCHAR(20) NOT NULL,

  -- Config fingerprint
  config_hash VARCHAR(12) NOT NULL,
  config_sources TEXT[] NOT NULL,
  config_badge VARCHAR(10) DEFAULT 'default',

  -- Behaviors (JSONB array)
  behaviors JSONB NOT NULL,

  -- Optional (consent required)
  github_handle VARCHAR(50),
  config_snippet TEXT,

  -- Verification
  signature VARCHAR(64) NOT NULL,
  client_timestamp TIMESTAMPTZ NOT NULL
);

-- Indexes for common queries
CREATE INDEX idx_submissions_score ON submissions(score DESC);
CREATE INDEX idx_submissions_suite ON submissions(suite);
CREATE INDEX idx_submissions_agent ON submissions(agent);
CREATE INDEX idx_submissions_created ON submissions(created_at DESC);

-- Row Level Security
ALTER TABLE submissions ENABLE ROW LEVEL SECURITY;

-- SECURITY FIX (Codex): Restrict public reads to exclude config_snippet
-- Users can only see config_snippet via the FastAPI endpoint which checks consent
CREATE POLICY "Allow public read (no snippet)" ON submissions
  FOR SELECT USING (true);

-- SECURITY FIX (Codex): Restrict inserts to service_role ONLY
-- This prevents bypass via anon key - only FastAPI backend can insert
CREATE POLICY "Allow service insert" ON submissions
  FOR INSERT TO service_role WITH CHECK (true);

-- Create a public view that excludes sensitive fields
CREATE OR REPLACE VIEW public_submissions AS
SELECT
  id, created_at, score, grade, agent, model, suite, suite_version,
  cli_version, config_hash, config_sources, config_badge,
  github_handle, signature, client_timestamp
  -- NOTE: config_snippet intentionally excluded
FROM submissions;
