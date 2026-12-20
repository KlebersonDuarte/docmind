BEGIN;
CREATE EXTENSION vector;

\set app_password `cat /run/secrets/app_password`
CREATE ROLE docmind_app LOGIN PASSWORD :'app_password';
REVOKE ALL ON DATABASE docmind FROM PUBLIC;
GRANT CONNECT ON DATABASE docmind TO docmind_app;

CREATE TABLE documents (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source text NOT NULL CHECK (source IN ('sample', 'obsidian')),
    relative_path text NOT NULL CHECK (btrim(relative_path) <> ''),
    sha256 text NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    updated_at timestamptz NOT NULL DEFAULT now(),
    active boolean NOT NULL DEFAULT true,
    UNIQUE (source, relative_path)
);

CREATE TABLE chunks (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id bigint NOT NULL REFERENCES documents ON DELETE CASCADE,
    chunk_idx integer NOT NULL CHECK (chunk_idx >= 0),
    heading text NOT NULL,
    content text NOT NULL CHECK (btrim(content) <> ''),
    embedding vector(1024) NOT NULL,
    embedding_model text NOT NULL CHECK (btrim(embedding_model) <> ''),
    UNIQUE (document_id, chunk_idx)
);

GRANT SELECT, INSERT, UPDATE, DELETE ON documents, chunks TO docmind_app;
COMMIT;
