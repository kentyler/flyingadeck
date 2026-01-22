-- trace_store database schema
-- Critical Chain Orchestration (CCO) event trace system

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    source VARCHAR(50) NOT NULL,           -- 'chatgpt', 'claude_code', etc.
    event_type VARCHAR(50) NOT NULL,       -- 'concept', 'insight', 'user_request', etc.
    speaker VARCHAR(50),                   -- 'Ken', 'ChatGPT', 'Claude', 'Beer', etc.
    content TEXT NOT NULL,                 -- main content
    quote TEXT,                            -- optional verbatim quote
    context_ref TEXT,                      -- reference to source location
    embedding vector(1536),                -- OpenAI text-embedding-3-small
    conversation_date DATE,                -- original conversation date
    session_id VARCHAR(100)                -- group events from same session
);

CREATE TABLE IF NOT EXISTS salience (
    event_id UUID PRIMARY KEY REFERENCES events(id),
    base_weight FLOAT DEFAULT 0.5,         -- inherent importance (0-1)
    retrieval_boost FLOAT DEFAULT 0.0,     -- boost from recent retrieval
    marker_boost FLOAT DEFAULT 0.0,        -- boost from notable speaker/source
    manually_forgotten BOOLEAN DEFAULT false
);

-- Index for semantic search (rebuild when table has more data)
CREATE INDEX IF NOT EXISTS events_embedding_idx
ON events USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Useful views
CREATE OR REPLACE VIEW active_events AS
SELECT e.*, s.base_weight, s.retrieval_boost, s.marker_boost
FROM events e
JOIN salience s ON e.id = s.event_id
WHERE NOT s.manually_forgotten;
