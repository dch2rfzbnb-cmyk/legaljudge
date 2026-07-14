import { useState, useRef, useEffect, KeyboardEvent, DragEvent } from 'react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

const API = 'http://localhost:8000';
const ACCEPTED = ['.pdf', '.docx', '.txt', '.md'];
const isAccepted = (f: File) => ACCEPTED.some((ext) => f.name.toLowerCase().endsWith(ext));

// ── Tiny inline markdown renderer ──────────────────────────────────────────
function renderInline(text: string): (JSX.Element | string)[] {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**'))
      return <strong key={i} className="font-semibold text-[#c8d8e8]">{part.slice(2, -2)}</strong>;
    if (part.startsWith('`') && part.endsWith('`'))
      return <code key={i} className="bg-[#1a2d45] px-1 rounded text-[#4a9eff] text-xs font-mono">{part.slice(1, -1)}</code>;
    return part;
  });
}

function MarkdownText({ text }: { text: string }) {
  const lines = text.split('\n');
  const elements: JSX.Element[] = [];
  let listBuf: string[] = [];

  const flushList = (key: string) => {
    if (listBuf.length === 0) return;
    elements.push(
      <ul key={key} className="list-disc ml-5 space-y-0.5 my-1">
        {listBuf.map((item, i) => (
          <li key={i} className="text-[#c8d8e8] text-sm">{renderInline(item)}</li>
        ))}
      </ul>
    );
    listBuf = [];
  };

  lines.forEach((line, i) => {
    if (line.startsWith('### ')) {
      flushList(`l${i}`);
      elements.push(<h4 key={i} className="font-semibold text-[#8aa8c8] text-sm mt-3 mb-0.5">{line.slice(4)}</h4>);
    } else if (line.startsWith('## ')) {
      flushList(`l${i}`);
      elements.push(<h3 key={i} className="font-bold text-[#a8c4e0] text-base mt-4 mb-1">{line.slice(3)}</h3>);
    } else if (line.startsWith('# ')) {
      flushList(`l${i}`);
      elements.push(<h2 key={i} className="font-bold text-[#c8d8e8] text-lg mt-4 mb-1">{line.slice(2)}</h2>);
    } else if (line.startsWith('- ') || line.startsWith('* ')) {
      listBuf.push(line.slice(2));
    } else if (line.trim() === '') {
      flushList(`l${i}`);
      elements.push(<div key={i} className="h-2" />);
    } else {
      flushList(`l${i}`);
      elements.push(<p key={i} className="text-[#c8d8e8] text-sm leading-relaxed">{renderInline(line)}</p>);
    }
  });
  flushList('end');

  return <div>{elements}</div>;
}
// ───────────────────────────────────────────────────────────────────────────

