import type { Dataset, Run, RunDetail } from './types';

const API_URL = (import.meta.env.VITE_API_URL as string | undefined) || 'http://localhost:8000';
const API_KEY = (import.meta.env.VITE_API_KEY as string | undefined) || 'dev-api-key';

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set('X-API-Key', API_KEY);
  if (!(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  const res = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed (${res.status})`);
  }
  if (res.status === 204) return undefined as T;
  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) return (await res.json()) as T;
  return (await res.text()) as unknown as T;
}

export const api = {
  listDatasets: () => request<Dataset[]>('/datasets'),
  createDataset: (payload: { name: string; description: string; prompts: { text: string; category: string; expected: string | null }[] }) =>
    request<Dataset>('/datasets', { method: 'POST', body: JSON.stringify(payload) }),
  importPrompts: async (datasetId: number, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<Dataset>(`/datasets/${datasetId}/import`, { method: 'POST', body: form });
  },
  listRuns: () => request<Run[]>('/runs'),
  getRun: (id: number) => request<RunDetail>(`/runs/${id}`),
  createRun: (payload: { dataset_id: number; models: string[]; metrics: string[] }) =>
    request<Run>('/runs', { method: 'POST', body: JSON.stringify(payload) }),
  exportRunUrl: (id: number) => `${API_URL}/runs/${id}/export`,
  apiKey: () => API_KEY,
};
