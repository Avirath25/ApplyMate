import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Briefcase,
  CalendarClock,
  CheckCircle2,
  Chrome,
  FileText,
  Sparkles,
  UserCheck,
  Zap,
  Bot,
  MessageSquareText,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { useAuth } from '../context/AuthContext';

export function DashboardPage() {
  const { user } = useAuth();
  const [completion, setCompletion] = useState<any>(null);
  const [stats, setStats] = useState<any>(null);
  const [recentApps, setRecentApps] = useState<any[]>([]);
  const [recentOpps, setRecentOpps] = useState<any[]>([]);
  const [inboxItems, setInboxItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiClient.get('/profile/completion'),
      apiClient.get('/applications/stats'),
      apiClient.get('/applications'),
      apiClient.get('/opportunities'),
      apiClient.get('/placement-inbox'),
    ])
      .then(([compRes, statsRes, appsRes, oppsRes, inboxRes]) => {
        setCompletion(compRes.data);
        setStats(statsRes.data);
        setRecentApps(appsRes.data.slice(0, 5));
        setRecentOpps(oppsRes.data.slice(0, 4));
        setInboxItems(inboxRes.data.slice(0, 4));
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="p-8 text-center text-slate-500">Loading your placement dashboard...</div>;
  }

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 text-white p-6 shadow-md flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Welcome back, {user?.full_name?.split(' ')[0]}!</h1>
          <p className="text-indigo-100 text-sm mt-1">
            Your centralized placement hub — Enter once, apply everywhere.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/smart-apply"
            className="px-4 py-2 rounded-xl bg-white text-indigo-700 font-semibold text-sm flex items-center gap-1.5 hover:bg-indigo-50"
          >
            <Zap className="w-4 h-4" /> Smart Apply
          </Link>
          <Link
            to="/assistant"
            className="px-4 py-2 rounded-xl bg-indigo-500/40 border border-white/20 text-white font-semibold text-sm flex items-center gap-1.5 hover:bg-indigo-500/60"
          >
            <Bot className="w-4 h-4" /> AI Assistant
          </Link>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Profile Completion"
          value={`${completion?.completion_percentage ?? 0}%`}
          sub={`${completion?.completed_count ?? 0}/${completion?.total_count ?? 20} key fields`}
          icon={<UserCheck className="w-5 h-5 text-indigo-600" />}
          to="/profile"
        />
        <StatCard
          label="Total Applications"
          value={stats?.total_applications ?? 0}
          sub={`${stats?.pending_applications ?? 0} pending review`}
          icon={<Briefcase className="w-5 h-5 text-violet-600" />}
          to="/applications"
        />
        <StatCard
          label="Interviews Scheduled"
          value={stats?.interviews_scheduled ?? 0}
          sub={`${stats?.selected_applications ?? 0} selected`}
          icon={<CheckCircle2 className="w-5 h-5 text-emerald-600" />}
          to="/applications"
        />
        <StatCard
          label="Saved Opportunities"
          value={stats?.total_opportunities ?? 0}
          sub="Analyzed via Smart Apply"
          icon={<Sparkles className="w-5 h-5 text-amber-600" />}
          to="/smart-apply"
        />
      </div>

      {/* Main 2-column content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {/* Profile Completion Progress */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-semibold text-base">Profile Readiness</h2>
              <Link to="/profile" className="text-xs font-semibold text-indigo-600 hover:underline">
                Update Profile →
              </Link>
            </div>
            <div className="w-full h-3 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-indigo-600 transition-all duration-500"
                style={{ width: `${completion?.completion_percentage ?? 0}%` }}
              />
            </div>
            {completion?.missing_fields?.length > 0 && (
              <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
                Missing:{' '}
                {completion.missing_fields
                  .slice(0, 4)
                  .map((m: any) => m.label)
                  .join(', ')}
                {completion.missing_fields.length > 4 ? ` +${completion.missing_fields.length - 4} more` : ''}
              </p>
            )}
          </div>

          {/* Recent Applications */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-base">Recent Applications</h2>
              <Link to="/applications" className="text-xs font-semibold text-indigo-600 hover:underline">
                View All →
              </Link>
            </div>
            {recentApps.length === 0 ? (
              <p className="text-sm text-slate-500 py-4">
                No applications tracked yet. Use Smart Apply or add one in My Applications.
              </p>
            ) : (
              <div className="divide-y divide-slate-100 dark:divide-slate-800">
                {recentApps.map((app) => (
                  <div key={app.id} className="py-3 flex items-center justify-between gap-2">
                    <div>
                      <div className="font-medium text-sm">{app.company_name}</div>
                      <div className="text-xs text-slate-500">{app.job_title}</div>
                    </div>
                    <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                      {app.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Quick Actions, Deadlines & Extension */}
        <div className="space-y-6">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
            <h2 className="font-semibold text-base">Quick Actions</h2>
            <QuickLink to="/resumes" icon={<FileText className="w-4 h-4" />} label="Upload / Manage Resume" />
            <QuickLink to="/messages" icon={<MessageSquareText className="w-4 h-4" />} label="Paste Placement Message" />
            <QuickLink to="/autofill" icon={<Chrome className="w-4 h-4" />} label="Chrome Extension Setup" />
          </div>

          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5">
            <h2 className="font-semibold text-base flex items-center gap-2 mb-3">
              <CalendarClock className="w-4 h-4 text-amber-500" />
              Upcoming Deadlines
            </h2>
            {stats?.upcoming_deadlines?.length ? (
              <ul className="space-y-2.5 text-sm">
                {stats.upcoming_deadlines.map((d: any) => (
                  <li key={d.id} className="flex justify-between items-center">
                    <span className="truncate font-medium">{d.company_name}</span>
                    <span className="text-xs text-amber-600 dark:text-amber-400 font-semibold">{d.deadline}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-slate-500">No upcoming deadlines recorded.</p>
            )}
          </div>

          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5">
            <div className="flex items-center justify-between mb-2">
              <h2 className="font-semibold text-base">Smart Placement Inbox</h2>
              <Link to="/placement-inbox" className="text-xs font-semibold text-indigo-600 hover:underline">
                Open Inbox →
              </Link>
            </div>
            {inboxItems.length === 0 ? (
              <p className="text-xs text-slate-500">
                No captured placement messages yet. Paste one in Smart Placement Inbox or capture from WhatsApp Web.
              </p>
            ) : (
              <ul className="space-y-2 text-xs">
                {inboxItems.map((item) => (
                  <li key={item.id} className="flex justify-between items-center gap-2">
                    <span className="truncate font-medium">{item.company_name} — {item.job_title}</span>
                    <span className="text-indigo-600 font-semibold shrink-0">{item.eligibility_result?.status}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5">
            <h2 className="font-semibold text-base mb-2">Recent Opportunities</h2>
            {recentOpps.length === 0 ? (
              <p className="text-xs text-slate-500">Paste a job link in Smart Apply to analyze eligibility.</p>
            ) : (
              <ul className="space-y-2 text-xs">
                {recentOpps.map((o) => (
                  <li key={o.id} className="flex justify-between items-center">
                    <span className="truncate font-medium">{o.company_name}</span>
                    <span className="text-slate-500">{o.eligibility?.status}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({
  label,
  value,
  sub,
  icon,
  to,
}: {
  label: string;
  value: string | number;
  sub: string;
  icon: React.ReactNode;
  to: string;
}) {
  return (
    <Link
      to={to}
      className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 hover:border-indigo-400 transition"
    >
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</span>
        {icon}
      </div>
      <div className="text-2xl font-bold">{value}</div>
      <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">{sub}</div>
    </Link>
  );
}

function QuickLink({ to, icon, label }: { to: string; icon: React.ReactNode; label: string }) {
  return (
    <Link
      to={to}
      className="flex items-center gap-2.5 p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-indigo-50 dark:hover:bg-indigo-950/40 text-sm font-medium transition"
    >
      <span className="text-indigo-600">{icon}</span>
      <span>{label}</span>
    </Link>
  );
}
