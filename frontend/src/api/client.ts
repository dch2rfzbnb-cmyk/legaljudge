import axios from 'axios';

const api = axios.create({ baseURL: 'http://localhost:8000' });

export async function evaluateDocument(file?: File, text?: string) {
  const form = new FormData();
  if (file) form.append('file', file);
  if (text) form.append('text', text);
  const { data } = await api.post('/evaluate/document', form);
  return data as { task_id: string; status: string };
}

export async function evaluateCase(files: File[]) {
  const form = new FormData();
  files.forEach((f) => form.append('files', f));
  const { data } = await api.post('/evaluate/case', form);
  return data as { task_id: string; status: string };
}

export async function evaluateDialogue(turns: { role: string; content: string }[]) {
  const { data } = await api.post('/evaluate/dialogue', { turns });
  return data as { task_id: string; status: string };
}

export interface HistoryItem {
  id: string;
  doc_name: string;
  eval_type: 'document' | 'dialogue' | 'case';
  total_score: number;
  verdict: string;
  scores: Record<string, number>;
  created_at: string;
}

export async function getHistory(evalType?: string) {
  const params = evalType ? `?eval_type=${evalType}` : '';
  const { data } = await api.get(`/history${params}`);
  return data as { items: HistoryItem[]; total: number };
}

export async function getResult(taskId: string) {
  const { data } = await api.get(`/result/${taskId}`);
  return data as {
    task_id: string;
    status: 'processing' | 'completed' | 'failed';
    result?: EvalResult;
  };
}

export interface EvalResult {
  scores: Record<string, number>;
  remarks: Remark[];
  chain_of_thought: string;
  verdict: string;
  total_score: number;
  model_used: string;
  recommended_actions?: string[];
}

export interface Remark {
  criterion: string;
  text: string;
  location?: string;
  norm_ref?: string;
  turn_index?: number;
  severity?: string;
}
