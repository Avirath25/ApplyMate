import React, { useEffect, useState } from 'react';
import { MessageSquareText, Copy, Check, Sparkles } from 'lucide-react';
import { apiClient } from '../api/client';

export function MessagesPage() {
  const [messageText, setMessageText] = useState('');
  const [result, setResult] = useState<any>(null);
  const [editableResponse, setEditableResponse] = useState('');
  const [copied, setCopied] = useState(false);
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const loadHistory = async () => {
    const { data } = await apiClient.get('/messages/history');
    setHistory(data);
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!messageText.trim()) return;
    setLoading(true);
    try {
      const { data } = await apiClient.post('/messages/analyze', { message_text: messageText });
      setResult(data);
      setEditableResponse(data.generated_response || '');
      loadHistory();
    } finally {
      setLoading(false);
    }
  };

  const copyResponse = () => {
    navigator.clipboard.writeText(editableResponse);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Placement Message Assistant</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Paste placement messages from WhatsApp, Telegram, or email to extract requested info and generate a ready-to-send reply.
        </p>
      </div>

      <form onSubmit={handleAnalyze} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <textarea
          rows={4}
          required
          value={messageText}
          onChange={(e) => setMessageText(e.target.value)}
          placeholder="Example: All students interested in Infosys drive (CGPA >= 7.5, no active backlogs) please share your Name, USN, Branch, CGPA and Resume."
          className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
        />
        <button
          type="submit"
          disabled={loading}
          className="px-5 py-2.5 rounded-xl bg-indigo-600 text-white text-sm font-semibold flex items-center gap-2 disabled:opacity-60"
        >
          <Sparkles className="w-4 h-4" /> {loading ? 'Extracting...' : 'Understand Message & Generate Reply'}
        </button>
      </form>

      {result && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base flex items-center gap-2">
              <MessageSquareText className="w-5 h-5 text-indigo-600" /> Prepared Response
            </h2>
            <button onClick={copyResponse} className="px-3 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300 text-xs font-semibold flex items-center gap-1.5">
              {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? 'Copied!' : 'Copy Response'}
            </button>
          </div>

          {result.eligibility && (
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 text-xs">
              <strong>Eligibility Check:</strong> {result.eligibility.status} — {(result.eligibility.reasons || []).join(' ')}
            </div>
          )}

          {result.detected_opportunity && (
            <div className="flex items-center justify-between p-3 rounded-xl bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800 text-xs">
              <span>
                Detected opportunity: <strong>{result.detected_opportunity.company_name}</strong> ({result.detected_opportunity.job_title || 'Placement Role'})
              </span>
              <button
                type="button"
                onClick={async () => {
                  await apiClient.post('/placement-inbox/capture', {
                    message_text: messageText,
                    source: 'manual_submission',
                  });
                  alert('Saved to your Smart Placement Inbox!');
                }}
                className="px-3 py-1.5 rounded-lg bg-indigo-600 text-white font-semibold"
              >
                Save to Placement Inbox
              </button>
            </div>
          )}

          <textarea
            rows={6}
            value={editableResponse}
            onChange={(e) => setEditableResponse(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm font-mono"
          />
        </div>
      )}

      {history.length > 0 && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
          <h2 className="font-semibold text-base">Recent Message History</h2>
          <div className="space-y-2">
            {history.slice(0, 5).map((h) => (
              <div key={h.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs">
                <div className="font-medium truncate">{h.message_text}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
