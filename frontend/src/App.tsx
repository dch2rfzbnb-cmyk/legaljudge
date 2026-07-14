import { useState, useCallback } from 'react';
import { UploadForm } from './components/UploadForm';
import { RadarChartBlock } from './components/RadarChart';
import { Remarks } from './components/Remarks';
import { CoTExplainer } from './components/CoTExplainer';
import { Verdict } from './components/Verdict';
import { evaluateDocument, evaluateDialogue, evaluateCase, getResult, EvalResult } from './api/client';
import { CaseVerdict } from './components/CaseVerdict';
import { HistoryTable } from './components/HistoryTable';
import { ChatWindow } from './components/ChatWindow';

type Product = 'judge' | 'chat';
type Mode = 'document' | 'dialogue' | 'case' | 'history';
type Status = 'idle' | 'uploading' | 'processing' | 'done' | 'error';

export default function App() {
  const [product, setProduct] = useState<Product>('judge');
  const [mode, setMode] = useState<Mode>('document');
  const [status, setStatus] = useState<Status>('idle');
  const [result, setResult] = useState<EvalResult | null>(null);
  const [error, setError] = useState('');

  const poll = useCallback(async (taskId: string) => {
    setStatus('processing');
    const interval = setInterval(async () => {
      try {
        const res = await getResult(taskId);
        if (res.status === 'completed' && res.result) {
          clearInterval(interval);
          setResult(res.result);
          setStatus('done');
        } else if (res.status === 'failed') {
          clearInterval(interval);
          setError('Ошибка при обработке. Попробуйте ещё раз.');
          setStatus('error');
        }
      } catch {
        clearInterval(interval);
        setStatus('error');
        setError('Ошибка соединения с сервером');
      }
    }, 2000);
  }, []);

  const handleDocumentSubmit = async (file?: File, text?: string) => {
    try {
      setStatus('uploading');
      setError('');
      const { task_id } = await evaluateDocument(file, text);
      await poll(task_id);
    } catch {
      setStatus('error');
      setError('Не удалось отправить документ');
    }
  };

  const handleDialogueSubmit = async (turns: { role: string; content: string }[]) => {
    try {
      setStatus('uploading');
      setError('');
      const { task_id } = await evaluateDialogue(turns);
      await poll(task_id);
    } catch {
      setStatus('error');
      setError('Не удалось отправить диалог');
    }
  };

  const handleCaseSubmit = async (files: File[]) => {
    try {
      setStatus('uploading');
      setError('');
      const { task_id } = await evaluateCase(files);
      await poll(task_id);
    } catch {
      setStatus('error');
      setError('Не удалось отправить документы');
    }
  };

  return (
    <div className="min-h-screen bg-[#0d1b2e] text-[#e8eaf0] font-sans">
      {/* Header */}
      <header className="border-b border-[#1e3a5f] bg-[#0a1628] px-8 py-4 flex items-center gap-6">
        <div className="text-[#4a9eff] font-bold text-xl tracking-tight">LegalAI</div>
        <nav className="flex gap-1">
          {([
            { id: 'judge', label: 'LegalJudge' },
            { id: 'chat', label: 'Юр. ассистент' },
          ] as { id: Product; label: string }[]).map(({ id, label }) => (
            <button
              key={id}
              onClick={() => setProduct(id)}
              className={`px-4 py-1.5 rounded text-sm font-medium transition-colors ${
                product === id
                  ? 'bg-[#1e3a5f] text-[#4a9eff] border border-[#4a9eff]'
                  : 'text-[#5a7a9a] hover:text-[#8aa8c8]'
              }`}
            >
              {label}
            </button>
          ))}
        </nav>
        <div className="text-[#3a5a7a] text-xs ml-auto">
          {product === 'judge' ? 'AI-оценка юридических документов' : 'Чат-ассистент по российскому праву'}
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8 space-y-8">
        {/* ── Chat product ── */}
        {product === 'chat' && <ChatWindow />}

        {/* ── Judge product ── */}
        {product === 'judge' && (<>
        {/* Mode switcher */}
        <div className="flex gap-2">
          {(['document', 'dialogue', 'case', 'history'] as Mode[]).map((m) => (
            <button
              key={m}
              onClick={() => { setMode(m); setStatus('idle'); setResult(null); }}
              className={`px-4 py-2 rounded text-sm font-medium transition-colors ${
                mode === m
                  ? 'bg-[#1e3a5f] text-[#4a9eff] border border-[#4a9eff]'
                  : 'bg-[#0a1628] text-[#5a7a9a] border border-[#1e3a5f] hover:border-[#4a9eff]'
              }`}
            >
              {m === 'document' ? 'Документ' : m === 'case' ? 'Дело (пакет)' : m === 'history' ? 'История' : 'Диалог агента'}
            </button>
          ))}
        </div>

        {/* History view */}
        {mode === 'history' && <HistoryTable />}

        {/* Upload form */}
        {mode !== 'history' && (status === 'idle' || status === 'error') ? (
          <UploadForm
            mode={mode}
            onDocumentSubmit={handleDocumentSubmit}
            onDialogueSubmit={handleDialogueSubmit}
            onCaseSubmit={handleCaseSubmit}
          />
        ) : null}

        {/* Status */}
        {mode !== 'history' && (status === 'uploading' || status === 'processing') && (
          <div className="flex items-center gap-3 text-[#4a9eff]">
            <div className="w-4 h-4 border-2 border-[#4a9eff] border-t-transparent rounded-full animate-spin" />
            <span>{status === 'uploading' ? 'Отправка...' : 'Анализ документа...'}</span>
          </div>
        )}

        {mode !== 'history' && error && (
          <div className="text-red-400 bg-red-900/20 border border-red-800 px-4 py-3 rounded">
            {error}
          </div>
        )}

        {/* Results */}
        {mode !== 'history' && result && status === 'done' && (
          <div className="space-y-6">
            {mode === 'case' ? (
              <CaseVerdict
                score={result.total_score}
                verdict={result.verdict}
                recommendedActions={result.recommended_actions || []}
                documentsCount={Object.keys(result.scores).length}
              />
            ) : (
              <Verdict score={result.total_score} verdict={result.verdict} />
            )}
            <RadarChartBlock scores={result.scores} />
            <Remarks remarks={result.remarks} />
            <CoTExplainer text={result.chain_of_thought} />
          </div>
        )}
        </>)}
      </main>
    </div>
  );
}
