CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS legal_chunks (
    id          SERIAL PRIMARY KEY,
    source      TEXT NOT NULL,        -- 'gk_rf', 'constitution', 'plenum', 'sudact'
    doc_id      TEXT NOT NULL,
    article     TEXT,
    chunk_text  TEXT NOT NULL,
    embedding   vector(312),          -- rubert-tiny2 = 312 dim
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS legal_chunks_embedding_idx
    ON legal_chunks USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

CREATE INDEX IF NOT EXISTS legal_chunks_source_idx ON legal_chunks (source);
