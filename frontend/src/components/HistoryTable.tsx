import { useState, useEffect, useCallback } from 'react';
import { getHistory, HistoryItem } from '../api/client';

const TYPE_LABELS: Record<string, string> = {
  document: 'Документ',
  dialogue: 'Диалог',
  case: 'Дело',
};

const TYPE_COLORS: Record<string, string> = {
  document: 'text-[#4a9eff] bg-[#1e3a5f]',
  dialogue: 'text-purple-400 bg-purple-900/30',
  case: 'text-emerald-400 bg-emerald-900/30',
};

function scoreColor(score: number) {
  if (score >= 7.5) return 'text-green-400';
  if (score >= 5) return 'text-yellow-400';
  return 'text-red-400';
}

export function HistoryTable() {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [filter, setFilter] = useState('');
  const [loading, setLoading] = useState(false);
  const [expanded, setExpanded] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const { items } = await getHistory(filter || undefined);
      setItems(items);
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  return (
    <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg overflow-hidden">
      {/* Toolbar */}
      <div className="flex items-center gap-3 px-5 py-3 border-b border-[#1e3a5f]">
        <span className="text-[#8aa8c8] text-sm uppercase tracking-wider">История оценок</span>
        <div className="flex gap-1 ml-auto">
          {['', 'document', 'dialogue', 'case'].map((t) => (
            <button
              key={t}
              onClick={() => setFilter(t)}
              className={`px-3 py-1 rounded text-xs font-medium transition-colors ${
                filter === t
                  ? 'bg-[#1e3a5f] text-[#4a9eff] border border-[#4a9eff]'
                  : 'text-[#5a7a9a] border border-[#1e3a5f] hover:border-[#4a9eff]'
              }`}
            >
              {t === '' ? 'Все' : TYPE_LABELS[t]}
            </button>
          ))}
        </div>
        <button
          onClick={load}
          disabled={loading}
          className="text-[#5a7a9a] hover:text-[#4a9eff] text-xs border border-[#1e3a5f] px-2 py-1 rounded transition-colors disabled:opacity-40"
        >
          {loading ? '...' : '↻'}
        </button>
      </div>

      {/* Table */}
      {items.length === 0 ? (
        <div className="px-5 py-10 text-center text-[#5a7a9a] text-sm">
          {loading ? 'Загрузка...' : 'Оценок пока нет'}
        </div>
      ) : (
        <div className="divide-y divide-[#1e3a5f]">
          {items.map((item) => (
            <div key={item.id}>
              <div
                className="flex items-center gap-4 px-5 py-3 hover:bg-[#0d1b2e] cursor-pointer transition-colors"
                onClick={() => setExpanded(expanded === item.id ? null : item.id)}
              >
                <span className="text-[#5a7a9a] text-xs w-32 shrink-0">{item.created_at}</span>
                <span className={`text-xs px-2 py-0.5 rounded font-medium w-20 text-center shrink-0 ${TYPE_COLORS[item.eval_type] || ''}`}>
                  {TYPE_LABELS[item.eval_type] || item.eval_type}
                </span>
                <span className="text-[#c8d8e8] text-sm flex-1 truncate">{item.doc_name}</span>
                <span className={`text-lg font-bold shrink-0 ${scoreColor(item.total_score)}`}>
                  {item.total_score.toFixed(1)}
                </span>
                <span className="text-[#5a7a9a] text-xs ml-1">{expanded === item.id ? '▲' : '▼'}</span>
              </div>

              {/* Expanded row */}
              {expanded === item.id && (
                <div className="px-5 pb-4 bg-[#0d1b2e] space-y-3">
                  <p className="text-[#c8d8e8] text-sm italic">"{item.verdict}"</p>
                  {Object.keys(item.scores).length > 0 && (
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(item.scores).map(([k, v]) => (
                        <span key={k} className="text-xs bg-[#1e3a5f] text-[#8aa8c8] px-2 py-1 rounded">
                          {k}: <span className={scoreColor(v)}>{v}</span>
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
