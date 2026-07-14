import { useState, useRef, DragEvent } from 'react';

interface Props {
  mode: 'document' | 'dialogue' | 'case';
  onDocumentSubmit: (file?: File, text?: string) => void;
  onDialogueSubmit: (turns: { role: string; content: string }[]) => void;
  onCaseSubmit: (files: File[]) => void;
}

export function UploadForm({ mode, onDocumentSubmit, onDialogueSubmit, onCaseSubmit }: Props) {
  const [dragging, setDragging] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [caseFiles, setCaseFiles] = useState<File[]>([]);
  const [text, setText] = useState('');
  const [turns, setTurns] = useState([
    { role: 'user', content: '' },
    { role: 'assistant', content: '' },
  ]);
  const fileRef = useRef<HTMLInputElement>(null);
  const caseFileRef = useRef<HTMLInputElement>(null);

  const ACCEPTED = ['.pdf', '.docx', '.txt', '.md'];
  const isAccepted = (f: File) =>
    ACCEPTED.some((ext) => f.name.toLowerCase().endsWith(ext));

  const handleDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f && isAccepted(f)) setFile(f);
  };

  const handleCaseDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const dropped = Array.from(e.dataTransfer.files).filter(isAccepted);
    setCaseFiles((prev) => [...prev, ...dropped.filter((f) => !prev.some((p) => p.name === f.name))]);
  };

  const handleDocSubmit = () => {
    if (file) onDocumentSubmit(file);
    else if (text.trim()) onDocumentSubmit(undefined, text.trim());
  };

  const handleDialogueSubmit = () => {
    const valid = turns.filter((t) => t.content.trim());
    if (valid.length >= 2) onDialogueSubmit(valid);
  };

  const addTurn = () =>
    setTurns((prev) => [
      ...prev,
      { role: prev[prev.length - 1]?.role === 'user' ? 'assistant' : 'user', content: '' },
    ]);

  if (mode === 'case') {
    return (
      <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg p-6 space-y-4">
        <h2 className="text-[#8aa8c8] text-sm uppercase tracking-wider">Пакет документов по делу</h2>
        <p className="text-[#5a7a9a] text-xs">Загрузите все документы — получите единый вердикт по делу. PDF, TXT, MD.</p>

        <div
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleCaseDrop}
          onClick={() => caseFileRef.current?.click()}
          className={`border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors ${
            dragging ? 'border-[#4a9eff] bg-[#1e3a5f]/20' : 'border-[#1e3a5f] hover:border-[#4a9eff]'
          }`}
        >
          <input
            ref={caseFileRef}
            type="file"
            accept=".pdf,.docx,.txt,.md"
            multiple
            className="hidden"
            onChange={(e) => {
              const added = Array.from(e.target.files || []).filter(isAccepted);
              setCaseFiles((prev) => [...prev, ...added.filter((f) => !prev.some((p) => p.name === f.name))]);
              e.target.value = '';
            }}
          />
          <p className="text-[#5a7a9a]">Перетащите файлы или нажмите для выбора</p>
          <p className="text-[#3a5a7a] text-xs mt-1">PDF, DOCX, TXT, MD · несколько файлов</p>
        </div>

        {caseFiles.length > 0 && (
          <ul className="space-y-1">
            {caseFiles.map((f, i) => (
              <li key={i} className="flex items-center justify-between bg-[#0d1b2e] border border-[#1e3a5f] rounded px-3 py-1.5 text-sm">
                <span className="text-[#c8d8e8]">{f.name}</span>
                <button
                  onClick={() => setCaseFiles((prev) => prev.filter((_, j) => j !== i))}
                  className="text-[#5a7a9a] hover:text-red-400 ml-3 text-xs"
                >
                  ✕
                </button>
              </li>
            ))}
          </ul>
        )}

        <button
          onClick={() => caseFiles.length > 0 && onCaseSubmit(caseFiles)}
          disabled={caseFiles.length === 0}
          className="w-full py-2.5 bg-[#1e3a5f] text-[#4a9eff] border border-[#4a9eff] rounded font-medium text-sm hover:bg-[#2e5a8f] transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
        >
          Оценить дело ({caseFiles.length} {caseFiles.length === 1 ? 'документ' : caseFiles.length < 5 ? 'документа' : 'документов'})
        </button>
      </div>
    );
  }

  if (mode === 'dialogue') {
    return (
      <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg p-6 space-y-4">
        <h2 className="text-[#8aa8c8] text-sm uppercase tracking-wider">Диалог агента</h2>
        {turns.map((turn, i) => (
          <div key={i} className="space-y-1">
            <div className="flex items-center gap-2">
              <select
                value={turn.role}
                onChange={(e) => setTurns((prev) => prev.map((t, j) => j === i ? { ...t, role: e.target.value } : t))}
                className="bg-[#1e3a5f] text-[#8aa8c8] text-xs px-2 py-1 rounded border border-[#2e5a8f]"
              >
                <option value="user">user</option>
                <option value="assistant">assistant</option>
              </select>
              <span className="text-[#5a7a9a] text-xs">Turn {i + 1}</span>
            </div>
            <textarea
              value={turn.content}
              onChange={(e) => setTurns((prev) => prev.map((t, j) => j === i ? { ...t, content: e.target.value } : t))}
              placeholder={turn.role === 'user' ? 'Сообщение пользователя...' : 'Ответ агента...'}
              rows={3}
              className="w-full bg-[#0d1b2e] border border-[#1e3a5f] rounded px-3 py-2 text-sm text-[#e8eaf0] placeholder-[#3a5a7a] focus:outline-none focus:border-[#4a9eff] resize-none"
            />
          </div>
        ))}
        <div className="flex gap-3">
          <button
            onClick={addTurn}
            className="text-sm text-[#4a9eff] border border-[#1e3a5f] px-3 py-1.5 rounded hover:bg-[#1e3a5f] transition-colors"
          >
            + Добавить turn
          </button>
          <button
            onClick={handleDialogueSubmit}
            className="text-sm bg-[#1e3a5f] text-[#4a9eff] border border-[#4a9eff] px-4 py-1.5 rounded hover:bg-[#2e5a8f] transition-colors"
          >
            Оценить диалог
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg p-6 space-y-4">
      <h2 className="text-[#8aa8c8] text-sm uppercase tracking-wider">Загрузить документ</h2>

      {/* Drop zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => fileRef.current?.click()}
        className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
          dragging ? 'border-[#4a9eff] bg-[#1e3a5f]/20' : 'border-[#1e3a5f] hover:border-[#4a9eff]'
        }`}
      >
        <input ref={fileRef} type="file" accept=".pdf,.docx,.txt,.md" className="hidden" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        {file ? (
          <p className="text-[#4a9eff]">{file.name}</p>
        ) : (
          <>
            <p className="text-[#5a7a9a]">Перетащите файл или нажмите для выбора</p>
            <p className="text-[#3a5a7a] text-xs mt-1">PDF, DOCX, TXT, MD · до 10 МБ</p>
          </>
        )}
      </div>

      <div className="text-[#5a7a9a] text-sm text-center">или</div>

      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Вставьте текст документа..."
        rows={6}
        className="w-full bg-[#0d1b2e] border border-[#1e3a5f] rounded px-3 py-2 text-sm text-[#e8eaf0] placeholder-[#3a5a7a] focus:outline-none focus:border-[#4a9eff] resize-none"
      />

      <button
        onClick={handleDocSubmit}
        disabled={!file && !text.trim()}
        className="w-full py-2.5 bg-[#1e3a5f] text-[#4a9eff] border border-[#4a9eff] rounded font-medium text-sm hover:bg-[#2e5a8f] transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
      >
        Оценить документ
      </button>
    </div>
  );
}
