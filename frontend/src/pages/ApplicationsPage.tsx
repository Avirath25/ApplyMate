import React, { useEffect, useState } from 'react';
import { Plus, Search, Trash2, ExternalLink } from 'lucide-react';
import { apiClient } from '../api/client';

const STATUSES = [
  'Saved',
  'Interested',
  'Ready to Apply',
  'Applied',
  'Assessment Pending',
  'Interview Scheduled',
  'Selected',
  'Rejected',
  'Withdrawn',
];

export function ApplicationsPage() {
  const [apps, setApps] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    company_name: '',
    job_title: '',
    job_location: '',
    application_url: '',
    deadline: '',
    status: 'Applied',
    notes: '',
  });

  const loadApps = async () => {
    const params: any = {};
    if (search.trim()) params.search = search.trim();
    if (statusFilter) params.status = statusFilter;
    const { data } = await apiClient.get('/applications', { params });
    setApps(data);
  };

  useEffect(() => {
    loadApps();
  }, [statusFilter]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiClient.post('/applications', form);
    setForm({
      company_name: '',
      job_title: '',
      job_location: '',
      application_url: '',
      deadline: '',
      status: 'Applied',
      notes: '',
    });
    setShowAdd(false);
    loadApps();
  };

  const updateStatus = async (id: string, status: string) => {
    await apiClient.patch(`/applications/${id}`, { status });
    loadApps();
  };

  const deleteApp = async (id: string) => {
    await apiClient.delete(`/applications/${id}`);
    loadApps();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">My Applications</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Track every placement, internship, and job application in one place.
          </p>
        </div>
        <button
          onClick={() => setShowAdd(!showAdd)}
          className="px-4 py-2.5 rounded-xl bg-indigo-600 text-white text-sm font-semibold flex items-center gap-1.5 w-fit"
        >
          <Plus className="w-4 h-4" /> Add Application
        </button>
      </div>

      {showAdd && (
        <form onSubmit={handleAdd} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 grid grid-cols-1 md:grid-cols-3 gap-4">
          <input required placeholder="Company Name" value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
          <input required placeholder="Job Title" value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
          <input placeholder="Location" value={form.job_location} onChange={(e) => setForm({ ...form, job_location: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
          <input placeholder="Application URL" value={form.application_url} onChange={(e) => setForm({ ...form, application_url: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
          <input type="date" placeholder="Deadline" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
          <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })} className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm">
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <input placeholder="Notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="md:col-span-2 px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm" />
          <button type="submit" className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-sm font-semibold">Save Application</button>
        </form>
      )}

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 absolute left-3.5 top-3 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadApps()}
            placeholder="Search company or role and press Enter..."
            className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="">All Statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>

      {/* List */}
      <div className="space-y-3">
        {apps.length === 0 ? (
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-8 text-center text-sm text-slate-500">
            No applications found.
          </div>
        ) : (
          apps.map((app) => (
            <div key={app.id} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <div className="font-bold text-base flex items-center gap-2">
                  {app.company_name}
                  {app.application_url && (
                    <a href={app.application_url} target="_blank" rel="noreferrer" className="text-indigo-600">
                      <ExternalLink className="w-4 h-4" />
                    </a>
                  )}
                </div>
                <div className="text-sm text-slate-600 dark:text-slate-300">{app.job_title} {app.job_location ? `• ${app.job_location}` : ''}</div>
                {app.deadline && <div className="text-xs text-amber-600 mt-1">Deadline: {app.deadline}</div>}
                {app.notes && <div className="text-xs text-slate-500 mt-1">{app.notes}</div>}
              </div>

              <div className="flex items-center gap-2">
                <select
                  value={app.status}
                  onChange={(e) => updateStatus(app.id, e.target.value)}
                  className="px-3 py-1.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-semibold"
                >
                  {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
                <button onClick={() => deleteApp(app.id)} className="p-2 text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40 rounded-lg">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
