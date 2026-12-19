import React, { useEffect, useState } from 'react';
import { Zap, ExternalLink, PlusCircle, CheckCircle2, AlertTriangle, XCircle, Trash2 } from 'lucide-react';
import { apiClient } from '../api/client';

export function SmartApplyPage() {
  const [url, setUrl] = useState('');
  const [rawText, setRawText] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [opportunities, setOpportunities] = useState<any[]>([]);
  const [feedback, setFeedback] = useState('');

  const loadOpps = async () => {
    const { data } = await apiClient.get('/opportunities');
    setOpportunities(data);
  };

  useEffect(() => {
    loadOpps();
  }, []);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setAnalyzing(true);
    setFeedback('');
    try {
      await apiClient.post('/opportunities/analyze-url', {
        url: url.trim(),
        raw_text: rawText.trim() || undefined,
      });
      setUrl('');
      setRawText('');
      setFeedback('Opportunity analyzed and checked against your profile!');
      loadOpps();
    } catch (err: any) {
      setFeedback(err.response?.data?.detail || 'Failed to analyze URL.');
    } finally {
      setAnalyzing(false);
    }
  };

  const trackApplication = async (opp: any) => {
    await apiClient.post('/applications', {
      company_name: opp.company_name,
      job_title: opp.job_title,
      application_url: opp.application_url,
      deadline: opp.deadline,
      status: 'Ready to Apply',
      notes: `Eligibility: ${opp.eligibility?.status}`,
    });
    setFeedback(`Added "${opp.company_name}" to My Applications tracker!`);
  };

  const deleteOpp = async (id: string) => {
    await apiClient.delete(`/opportunities/${id}`);
    loadOpps();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Smart Apply – Placement Link Assistant</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Paste any placement or job link to extract requirements, check eligibility, and prepare your application.
        </p>
      </div>

      <form onSubmit={handleAnalyze} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <div>
          <label className="block text-xs font-medium mb-1">Application or Career Page URL</label>
          <input
            type="url"
            required
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://docs.google.com/forms/... or https://company.com/careers/..."
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">
            Optional: Paste job description or WhatsApp text (helpful if the link requires login)
          </label>
          <textarea
            rows={3}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="e.g., Minimum CGPA 7.5, no active backlogs, 2026 batch CSE/ISE..."
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={analyzing}
          className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold flex items-center gap-2 disabled:opacity-60"
        >
          <Zap className="w-4 h-4" /> {analyzing ? 'Analyzing...' : 'Analyze Link & Check Eligibility'}
        </button>
        {feedback && <p className="text-sm text-indigo-600 dark:text-indigo-400 font-medium">{feedback}</p>}
      </form>

      <div className="space-y-4">
        {opportunities.map((opp) => (
          <div key={opp.id} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
              <div>
                <h3 className="font-bold text-lg">{opp.company_name}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-300">{opp.job_title}</p>
              </div>
              <EligibilityBadge status={opp.eligibility?.status} />
            </div>

            {opp.fetch_warning && (
              <p className="text-xs text-amber-600 dark:text-amber-400">{opp.fetch_warning}</p>
            )}

            <div className="flex flex-wrap gap-3 text-xs text-slate-600 dark:text-slate-400">
              {opp.min_cgpa !== null && opp.min_cgpa !== undefined && <span>Min CGPA: <strong>{opp.min_cgpa}</strong></span>}
              {opp.max_backlogs !== null && opp.max_backlogs !== undefined && <span>Max Backlogs: <strong>{opp.max_backlogs}</strong></span>}
              {opp.graduation_year && <span>Batch: <strong>{opp.graduation_year}</strong></span>}
              {opp.salary_stipend && <span>CTC/Stipend: <strong>{opp.salary_stipend}</strong></span>}
            </div>

            {opp.eligibility?.reasons?.length > 0 && (
              <ul className="text-xs space-y-1 bg-slate-50 dark:bg-slate-800/60 p-3 rounded-xl">
                {opp.eligibility.reasons.map((r: string, idx: number) => (
                  <li key={idx}>• {r}</li>
                ))}
              </ul>
            )}

            <div className="flex flex-wrap gap-2 pt-2">
              {opp.application_url && (
                <a
                  href={opp.application_url}
                  target="_blank"
                  rel="noreferrer"
                  className="px-3.5 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold flex items-center gap-1.5"
                >
                  <ExternalLink className="w-3.5 h-3.5" /> Open Application
                </a>
              )}
              <button
                onClick={() => trackApplication(opp)}
                className="px-3.5 py-2 rounded-xl border border-indigo-600 text-indigo-600 text-xs font-semibold flex items-center gap-1.5"
              >
                <PlusCircle className="w-3.5 h-3.5" /> Track in My Applications
              </button>
              <button
                onClick={() => deleteOpp(opp.id)}
                className="px-3 py-2 rounded-xl text-rose-600 text-xs font-medium flex items-center gap-1"
              >
                <Trash2 className="w-3.5 h-3.5" /> Remove
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function EligibilityBadge({ status }: { status?: string }) {
  if (status === 'Eligible') {
    return (
      <span className="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 flex items-center gap-1 w-fit">
        <CheckCircle2 className="w-3.5 h-3.5" /> Eligible
      </span>
    );
  }
  if (status === 'Not eligible') {
    return (
      <span className="px-3 py-1 rounded-full text-xs font-semibold bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300 flex items-center gap-1 w-fit">
        <XCircle className="w-3.5 h-3.5" /> Not Eligible
      </span>
    );
  }
  return (
    <span className="px-3 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300 flex items-center gap-1 w-fit">
      <AlertTriangle className="w-3.5 h-3.5" /> {status || 'Insufficient info'}
    </span>
  );
}
