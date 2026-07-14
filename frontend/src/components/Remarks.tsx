import { Remark } from '../api/client';

const SEVERITY_COLORS: Record<string, string> = {
  high: 'text-red-400 border-red-800',
  medium: 'text-yellow-400 border-yellow-800',
  low: 'text-blue-400 border-blue-800',
};

const CRITERION_LABELS: Record<string, string> = {
  completeness: 'Полнота', legality: 'Законность', risks: 'Риски',
  clarity: 'Ясность', practice_alignment: 'Практика',
  relevance: 'Релевантность', factuality: 'Точность',
  safety: 'Безопасность', coherence: 'Связность', goal_completion: 'Завершённость',
};

interface Props {
  remarks: Remark[];
}

export function Remarks({ remarks }: Props) {
  if (!remarks.length) {
    return (
      <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg p-6 text-[#5a7a9a]">
        Замечаний не найдено.
      </div>
    );
  }

  return (
    <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg p-6">
      <h2 className="text-[#8aa8c8] text-sm uppercase tracking-wider mb-4">
        Замечания ({remarks.length})
      </h2>
      <ul className="space-y-3">
        {remarks.map((r, i) => {
          const severity = r.severity || 'medium';
          const colors = SEVERITY_COLORS[severity] || SEVERITY_COLORS.medium;
          return (
            <li key={i} className={`border-l-2 pl-4 py-1 ${colors}`}>
              <div className="flex items-center gap-2 mb-1">
                <span className="text-xs bg-[#1e3a5f] text-[#8aa8c8] px-2 py-0.5 rounded">
                  {CRITERION_LABELS[r.criterion] || r.criterion}
                </span>
                {r.location && (
                  <span className="text-xs text-[#5a7a9a]">{r.location}</span>
                )}
                {r.turn_index !== undefined && (
                  <span className="text-xs text-[#5a7a9a]">Turn {r.turn_index}</span>
                )}
              </div>
              <p className="text-[#e8eaf0] text-sm">{r.text}</p>
              {r.norm_ref && (
                <p className="text-[#5a7a9a] text-xs mt-1">{r.norm_ref}</p>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
