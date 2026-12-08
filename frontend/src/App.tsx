import { useEffect, useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from './api';
import type { Dataset, ModelMetrics, Run, RunDetail } from './types';

type View = 'runs' | 'datasets' | 'run-detail';

function StatusBadge({ status }: { status: string }) {
  return <span className={`badge badge-${status}`}>{status}</span>;
}

function fmtMs(v: number) {
  return `${v.toFixed(1)} ms`;
}
function fmtUsd(v: number) {
  return `$${v.toFixed(6)}`;
}

export default function App() {
  const [view, setView] = useState<View>('runs');
  const [runs, setRuns] = useState<Run[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedRun, setSelectedRun] = useState<RunDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // new run form
  const [runDatasetId, setRunDatasetId] = useState<number | ''>('');
  const [runModels, setRunModels] = useState('mock-small,mock-large');
  const [runMetrics, setRunMetrics] = useState('latency,tokens,cost,exact_match');

  // new dataset form
  const [dsName, setDsName] = useState('');
  const [dsDesc, setDsDesc] = useState('');
  const [dsPrompts, setDsPrompts] = useState('[{"text":"What is 2+2?","category":"math","expected":"4"}]');

  async function refreshRuns() {
    setRuns(await api.listRuns());
  }
  async function refreshDatasets() {
    setDatasets(await api.listDatasets());
  }

  async function loadAll() {
    setLoading(true);
    setError(null);
    try {
      await Promise.all([refreshRuns(), refreshDatasets()]);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadAll();
  }, []);

  async function openRun(id: number) {
    setLoading(true);
    setError(null);
    try {
      const detail = await api.getRun(id);
      setSelectedRun(detail);
      setView('run-detail');
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateRun(e: React.FormEvent) {
    e.preventDefault();
    if (runDatasetId === '') return;
    setError(null);
    setNotice(null);
    try {
      const models = runModels.split(',').map((s) => s.trim()).filter(Boolean);
      const metrics = runMetrics.split(',').map((s) => s.trim()).filter(Boolean);
      const run = await api.createRun({ dataset_id: Number(runDatasetId), models, metrics });
      setNotice(`Run #${run.id} created (status: ${run.status}).`);
      await refreshRuns();
      await openRun(run.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  async function handleCreateDataset(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      let prompts: { text: string; category: string; expected: string | null }[] = [];
      if (dsPrompts.trim()) {
        prompts = JSON.parse(dsPrompts);
      }
      await api.createDataset({ name: dsName, description: dsDesc, prompts });
      setDsName('');
      setDsDesc('');
      setNotice('Dataset created.');
      await refreshDatasets();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  async function handleImport(datasetId: number, file: File | null) {
    if (!file) return;
    setError(null);
    setNotice(null);
    try {
      await api.importPrompts(datasetId, file);
      setNotice(`Imported prompts into dataset #${datasetId}.`);
      await refreshDatasets();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  const summary: ModelMetrics[] = useMemo(() => selectedRun?.summary?.models ?? [], [selectedRun]);

  return (
    <div className="app">
      <header className="header">
        <div>
          <p className="eyebrow">FastAPI + Django Admin + React</p>
          <h1>LLM Evaluation Dashboard</h1>
          <p className="muted">Run prompt datasets against models, compare latency, tokens, cost, and accuracy.</p>
        </div>
        <div className="header-meta">
          <span className="pill">API: {import.meta.env.VITE_API_URL || 'http://localhost:8000'}</span>
          <button className="btn secondary" onClick={() => void loadAll()}>Refresh</button>
        </div>
      </header>

      <nav className="tabs">
        <button className={view === 'runs' ? 'tab active' : 'tab'} onClick={() => setView('runs')}>Runs</button>
        <button className={view === 'datasets' ? 'tab active' : 'tab'} onClick={() => setView('datasets')}>Datasets</button>
        {selectedRun && (
          <button className={view === 'run-detail' ? 'tab active' : 'tab'} onClick={() => setView('run-detail')}>
            Run #{selectedRun.id}
          </button>
        )}
      </nav>

      {error && <div className="alert error">{error}</div>}
      {notice && <div className="alert notice">{notice}</div>}
      {loading && <div className="muted">Loading…</div>}

      {view === 'runs' && (
        <div className="grid">
          <section className="card">
            <h2>Create evaluation run</h2>
            <form onSubmit={handleCreateRun} className="form">
              <label>
                Dataset
                <select value={runDatasetId} onChange={(e) => setRunDatasetId(e.target.value ? Number(e.target.value) : '')} required>
                  <option value="">Select a dataset</option>
                  {datasets.map((d) => (
                    <option key={d.id} value={d.id}>#{d.id} — {d.name} ({d.prompts?.length ?? d.prompt_count ?? 0} prompts)</option>
                  ))}
                </select>
              </label>
              <label>
                Models (comma-separated)
                <input value={runModels} onChange={(e) => setRunModels(e.target.value)} placeholder="mock-small,mock-large" />
              </label>
              <label>
                Metrics (comma-separated)
                <input value={runMetrics} onChange={(e) => setRunMetrics(e.target.value)} />
              </label>
              <button className="btn" type="submit">Launch run</button>
              <p className="muted small">Tip: use <code>mock-small,mock-large</code> for no-API-key runs.</p>
            </form>
          </section>

          <section className="card">
            <h2>Runs</h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th><th>Dataset</th><th>Models</th><th>Status</th><th>Created</th><th></th>
                  </tr>
                </thead>
                <tbody>
                  {runs.map((r) => (
                    <tr key={r.id}>
                      <td>#{r.id}</td>
                      <td>{r.dataset_id}</td>
                      <td>{r.models.join(', ')}</td>
                      <td><StatusBadge status={r.status} /></td>
                      <td>{new Date(r.created_at).toLocaleString()}</td>
                      <td><button className="btn small" onClick={() => void openRun(r.id)}>View</button></td>
                    </tr>
                  ))}
                  {runs.length === 0 && (
                    <tr><td colSpan={6} className="muted">No runs yet. Create one.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}

      {view === 'datasets' && (
        <div className="grid">
          <section className="card">
            <h2>Create dataset</h2>
            <form onSubmit={handleCreateDataset} className="form">
              <label>Name<input value={dsName} onChange={(e) => setDsName(e.target.value)} required /></label>
              <label>Description<input value={dsDesc} onChange={(e) => setDsDesc(e.target.value)} /></label>
              <label>
                Prompts (JSON array)
                <textarea value={dsPrompts} onChange={(e) => setDsPrompts(e.target.value)} rows={8} />
              </label>
              <button className="btn" type="submit">Create dataset</button>
            </form>
          </section>

          <section className="card">
            <h2>Datasets</h2>
            <div className="table-wrap">
              <table>
                <thead><tr><th>ID</th><th>Name</th><th>Prompts</th><th>Import CSV/JSON</th></tr></thead>
                <tbody>
                  {datasets.map((d) => (
                    <tr key={d.id}>
                      <td>#{d.id}</td>
                      <td>{d.name}<div className="muted small">{d.description}</div></td>
                      <td>{d.prompts?.length ?? d.prompt_count ?? 0}</td>
                      <td>
                        <input type="file" accept=".csv,.json" onChange={(e) => void handleImport(d.id, e.target.files?.[0] ?? null)} />
                      </td>
                    </tr>
                  ))}
                  {datasets.length === 0 && <tr><td colSpan={4} className="muted">No datasets yet.</td></tr>}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}

      {view === 'run-detail' && selectedRun && (
        <div className="stack">
          <section className="card">
            <div className="card-header">
              <div>
                <h2>Run #{selectedRun.id} <StatusBadge status={selectedRun.status} /></h2>
                <p className="muted">Dataset #{selectedRun.dataset_id} · Models: {selectedRun.models.join(', ')}</p>
                {selectedRun.error && <p className="error-text">Error: {selectedRun.error}</p>}
              </div>
              <div className="actions">
                <a className="btn secondary" href={api.exportRunUrl(selectedRun.id)} target="_blank" rel="noreferrer">Export CSV</a>
                <button className="btn secondary" onClick={() => void openRun(selectedRun.id)}>Refresh run</button>
              </div>
            </div>
          </section>

          <section className="card">
            <h2>Model comparison</h2>
            {summary.length === 0 ? (
              <p className="muted">No results yet.</p>
            ) : (
              <>
                <div className="charts">
                  <div className="chart">
                    <h3>Latency (p50 / p95 ms)</h3>
                    <ResponsiveContainer width="100%" height={260}>
                      <BarChart data={summary}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="model" />
                        <YAxis />
                        <Tooltip formatter={(v: number) => fmtMs(v)} />
                        <Legend />
                        <Bar dataKey="p50_latency_ms" name="p50" fill="#4f8cff" />
                        <Bar dataKey="p95_latency_ms" name="p95" fill="#ff8a5b" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="chart">
                    <h3>Total cost (USD)</h3>
                    <ResponsiveContainer width="100%" height={260}>
                      <BarChart data={summary}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="model" />
                        <YAxis />
                        <Tooltip formatter={(v: number) => fmtUsd(v)} />
                        <Legend />
                        <Bar dataKey="total_cost_usd" name="cost_usd" fill="#34c759" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="chart">
                    <h3>Total tokens</h3>
                    <ResponsiveContainer width="100%" height={260}>
                      <BarChart data={summary}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="model" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="total_input_tokens" name="input" fill="#a78bfa" />
                        <Bar dataKey="total_output_tokens" name="output" fill="#f59e0b" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Model</th><th>Requests</th><th>OK</th><th>Failed</th><th>Avg</th><th>P50</th><th>P95</th><th>Tokens</th><th>Cost</th><th>Exact match</th>
                      </tr>
                    </thead>
                    <tbody>
                      {summary.map((m) => (
                        <tr key={m.model}>
                          <td><strong>{m.model}</strong></td>
                          <td>{m.total_requests}</td>
                          <td>{m.successful_requests}</td>
                          <td>{m.failed_requests}</td>
                          <td>{fmtMs(m.avg_latency_ms)}</td>
                          <td>{fmtMs(m.p50_latency_ms)}</td>
                          <td>{fmtMs(m.p95_latency_ms)}</td>
                          <td>{m.total_tokens}</td>
                          <td>{fmtUsd(m.total_cost_usd)}</td>
                          <td>{m.exact_match_rate === null ? '—' : `${(m.exact_match_rate * 100).toFixed(1)}%`}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </section>

          <section className="card">
            <h2>Results</h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th><th>Prompt</th><th>Model</th><th>Output</th><th>In tok</th><th>Out tok</th><th>Latency</th><th>Cost</th><th>Match</th><th>Error</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedRun.results.map((r) => (
                    <tr key={r.id}>
                      <td>{r.id}</td>
                      <td>{r.prompt_id}</td>
                      <td>{r.model}</td>
                      <td className="output-cell" title={r.output}>{r.output}</td>
                      <td>{r.input_tokens}</td>
                      <td>{r.output_tokens}</td>
                      <td>{fmtMs(r.latency_ms)}</td>
                      <td>{fmtUsd(r.cost_usd)}</td>
                      <td>{r.is_exact_match === null ? '—' : r.is_exact_match ? '✅' : '❌'}</td>
                      <td className="error-text">{r.error ?? ''}</td>
                    </tr>
                  ))}
                  {selectedRun.results.length === 0 && <tr><td colSpan={10} className="muted">No results.</td></tr>}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}

      <footer className="footer muted small">
        API key header: <code>X-API-Key</code> (default dev key: <code>dev-api-key</code>). Django admin: <code>http://localhost:8001/admin/</code>
      </footer>
    </div>
  );
}
