import React, { useEffect, useState } from 'react';
import {
  Inbox,
  Sparkles,
  Upload,
  Search,
  ExternalLink,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Bookmark,
  Trash2,
  RefreshCw,
  EyeOff,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { apiClient } from '../api/client';

const SOURCE_LABELS: Record<string, string> = {
  android_share: 'Android Share',
  manual_submission: 'Manual Submission',
  direct_link: 'Direct Link',
  whatsapp_forward: 'Shared Forward',
  whatsapp_web_capture: 'Web Capture',
};

export function PlacementInboxPage() {
  const [opportunities, setOpportunities] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [messageText, setMessageText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState('');
  const [search, setSearch] = useState('');
  const [eligibilityFilter, setEligibilityFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [sourceFilter, setSourceFilter] = useState('');
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [applyPromptOpp, setApplyPromptOpp] = useState<any | null>(null);

  const loadInbox = async () => {
    setLoading(true);
    try {
      const params: any = {};
      if (search.trim()) params.search = search.trim();
      if (eligibilityFilter) params.eligibility = eligibilityFilter;
      if (statusFilter) params.status = statusFilter;
      if (sourceFilter) params.source = sourceFilter;
      const { data } = await apiClient.get('/placement-inbox', { params });
      setOpportunities(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInbox();
  }, [eligibilityFilter, statusFilter, sourceFilter]);

  const handleAnalyzeMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!messageText.trim()) return;
    setSubmitting(true);
    setFeedback('');
    try {
      const { data } = await apiClient.post('/placement-inbox/capture', {
        message_text: messageText,
        source: 'manual_submission',
      });
      setFeedback(data.message || 'Processed message.');
      if (data.is_placement && !data.duplicate_message) {
        setMessageText('');
      }
      loadInbox();
    } catch (err: any) {
      setFeedback(err.response?.data?.detail || 'Failed to analyze message.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setSubmitting(true);
    setFeedback('');
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('notes_text', messageText);
      formData.append('source', 'manual_submission');
      const { data } = await apiClient.post('/placement-inbox/capture-file', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setFeedback(data.message || 'File processed.');
      loadInbox();
    } catch (err: any) {
      setFeedback(err.response?.data?.detail || 'File upload failed.');
    } finally {
      setSubmitting(false);
      e.target.value = '';
    }
  };

  const recheckEligibility = async (id: string) => {
    await apiClient.post(`/placement-inbox/${id}/eligibility`);
    loadInbox();
  };

  const updateStatus = async (id: string, status: string) => {
    await apiClient.patch(`/placement-inbox/${id}`, { status });
    loadInbox();
  };

  const confirmApplied = async (opp: any) => {
    await apiClient.post(`/placement-inbox/${opp.id}/mark-applied`, {});
    setApplyPromptOpp(null);
    setFeedback(`"${opp.company_name}" marked as Applied and added to My Applications!`);
    loadInbox();
  };

  const deleteOpp = async (id: string) => {
    await apiClient.delete(`/placement-inbox/${id}`);
    loadInbox();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Inbox className="w-6 h-6 text-indigo-600" /> Smart Placement Inbox
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Centralized inbox for Android Share captures, pasted placement messages, links, screenshots, and PDFs.
        </p>
      </div>

      {/* Capture / Manual Submission Box */}
      <form
        onSubmit={handleAnalyzeMessage}
        className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4"
      >
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <h2 className="font-semibold text-base">Submit Placement Message, Link, or Document</h2>
          <label className="cursor-pointer px-3.5 py-2 rounded-xl border border-indigo-600 text-indigo-600 text-xs font-semibold flex items-center gap-1.5 w-fit">
            <Upload className="w-3.5 h-3.5" /> Upload PDF / Screenshot
            <input type="file" accept=".pdf,.txt,.png,.jpg,.jpeg" className="hidden" onChange={handleFileUpload} />
          </label>
        </div>

        <textarea
          rows={4}
          value={messageText}
          onChange={(e) => setMessageText(e.target.value)}
          placeholder="Paste a WhatsApp placement notification, job link(s), or eligibility details..."
          className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
        />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <button
            type="submit"
            disabled={submitting}
            className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold flex items-center gap-2 disabled:opacity-60"
          >
            <Sparkles className="w-4 h-4" /> {submitting ? 'Analyzing...' : 'Analyze Placement Message'}
          </button>
          {feedback && <span className="text-xs font-medium text-indigo-600 dark:text-indigo-400">{feedback}</span>}
        </div>
      </form>

      {/* Search & Filters */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 absolute left-3.5 top-3 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadInbox()}
            placeholder="Search company or role..."
            className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
          />
        </div>
        <select
          value={eligibilityFilter}
          onChange={(e) => setEligibilityFilter(e.target.value)}
          className="px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="">All Eligibility</option>
          <option value="Eligible">Eligible</option>
          <option value="Possibly Eligible">Possibly Eligible</option>
          <option value="Not Eligible">Not Eligible</option>
          <option value="Insufficient Information">Insufficient Information</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="New">New</option>
          <option value="Saved">Saved</option>
          <option value="Applied">Applied</option>
        </select>
        <select
          value={sourceFilter}
          onChange={(e) => setSourceFilter(e.target.value)}
          className="px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="">All Sources</option>
          <option value="android_share">Android Share</option>
          <option value="manual_submission">Manual Submission</option>
          <option value="direct_link">Direct Link</option>
        </select>
      </div>

      {/* Confirm Applied Banner */}
      {applyPromptOpp && (
        <div className="bg-indigo-50 dark:bg-indigo-950/50 border border-indigo-200 dark:border-indigo-800 rounded-2xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="text-sm">
            <strong>Did you submit your application for {applyPromptOpp.company_name}?</strong>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              ApplyMate never assumes submission automatically. Confirm to mark as Applied and track it.
            </p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => confirmApplied(applyPromptOpp)} className="px-4 py-2 rounded-xl bg-emerald-600 text-white text-xs font-semibold">
              Yes, Mark as Applied
            </button>
            <button onClick={() => setApplyPromptOpp(null)} className="px-4 py-2 rounded-xl bg-slate-200 dark:bg-slate-800 text-xs">
              Not Yet
            </button>
          </div>
        </div>
      )}

      {/* Opportunity Cards */}
      {loading ? (
        <div className="p-8 text-center text-slate-500">Loading Placement Inbox...</div>
      ) : opportunities.length === 0 ? (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-8 text-center text-sm text-slate-500">
          Your Smart Placement Inbox is empty. Paste a placement message above or capture one from WhatsApp Web!
        </div>
      ) : (
        <div className="space-y-4">
          {opportunities.map((opp) => {
            const reqs = opp.eligibility_requirements || {};
            const elig = opp.eligibility_result || {};
            const isExpanded = expandedId === opp.id;

            return (
              <div
                key={opp.id}
                className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3"
              >
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="font-bold text-lg">{opp.company_name}</h3>
                      <span className="px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                        {SOURCE_LABELS[opp.source] || opp.source}
                      </span>
                      <span className="px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-indigo-50 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300">
                        {opp.status}
                      </span>
                    </div>
                    <p className="text-sm text-slate-600 dark:text-slate-300 mt-0.5">
                      {opp.job_title}
                      {opp.location ? ` • ${opp.location}` : ''}
                      {opp.salary ? ` • ${opp.salary}` : ''}
                    </p>
                  </div>
                  <EligibilityBadge status={elig.status} />
                </div>

                <div className="flex flex-wrap gap-4 text-xs text-slate-600 dark:text-slate-400">
                  {reqs.minimum_cgpa !== null && reqs.minimum_cgpa !== undefined && (
                    <span>Min CGPA: <strong>{reqs.minimum_cgpa}</strong></span>
                  )}
                  {reqs.eligible_branches?.length > 0 && (
                    <span>Branches: <strong>{reqs.eligible_branches.join(', ')}</strong></span>
                  )}
                  {opp.deadline && <span>Deadline: <strong className="text-amber-600">{opp.deadline}</strong></span>}
                </div>

                {isExpanded && (
                  <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2 text-xs">
                    <div className="font-semibold">{elig.summary}</div>
                    {elig.breakdown?.length > 0 && (
                      <ul className="space-y-1">
                        {elig.breakdown.map((b: any, idx: number) => (
                          <li key={idx}>• {b.explanation}</li>
                        ))}
                      </ul>
                    )}
                    {opp.source_message && (
                      <div className="pt-2 border-t border-slate-200 dark:border-slate-700">
                        <strong>Original Message:</strong>
                        <p className="mt-1 whitespace-pre-wrap text-slate-600 dark:text-slate-300">{opp.source_message}</p>
                      </div>
                    )}
                  </div>
                )}

                <div className="flex flex-wrap gap-2 pt-1">
                  <button
                    onClick={() => setExpandedId(isExpanded ? null : opp.id)}
                    className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-medium flex items-center gap-1"
                  >
                    {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                    {isExpanded ? 'Hide Details' : 'View Details'}
                  </button>
                  <button
                    onClick={() => recheckEligibility(opp.id)}
                    className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-medium flex items-center gap-1"
                  >
                    <RefreshCw className="w-3.5 h-3.5" /> Check Eligibility
                  </button>
                  {opp.application_url && (
                    <a
                      href={opp.application_url}
                      target="_blank"
                      rel="noreferrer"
                      onClick={() => setApplyPromptOpp(opp)}
                      className="px-3.5 py-1.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold flex items-center gap-1.5"
                    >
                      <ExternalLink className="w-3.5 h-3.5" /> Open Application
                    </a>
                  )}
                  {opp.status !== 'Applied' && (
                    <button
                      onClick={() => confirmApplied(opp)}
                      className="px-3 py-1.5 rounded-xl bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 text-xs font-semibold"
                    >
                      Mark as Applied
                    </button>
                  )}
                  {opp.status !== 'Saved' && opp.status !== 'Applied' && (
                    <button
                      onClick={() => updateStatus(opp.id, 'Saved')}
                      className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-medium flex items-center gap-1"
                    >
                      <Bookmark className="w-3.5 h-3.5" /> Save
                    </button>
                  )}
                  <button
                    onClick={() => updateStatus(opp.id, 'Ignored')}
                    className="px-3 py-1.5 rounded-xl text-slate-500 text-xs font-medium flex items-center gap-1"
                  >
                    <EyeOff className="w-3.5 h-3.5" /> Ignore
                  </button>
                  <button
                    onClick={() => deleteOpp(opp.id)}
                    className="px-3 py-1.5 rounded-xl text-rose-600 text-xs font-medium flex items-center gap-1"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Delete
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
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
  if (status === 'Not Eligible') {
    return (
      <span className="px-3 py-1 rounded-full text-xs font-semibold bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300 flex items-center gap-1 w-fit">
        <XCircle className="w-3.5 h-3.5" /> Not Eligible
      </span>
    );
  }
  return (
    <span className="px-3 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300 flex items-center gap-1 w-fit">
      <AlertTriangle className="w-3.5 h-3.5" /> {status || 'Insufficient Information'}
    </span>
  );
}
