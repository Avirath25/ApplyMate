import React, { useEffect, useState } from 'react';
import { Bot, Send, Trash2 } from 'lucide-react';
import { apiClient } from '../api/client';

const QUICK_PROMPTS = [
  'What is my CGPA and USN?',
  'What skills have I saved?',
  'Which resume is my default?',
  'What information is missing from my profile?',
  'Prepare my placement information',
];

export function AssistantPage() {
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  const loadHistory = async () => {
    const { data } = await apiClient.get('/assistant/history');
    setMessages(data);
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const sendMessage = async (text: string) => {
    if (!text.trim() || sending) return;
    setSending(true);
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: text }]);
    try {
      const { data } = await apiClient.post('/assistant/chat', { message: text });
      setMessages((prev) => [...prev, { role: 'assistant', content: data.reply }]);
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(input);
  };

  const clearHistory = async () => {
    await apiClient.delete('/assistant/history');
    setMessages([]);
  };

  return (
    <div className="space-y-4 h-[calc(100vh-9rem)] flex flex-col">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Bot className="w-6 h-6 text-indigo-600" /> AI Student Assistant
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Ask about your saved profile, eligibility, resumes, or paste placement messages.
          </p>
        </div>
        {messages.length > 0 && (
          <button onClick={clearHistory} className="px-3 py-1.5 rounded-xl text-xs text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 flex items-center gap-1">
            <Trash2 className="w-3.5 h-3.5" /> Clear Chat
          </button>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        {QUICK_PROMPTS.map((q) => (
          <button
            key={q}
            onClick={() => sendMessage(q)}
            className="px-3 py-1.5 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300 text-xs font-medium hover:bg-indigo-100"
          >
            {q}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 space-y-3">
        {messages.length === 0 ? (
          <div className="h-full flex items-center justify-center text-sm text-slate-500">
            Ask a question or click one of the quick prompts above to begin.
          </div>
        ) : (
          messages.map((m, idx) => (
            <div key={idx} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[80%] px-4 py-2.5 rounded-2xl text-sm whitespace-pre-wrap ${
                  m.role === 'user'
                    ? 'bg-indigo-600 text-white'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-slate-100'
                }`}
              >
                {m.content}
              </div>
            </div>
          ))
        )}
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask ApplyMate anything about your profile or placement..."
          className="flex-1 px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        />
        <button
          type="submit"
          disabled={sending}
          className="px-5 py-3 rounded-xl bg-indigo-600 text-white font-semibold text-sm flex items-center gap-2 disabled:opacity-60"
        >
          <Send className="w-4 h-4" /> Send
        </button>
      </form>
    </div>
  );
}
