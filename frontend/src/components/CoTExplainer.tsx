import { useState } from 'react';

interface Props {
  text: string;
}

export function CoTExplainer({ text }: Props) {
  const [open, setOpen] = useState(false);
  return (
    <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg overflow-hidden">
      <button
        className="w-full px-6 py-4 flex items-center justify-between text-left hover:bg-[#1e3a5f]/30 transition-colors"
        onClick={() => setOpen((v) => !v)}
      >
        <span className="text-[#8aa8c8] text-sm uppercase tracking-wider">Chain-of-Thought рассуждение</span>
        <span className="text-[#4a9eff] text-lg">{open ? '−' : '+'}</span>
      </button>
      {open && (
        <div className="px-6 pb-6 text-[#c8d8e8] text-sm leading-relaxed whitespace-pre-wrap border-t border-[#1e3a5f] pt-4">
          {text || 'Объяснение недоступно.'}
        </div>
      )}
    </div>
  );
}
