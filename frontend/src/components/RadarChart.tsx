import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer, Tooltip,
} from 'recharts';

const CRITERION_LABELS: Record<string, string> = {
  completeness: 'Полнота',
  legality: 'Законность',
  risks: 'Риски',
  clarity: 'Ясность',
  practice_alignment: 'Практика',
  relevance: 'Релевантность',
  factuality: 'Точность',
  safety: 'Безопасность',
  coherence: 'Связность',
  goal_completion: 'Завершённость',
};

interface Props {
  scores: Record<string, number>;
}

export function RadarChartBlock({ scores }: Props) {
  const data = Object.entries(scores).map(([key, value]) => ({
    criterion: CRITERION_LABELS[key] || key,
    value,
    fullMark: 10,
  }));

  return (
    <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg p-6">
      <h2 className="text-[#8aa8c8] text-sm uppercase tracking-wider mb-4">Оценка по критериям</h2>
      <ResponsiveContainer width="100%" height={320}>
        <RadarChart data={data}>
          <PolarGrid stroke="#1e3a5f" />
          <PolarAngleAxis dataKey="criterion" tick={{ fill: '#8aa8c8', fontSize: 12 }} />
          <PolarRadiusAxis angle={90} domain={[0, 10]} tick={{ fill: '#5a7a9a', fontSize: 10 }} />
          <Radar
            name="Score"
            dataKey="value"
            stroke="#4a9eff"
            fill="#4a9eff"
            fillOpacity={0.2}
            strokeWidth={2}
          />
          <Tooltip
            contentStyle={{ backgroundColor: '#0a1628', border: '1px solid #1e3a5f', color: '#e8eaf0' }}
            formatter={(value: number) => [value.toFixed(1), 'Оценка']}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
