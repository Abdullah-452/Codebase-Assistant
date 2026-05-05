import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';

const API = 'http://localhost:8000';

// ── Types ────────────────────────────────────────────────────────────────────

type IngestResult = {
  repo_id: string;
  repo_path: string;
  files_seen: number;
  chunks_written: number;
};

type Chunk = {
  id: string;
  file_path: string;
  language: string;
  symbol_name: string | null;
  symbol_type: string;
  start_line: number;
  end_line: number;
  content: string;
  similarity: number;
};

// ── Ingest section ───────────────────────────────────────────────────────────

function IngestSection() {
  const [repoId, setRepoId] = useState('my-repo');
  const [repoPath, setRepoPath] = useState('/absolute/path/to/repo');
  const [clean, setClean] = useState(true);
  const [result, setResult] = useState<IngestResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function ingest() {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch(`${API}/ingest`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_id: repoId, repo_path: repoPath, clean }),
      });
      if (!res.ok) throw new Error(await res.text());
      setResult(await res.json());
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card">
      <p className="eyebrow">Step 1</p>
      <h1>Ingest a repository</h1>
      <label>
        Repo ID
        <input value={repoId} onChange={e => setRepoId(e.target.value)} />
      </label>
      <label>
        Local repo path
        <input value={repoPath} onChange={e => setRepoPath(e.target.value)} />
      </label>
      <label className="row">
        <input type="checkbox" checked={clean} onChange={e => setClean(e.target.checked)} />
        Clean existing chunks
      </label>
      <button onClick={ingest} disabled={loading}>
        {loading ? 'Ingesting…' : 'Start ingestion'}
      </button>
      {error && <pre className="error">{error}</pre>}
      {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
    </section>
  );
}

// ── Query section ────────────────────────────────────────────────────────────

function QuerySection() {
  const [repoId, setRepoId] = useState('my-repo');
  const [query, setQuery] = useState('');
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [answer, setAnswer] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [expandedChunk, setExpandedChunk] = useState<string | null>(null);

  async function ask() {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setChunks([]);
    setAnswer('');

    try {
      const res = await fetch(`${API}/query/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_id: repoId, query, top_k: 8 }),
      });

      if (!res.ok) throw new Error(await res.text());

      const reader = res.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split('\n\n');
        buffer = parts.pop() ?? '';

        for (const part of parts) {
          if (!part.startsWith('data: ')) continue;
          const event = JSON.parse(part.slice(6));

          if (event.type === 'chunks') setChunks(event.chunks);
          if (event.type === 'token') setAnswer(prev => prev + event.text);
          if (event.type === 'error') setError(event.message);
          if (event.type === 'done') setLoading(false);
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  }

  function handleKey(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) ask();
  }

  return (
    <section className="card">
      <p className="eyebrow">Step 2</p>
      <h1>Ask about your code</h1>
      <label>
        Repo ID
        <input value={repoId} onChange={e => setRepoId(e.target.value)} />
      </label>
      <label>
        Question
        <textarea
          className="query-input"
          value={query}
          onChange={e => setQuery(e.target.value)}
          onKeyDown={handleKey}
          placeholder="e.g. How does the ingestion pipeline work? (Ctrl+Enter to submit)"
          rows={3}
        />
      </label>
      <button onClick={ask} disabled={loading || !query.trim()}>
        {loading ? 'Searching…' : 'Ask'}
      </button>

      {error && <pre className="error">{error}</pre>}

      {chunks.length > 0 && (
        <div className="results">
          <h2>Matching code ({chunks.length})</h2>
          {chunks.map(c => (
            <div key={c.id} className="chunk">
              <button
                className="chunk-header"
                onClick={() => setExpandedChunk(expandedChunk === c.id ? null : c.id)}
              >
                <span className="chunk-path">{c.file_path}:{c.start_line}–{c.end_line}</span>
                {c.symbol_name && <span className="chunk-symbol">{c.symbol_name}</span>}
                <span className="chunk-score">{(c.similarity * 100).toFixed(0)}%</span>
                <span className="chunk-toggle">{expandedChunk === c.id ? '▲' : '▼'}</span>
              </button>
              {expandedChunk === c.id && (
                <pre className="chunk-code"><code>{c.content}</code></pre>
              )}
            </div>
          ))}
        </div>
      )}

      {(answer || loading) && (
        <div className="answer-box">
          <h2>Answer</h2>
          <div className="answer">
            {answer || <span className="cursor">▊</span>}
            {loading && answer && <span className="cursor">▊</span>}
          </div>
        </div>
      )}
    </section>
  );
}

// ── App ──────────────────────────────────────────────────────────────────────

function App() {
  return (
    <main className="page">
      <div className="stack">
        <IngestSection />
        <QuerySection />
      </div>
    </main>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
