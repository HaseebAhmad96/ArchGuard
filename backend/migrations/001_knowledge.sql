CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS archguard;
CREATE TABLE IF NOT EXISTS archguard.documents (
  id text PRIMARY KEY, title text NOT NULL, url text NOT NULL,
  license text NOT NULL, sha256 text NOT NULL, version text NOT NULL
);
CREATE TABLE IF NOT EXISTS archguard.chunks (
  id text PRIMARY KEY, document_id text NOT NULL REFERENCES archguard.documents ON DELETE CASCADE,
  heading text NOT NULL, content text NOT NULL, token_count integer NOT NULL
);
CREATE TABLE IF NOT EXISTS archguard.embeddings (
  chunk_id text REFERENCES archguard.chunks ON DELETE CASCADE,
  model text NOT NULL, revision text NOT NULL, embedding vector(384) NOT NULL,
  PRIMARY KEY(chunk_id, model, revision)
);