export function ChatWindow() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionDocs, setSessionDocs] = useState<string[]>([]);
  const [pendingFiles, setPendingFiles] = useState<File[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [isCreating, setIsCreating] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState('');

  const fileRef = useRef<HTMLInputElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const addFiles = (files: File[]) => {
    const valid = files.filter(isAccepted);
    setPendingFiles((prev) => [...prev, ...valid.filter((f) => !prev.some((p) => p.name === f.name))]);
  };

  const handleDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    addFiles(Array.from(e.dataTransfer.files));
  };

  const startSession = async () => {
    setIsCreating(true);
    setError('');
    try {
      const form = new FormData();
      pendingFiles.forEach((f) => form.append('files', f));
      const res = await fetch(`${API}/chat/session`, { method: 'POST', body: form });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setSessionId(data.session_id);
      setSessionDocs(data.documents || []);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Не удалось создать сессию');
    } finally {
      setIsCreating(false);
    }
  };

  const sendMessage = async () => {
    if (!input.trim() || !sessionId || isStreaming) return;
    const content = input.trim();
    setInput('');
    setError('');
    setMessages((prev) => [...prev, { role: 'user', content }]);
    setMessages((prev) => [...prev, { role: 'assistant', content: '' }]);
    setIsStreaming(true);

    try {
      const res = await fetch(`${API}/chat/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, content }),
      });

      if (!res.ok) throw new Error(await res.text());

      const reader = res.body!.getReader();
      const decoder = new TextDecoder();
      let buf = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const lines = buf.split('\n');
        buf = lines.pop() ?? '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          try {
            const event = JSON.parse(line.slice(6));
            if (event.type === 'token') {
              setMessages((prev) => {
                const updated = [...prev];
                updated[updated.length - 1] = {
                  ...updated[updated.length - 1],
                  content: updated[updated.length - 1].content + event.content,
                };
                return updated;
              });
            } else if (event.type === 'error') {
              setError(event.content);
            }
          } catch { /* ignore malformed chunk */ }
        }
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Ошибка соединения');
      // Remove empty assistant bubble on failure
      setMessages((prev) => prev[prev.length - 1]?.content === '' ? prev.slice(0, -1) : prev);
    } finally {
      setIsStreaming(false);
    }
  };

  const handleKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // ── Start screen ───────────────────────────────────────────────────────
  if (!sessionId) {
    return (
      <div className="space-y-6">
        <div className="bg-[#0a1628] border border-[#1e3a5f] rounded-lg p-6 space-y-4">
          <h2 className="text-[#8aa8c8] text-sm uppercase tracking-wider">Загрузите документы (необязательно)</h2>
          <p className="text-[#5a7a9a] text-xs">
            Прикрепите договоры, иски, отзывы — ассистент будет использовать их как контекст при ответах.
            Можно начать и без документов.
          </p>

          <div
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileRef.current?.click()}
            className={`border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors ${
              dragging ? 'border-[#4a9eff] bg-[#1e3a5f]/20' : 'border-[#1e3a5f] hover:border-[#4a9eff]'
            }`}
          >
            <input
              ref={fileRef}
              type="file"
              multiple
              accept=".pdf,.docx,.txt,.md"
              className="hidden"
              onChange={(e) => { addFiles(Array.from(e.target.files || [])); e.target.value = ''; }}
            />
            <p className="text-[#5a7a9a]">Перетащите файлы или нажмите для выбора</p>
            <p className="text-[#3a5a7a] text-xs mt-1">PDF, DOCX, TXT, MD</p>
          </div>

          {pendingFiles.length > 0 && (
            <ul className="space-y-1">
              {pendingFiles.map((f, i) => (
                <li key={i} className="flex items-center justify-between bg-[#0d1b2e] border border-[#1e3a5f] rounded px-3 py-1.5 text-sm">
                  <span className="text-[#c8d8e8]">{f.name}</span>
                  <button
                    onClick={() => setPendingFiles((prev) => prev.filter((_, j) => j !== i))}
                    className="text-[#5a7a9a] hover:text-red-400 ml-3 text-xs"
                  >✕</button>
                </li>
              ))}
            </ul>
          )}

          {error && (
            <div className="text-red-400 bg-red-900/20 border border-red-800 px-3 py-2 rounded text-sm">{error}</div>
          )}

          <button
            onClick={startSession}
            disabled={isCreating}
            className="w-full py-2.5 bg-[#1e3a5f] text-[#4a9eff] border border-[#4a9eff] rounded font-medium text-sm hover:bg-[#2e5a8f] transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {isCreating
              ? 'Создание сессии...'
              : pendingFiles.length > 0
                ? `Начать с ${pendingFiles.length} ${pendingFiles.length === 1 ? 'документом' : 'документами'}`
                : 'Начать без документов'}
          </button>
        </div>
      </div>
    );
  }

  // ── Chat screen ────────────────────────────────────────────────────────
  return (
    <div className="flex flex-col h-[calc(100vh-140px)]">
      {/* Session info bar */}
      {sessionDocs.length > 0 && (
        <div className="flex items-center gap-2 px-4 py-2 bg-[#0a1628] border border-[#1e3a5f] rounded-lg mb-3 flex-wrap">
          <span className="text-[#5a7a9a] text-xs">Контекст:</span>
          {sessionDocs.map((name, i) => (
            <span key={i} className="text-xs bg-[#1e3a5f] text-[#4a9eff] px-2 py-0.5 rounded">{name}</span>
          ))}
          <button
            onClick={() => { setSessionId(null); setSessionDocs([]); setMessages([]); setPendingFiles([]); }}
            className="ml-auto text-xs text-[#5a7a9a] hover:text-red-400"
          >
            Новая сессия
          </button>
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 pr-1 pb-2">
        {messages.length === 0 && (
          <div className="text-center text-[#3a5a7a] text-sm mt-12 space-y-2">
            <p>Задайте вопрос или попросите составить документ</p>
            <p className="text-xs">Например: «Составь возражения на иск», «Объясни, что такое зачёт по ст. 410 ГК»</p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div
              className={`max-w-[85%] rounded-lg px-4 py-3 ${
                msg.role === 'user'
                  ? 'bg-[#1e3a5f] text-[#e8eaf0] text-sm'
                  : 'bg-[#0a1628] border border-[#1e3a5f] text-[#c8d8e8]'
              }`}
            >
              {msg.role === 'user' ? (
                <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
              ) : msg.content === '' && isStreaming ? (
                <div className="flex gap-1 py-1">
                  <div className="w-1.5 h-1.5 bg-[#4a9eff] rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                  <div className="w-1.5 h-1.5 bg-[#4a9eff] rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                  <div className="w-1.5 h-1.5 bg-[#4a9eff] rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                </div>
              ) : (
                <MarkdownText text={msg.content} />
              )}
            </div>
          </div>
        ))}

        <div ref={bottomRef} />
      </div>

      {/* Error */}
      {error && (
        <div className="text-red-400 bg-red-900/20 border border-red-800 px-3 py-2 rounded text-sm mb-2">{error}</div>
      )}

      {/* Input */}
      <div className="flex gap-2 pt-3 border-t border-[#1e3a5f]">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Введите сообщение... (Enter — отправить, Shift+Enter — новая строка)"
          rows={3}
          disabled={isStreaming}
          className="flex-1 bg-[#0d1b2e] border border-[#1e3a5f] rounded px-3 py-2 text-sm text-[#e8eaf0] placeholder-[#3a5a7a] focus:outline-none focus:border-[#4a9eff] resize-none disabled:opacity-50"
        />
        <button
          onClick={sendMessage}
          disabled={!input.trim() || isStreaming}
          className="px-4 bg-[#1e3a5f] text-[#4a9eff] border border-[#4a9eff] rounded font-medium text-sm hover:bg-[#2e5a8f] transition-colors disabled:opacity-40 disabled:cursor-not-allowed self-end py-2"
        >
          {isStreaming ? '...' : 'Отправить'}
        </button>
      </div>
    </div>
  );
}
