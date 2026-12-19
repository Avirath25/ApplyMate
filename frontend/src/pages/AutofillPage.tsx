import { useEffect, useState } from 'react';
import { Chrome, Play, History } from 'lucide-react';
import { apiClient } from '../api/client';

export function AutofillPage() {
  const [testLabels, setTestLabels] = useState(
    'Candidate Name\nUniversity Seat Number\nAggregate CGPA\nContact Number\nLinkedIn Profile'
  );
  const [mappings, setMappings] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);

  useEffect(() => {
    apiClient.get('/autofill/history').then((res) => setHistory(res.data)).catch(() => {});
  }, []);

  const runTest = async () => {
    const fields = testLabels
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean)
      .map((label, idx) => ({ field_id: `test_${idx}`, label, input_type: 'text' }));

    const { data } = await apiClient.post('/autofill/analyze', {
      page_url: 'https://docs.google.com/forms/preview',
      fields,
    });
    setMappings(data.mappings || []);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Autofill Assistant &amp; Chrome Extension</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Install the Manifest V3 Chrome Extension to autofill Google Forms and job portals safely.
        </p>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
        <h2 className="font-semibold text-base flex items-center gap-2">
          <Chrome className="w-5 h-5 text-indigo-600" /> How to Load the ApplyMate Chrome Extension
        </h2>
        <ol className="list-decimal list-inside text-sm space-y-1.5 text-slate-600 dark:text-slate-300">
          <li>Open Google Chrome and navigate to <code className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800">chrome://extensions</code>.</li>
          <li>Enable <strong>Developer mode</strong> (top right toggle).</li>
          <li>Click <strong>Load unpacked</strong> and select the <code className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800">extension/</code> folder inside your ApplyMate project.</li>
          <li>Click the ApplyMate extension icon, sign in with your ApplyMate email &amp; password, and click <strong>Scan Form</strong> on any Google Form or job portal.</li>
        </ol>
      </div>

      {/* Live Field Mapping Simulator */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <h2 className="font-semibold text-base">Test Field Mapping Engine</h2>
        <textarea
          rows={5}
          value={testLabels}
          onChange={(e) => setTestLabels(e.target.value)}
          className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
        />
        <button
          onClick={runTest}
          className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-sm font-semibold flex items-center gap-2"
        >
          <Play className="w-4 h-4" /> Test Matching Against My Profile
        </button>

        {mappings.length > 0 && (
          <div className="space-y-2 pt-2">
            {mappings.map((m) => (
              <div key={m.field_id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex justify-between items-center text-sm">
                <div>
                  <span className="font-medium">{m.label}</span>
                  <span className="text-xs text-slate-500 ml-2">({m.matched_profile_key || 'unrecognized'})</span>
                </div>
                <span className={m.status === 'matched' ? 'text-emerald-600 font-semibold' : 'text-amber-600 text-xs'}>
                  {m.value || m.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Autofill History */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
        <h2 className="font-semibold text-base flex items-center gap-2">
          <History className="w-4 h-4 text-indigo-600" /> Recent Extension Autofill Activity
        </h2>
        {history.length === 0 ? (
          <p className="text-sm text-slate-500">No extension autofill sessions recorded yet.</p>
        ) : (
          <div className="space-y-2 text-sm">
            {history.map((h) => (
              <div key={h.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex justify-between">
                <span className="truncate font-medium">{h.page_title || h.page_url}</span>
                <span className="text-xs text-slate-500">{h.fields_filled}/{h.fields_detected} fields filled</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
