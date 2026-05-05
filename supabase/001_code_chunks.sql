create extension if not exists vector;

create table if not exists code_chunks (
    id text primary key,
    repo_id text not null,
    file_path text not null,
    language text not null,
    symbol_name text,
    symbol_type text,
    start_line integer not null,
    end_line integer not null,
    content text not null,
    metadata jsonb not null default '{}'::jsonb,
    embedding vector(768) not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists code_chunks_repo_idx on code_chunks(repo_id);
create index if not exists code_chunks_file_idx on code_chunks(repo_id, file_path);
create index if not exists code_chunks_embedding_idx
    on code_chunks using ivfflat (embedding vector_cosine_ops) with (lists = 100);

create or replace function match_code_chunks(
    query_embedding vector(768),
    match_repo_id text,
    match_count int default 8
)
returns table (
    id text,
    repo_id text,
    file_path text,
    language text,
    symbol_name text,
    symbol_type text,
    start_line int,
    end_line int,
    content text,
    similarity float
)
language sql stable
as $$
    select
        cc.id,
        cc.repo_id,
        cc.file_path,
        cc.language,
        cc.symbol_name,
        cc.symbol_type,
        cc.start_line,
        cc.end_line,
        cc.content,
        1 - (cc.embedding <=> query_embedding) as similarity
    from code_chunks cc
    where cc.repo_id = match_repo_id
    order by cc.embedding <=> query_embedding
    limit match_count;
$$;
