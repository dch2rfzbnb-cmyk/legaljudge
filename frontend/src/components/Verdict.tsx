interface Props {
  score: number;
  verdict: string;
}

function scoreColor(score: number) {
  if (score >= 7.5) return { bg: 'bg-green-900/30', border: 'border-green-700', text: 'text-green-400' };
  if (score >= 5) return { bg: 'bg-yellow-900/30', border: 'border-yellow-700', text: 'text-yellow-400' };
  return { bg: 'bg-red-900/30', border: 'border-red-700', text: 'text-red-400' };
}

export function Verdict({ score, verdict }: Props) {
  const colors = scoreColor(score);
  return (
    <div className={`${colors.bg} border ${colors.border} rounded-lg p-6 flex items-center gap-6`}>
      <div className="text-center">
        <div className={`text-5xl font-bold ${colors.text}`}>{score.toFixed(1)}</div>
        <div className="text-[#5a7a9a] text-xs mt-1">из 10</div>
      </div>
      <div>
        <div className="text-[#8aa8c8] text-sm uppercase tracking-wider mb-1">Вердикт</div>
        <div className="text-[#e8eaf0] text-lg font-medium">{verdict}</div>
      </div>
    </div>
  );
}
