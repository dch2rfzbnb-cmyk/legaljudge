interface Props {
  score: number;
  verdict: string;
  recommendedActions: string[];
  documentsCount: number;
}

function scoreColor(score: number) {
  if (score >= 7.5) return { bg: 'bg-green-900/30', border: 'border-green-700', text: 'text-green-400' };
  if (score >= 5) return { bg: 'bg-yellow-900/30', border: 'border-yellow-700', text: 'text-yellow-400' };
  return { bg: 'bg-red-900/30', border: 'border-red-700', text: 'text-red-400' };
}

export function CaseVerdict({ score, verdict, recommendedActions, documentsCount }: Props) {
  const colors = scoreColor(score);
  return (
    <div className="space-y-4">
      <div className={`${colors.bg} border ${colors.border} rounded-lg p-6 flex items-center gap-6`}>
        <div className="text-center">
          <div className={`text-5xl font-bold ${colors.text}`}>{score.toFixed(1)}</div>
          <div className="text-[#5a7a9a] text-xs mt-1">из 10</div>
        </div>
        <div className="flex-1">
          <div className="flex items-center gap-3 mb-1">
            <div className="text-[#8aa8c8] text-sm uppercase tracking-wider">Вердикт по делу</div>
            <span className="text-xs text-[#5a7a9a] bg-[#1e3a5f] px-2 py-0.5 rounded">
              {documentsCount} {documentsCount === 1 ? 'документ' : documentsCount < 5 ? 'документа' : 'документов'}
            </span>
          </div>
          <div className="text-[#e8eaf0] text-lg font-medium">{verdict}</div>
        </div>
      </div>

      {recommendedActions.length > 0 && (
        <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg p-5">
          <div className="text-[#8aa8c8] text-sm uppercase tracking-wider mb-3">Рекомендуемые действия</div>
          <ol className="space-y-2">
            {recommendedActions.map((action, i) => (
              <li key={i} className="flex gap-3 text-sm text-[#c8d8e8]">
                <span className="text-[#4a9eff] font-medium shrink-0">{i + 1}.</span>
                <span>{action}</span>
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}
