import { useEffect, useState } from 'react';
import { Bell, CheckCheck, Trash2, Plug, Download, ShieldAlert, HelpCircle } from 'lucide-react';
import { apiClient } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';

export function NotificationsPage() {
  const [items, setItems] = useState<any[]>([]);
  const [unread, setUnread] = useState(0);

  const load = async () => {
    const { data } = await apiClient.get('/notifications');
    setItems(data.items || []);
    setUnread(data.unread_count || 0);
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Bell className="w-6 h-6 text-indigo-600" /> Notifications ({unread} unread)
          </h1>
          <p className="text-sm text-slate-500">Real-time alerts for deadlines, applications, and status updates.</p>
        </div>
        {unread > 0 && (
          <button
            onClick={() => apiClient.patch('/notifications/read-all').then(load)}
            className="px-3.5 py-2 rounded-xl bg-indigo-50 text-indigo-700 text-xs font-semibold flex items-center gap-1.5"
          >
            <CheckCheck className="w-4 h-4" /> Mark All Read
          </button>
        )}
      </div>

      <div className="space-y-3">
        {items.length === 0 ? (
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-8 text-center text-sm text-slate-500">
            No notifications yet.
          </div>
        ) : (
          items.map((n) => (
            <div
              key={n.id}
              className={`p-4 rounded-2xl border flex items-start justify-between gap-3 ${
                n.is_read
                  ? 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800'
                  : 'bg-indigo-50/60 dark:bg-indigo-950/30 border-indigo-200 dark:border-indigo-800'
              }`}
            >
              <div>
                <div className="font-semibold text-sm">{n.title}</div>
                <div className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">{n.message}</div>
              </div>
              <div className="flex gap-2">
                {!n.is_read && (
                  <button
                    onClick={() => apiClient.patch(`/notifications/${n.id}/read`).then(load)}
                    className="text-xs text-indigo-600 font-semibold"
                  >
                    Mark Read
                  </button>
                )}
                <button
                  onClick={() => apiClient.delete(`/notifications/${n.id}`).then(load)}
                  className="text-rose-500 p-1"
                >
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

export function IntegrationsPage() {
  const [extStatus, setExtStatus] = useState<any>(null);

  useEffect(() => {
    apiClient.get('/extension/status').then((res) => setExtStatus(res.data)).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Plug className="w-6 h-6 text-indigo-600" /> Connected Platforms
        </h1>
        <p className="text-sm text-slate-500">
          ApplyMate connects your Android App (via Android Share), Web Dashboard, and Desktop Chrome Extension to one student profile.
        </p>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
        <h2 className="font-semibold text-base">Android Share to ApplyMate</h2>
        <p className="text-xs text-slate-600 dark:text-slate-300">
          Install the ApplyMate Android app on your phone. In WhatsApp, Telegram, Gmail, or Chrome, tap <strong>Share → ApplyMate</strong> to preview and analyze any placement notice, screenshot, or PDF into your Smart Placement Inbox.
        </p>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          Privacy: ApplyMate never connects to WhatsApp accounts or monitors private chats. It only processes content you intentionally share.
        </p>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
        <h2 className="font-semibold text-base">Desktop Chrome Extension (Smart Autofill)</h2>
        <div className="text-sm space-y-1">
          <div>
            Connection Status:{' '}
            <strong className={extStatus?.connection_status === 'connected' ? 'text-emerald-600' : 'text-slate-500'}>
              {extStatus?.connection_status || 'disconnected'}
            </strong>
          </div>
          {extStatus?.extension_version && (
            <div className="text-xs text-slate-500">Extension Version: {extStatus.extension_version}</div>
          )}
          <div className="text-xs text-slate-500">
            Autofill Sessions Recorded: {extStatus?.autofill_sessions ?? 0}
          </div>
        </div>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          The Chrome extension detects fields on Google Forms and standard HTML job applications on desktop, previews matches, and never auto-submits.
        </p>
      </div>
    </div>
  );
}

export function SettingsPage() {
  const { darkMode, toggleDarkMode, logout } = useAuth();
  const navigate = useNavigate();

  const exportData = async () => {
    const { data } = await apiClient.get('/auth/export-data');
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'applymate_my_data.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  const deleteAccount = async () => {
    if (!window.confirm('Are you sure? This permanently deletes your account, profile, resumes, and applications.')) {
      return;
    }
    await apiClient.delete('/auth/account');
    await logout();
    navigate('/register');
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Settings &amp; Privacy</h1>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <h2 className="font-semibold text-base">Appearance</h2>
        <button onClick={toggleDarkMode} className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-medium">
          Switch to {darkMode ? 'Light Mode' : 'Dark Mode'}
        </button>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <h2 className="font-semibold text-base">Data Privacy &amp; Export</h2>
        <p className="text-sm text-slate-500">Download a complete copy of all information you have stored in ApplyMate.</p>
        <button onClick={exportData} className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-sm font-semibold flex items-center gap-2">
          <Download className="w-4 h-4" /> Export My Data (JSON)
        </button>
      </div>

      <div className="bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 rounded-2xl p-6 space-y-3">
        <h2 className="font-semibold text-base text-rose-700 dark:text-rose-300 flex items-center gap-2">
          <ShieldAlert className="w-5 h-5" /> Danger Zone
        </h2>
        <p className="text-xs text-rose-600 dark:text-rose-400">
          Permanently delete your ApplyMate account and all associated records.
        </p>
        <button onClick={deleteAccount} className="px-4 py-2 rounded-xl bg-rose-600 text-white text-sm font-semibold">
          Delete My Account Permanently
        </button>
      </div>
    </div>
  );
}

export function HelpPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <HelpCircle className="w-6 h-6 text-indigo-600" /> Help &amp; Support
      </h1>
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4 text-sm">
        <h2 className="font-semibold text-base">Getting Started in 4 Steps</h2>
        <ol className="list-decimal list-inside space-y-2 text-slate-600 dark:text-slate-300">
          <li>Complete your <strong>My Profile</strong> details once (Personal, Academic, USN, CGPA, Skills, Links).</li>
          <li>Upload your resumes under <strong>Resume &amp; Documents</strong> and mark your default resume.</li>
          <li>Load the Chrome Extension from the <code className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800">extension/</code> folder to autofill Google Forms and job sites.</li>
          <li>Use <strong>Smart Apply</strong> and <strong>Placement Messages</strong> to check eligibility and generate coordinator replies in seconds.</li>
        </ol>
      </div>
    </div>
  );
}
