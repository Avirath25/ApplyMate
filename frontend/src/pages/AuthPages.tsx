import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Sparkles, AlertCircle, CheckCircle2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiClient } from '../api/client';

function extractApiError(err: any, fallback: string): string {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string' && detail.trim()) return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d: any) => d?.msg || String(d)).join(', ');
  }
  return fallback;
}

async function promptSaveBrowserPassword(email: string, password: string, name?: string) {
  const PasswordCredentialCtor = (window as any).PasswordCredential;
  if (typeof PasswordCredentialCtor === 'function' && navigator.credentials?.store) {
    try {
      const cred = new PasswordCredentialCtor({
        id: email,
        password,
        name: name || email,
      });
      await navigator.credentials.store(cred);
    } catch {
      // Ignore if browser blocks or user dismisses the save prompt.
    }
  }
}

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(true);
  const [error, setError] = useState('');
  const [accountMissing, setAccountMissing] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError('');
    setAccountMissing(false);
    setLoading(true);
    try {
      await login(email.trim(), password);
      localStorage.removeItem('applymate_remembered_email');
      void promptSaveBrowserPassword(email.trim(), password);
      navigate('/dashboard');
    } catch (err: any) {
      if (err?.response?.status === 404) {
        setAccountMissing(true);
      }
      setError(extractApiError(err, 'Unable to sign in. Please check your connection and try again.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title="Welcome back" subtitle="Sign in to your ApplyMate placement workspace">
      <form method="post" onSubmit={handleSubmit} className="space-y-4" autoComplete="on">
        {error && (
          <div className="space-y-2">
            <AlertBox type="error" message={error} />
            {accountMissing && (
              <Link
                to="/register"
                className="block text-center text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
              >
                Create an ApplyMate account now →
              </Link>
            )}
          </div>
        )}
        <div>
          <label htmlFor="login-email" className="block text-sm font-medium mb-1">Email address</label>
          <input
            id="login-email"
            name="email"
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@college.edu"
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
        <div>
          <label htmlFor="login-password" className="block text-sm font-medium mb-1">Password</label>
          <input
            id="login-password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="••••••••"
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
        <div className="flex items-center justify-between">
          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
            <input
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
            />
            Keep me signed in on this device
          </label>
          <Link to="/forgot-password" className="text-xs text-indigo-600 dark:text-indigo-400 hover:underline">
            Forgot password?
          </Link>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm transition disabled:opacity-60"
        >
          {loading ? 'Signing in...' : 'Sign In'}
        </button>
      </form>
      <p className="mt-5 text-center text-sm text-slate-500 dark:text-slate-400">
        New to ApplyMate?{' '}
        <Link to="/register" className="text-indigo-600 dark:text-indigo-400 font-semibold hover:underline">
          Create student account
        </Link>
      </p>
    </AuthShell>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    mobile_number: '',
    college_name: '',
    password: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    setLoading(true);
    try {
      await register(form);
      localStorage.removeItem('applymate_remembered_email');
      void promptSaveBrowserPassword(form.email.trim(), form.password, form.full_name.trim());
      navigate('/dashboard');
    } catch (err: any) {
      setError(extractApiError(err, 'Registration failed. Please check your details and try again.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell title="Create your student profile" subtitle="Enter once. Apply everywhere.">
      <form method="post" onSubmit={handleSubmit} className="space-y-3.5" autoComplete="on">
        {error && <AlertBox type="error" message={error} />}
        <InputField
          label="Full Name"
          name="name"
          autoComplete="name"
          value={form.full_name}
          onChange={(v) => setForm({ ...form, full_name: v })}
          placeholder="Aarav Sharma"
          required
        />
        <InputField
          label="Email Address"
          name="email"
          type="email"
          autoComplete="username"
          value={form.email}
          onChange={(v) => setForm({ ...form, email: v })}
          placeholder="aarav@college.edu"
          required
        />
        <InputField
          label="Mobile Number"
          name="tel"
          type="tel"
          autoComplete="tel"
          value={form.mobile_number}
          onChange={(v) => setForm({ ...form, mobile_number: v })}
          placeholder="+91 9876543210"
          required
        />
        <InputField
          label="College Name"
          name="organization"
          autoComplete="organization"
          value={form.college_name}
          onChange={(v) => setForm({ ...form, college_name: v })}
          placeholder="RV College of Engineering"
          required
        />
        <InputField
          label="Password (min 8 chars)"
          name="password"
          type="password"
          autoComplete="new-password"
          value={form.password}
          onChange={(v) => setForm({ ...form, password: v })}
          placeholder="Create a strong password"
          required
        />
        <button
          type="submit"
          disabled={loading}
          className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm transition disabled:opacity-60"
        >
          {loading ? 'Creating account...' : 'Create Account'}
        </button>
      </form>
      <p className="mt-5 text-center text-sm text-slate-500 dark:text-slate-400">
        Already have an account?{' '}
        <Link to="/login" className="text-indigo-600 dark:text-indigo-400 font-semibold hover:underline">
          Sign in
        </Link>
      </p>
    </AuthShell>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [step, setStep] = useState<'request' | 'reset'>('request');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr('');
    try {
      const { data } = await apiClient.post('/auth/forgot-password', { email });
      setMsg(data.message + (data.dev_reset_token ? ` (Dev Token: ${data.dev_reset_token})` : ''));
      if (data.dev_reset_token) setToken(data.dev_reset_token);
      setStep('reset');
    } catch (error: any) {
      setErr(error.response?.data?.detail || 'Request failed.');
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr('');
    try {
      const { data } = await apiClient.post('/auth/reset-password', { token, new_password: newPassword });
      setMsg(data.message);
    } catch (error: any) {
      setErr(error.response?.data?.detail || 'Reset failed.');
    }
  };

  return (
    <AuthShell title="Reset Password" subtitle="Recover access to your ApplyMate account">
      {err && <AlertBox type="error" message={err} />}
      {msg && <AlertBox type="success" message={msg} />}

      {step === 'request' ? (
        <form onSubmit={handleRequest} className="space-y-4 mt-3">
          <InputField label="Registered Email" type="email" value={email} onChange={setEmail} required />
          <button type="submit" className="w-full py-2.5 rounded-xl bg-indigo-600 text-white font-semibold text-sm">
            Send Reset Token
          </button>
        </form>
      ) : (
        <form onSubmit={handleReset} className="space-y-4 mt-3">
          <InputField label="Reset Token" value={token} onChange={setToken} required />
          <InputField label="New Password" type="password" value={newPassword} onChange={setNewPassword} required />
          <button type="submit" className="w-full py-2.5 rounded-xl bg-indigo-600 text-white font-semibold text-sm">
            Update Password
          </button>
        </form>
      )}

      <p className="mt-5 text-center text-sm">
        <Link to="/login" className="text-indigo-600 dark:text-indigo-400 font-semibold hover:underline">
          Back to Sign In
        </Link>
      </p>
    </AuthShell>
  );
}

function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 p-4">
      <div className="max-w-md w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-lg p-8">
        <div className="flex items-center gap-2.5 mb-6">
          <div className="p-2.5 rounded-xl bg-indigo-600 text-white">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900 dark:text-white">{title}</h1>
            <p className="text-xs text-slate-500 dark:text-slate-400">{subtitle}</p>
          </div>
        </div>
        {children}
      </div>
    </div>
  );
}

function InputField({
  label,
  value,
  onChange,
  type = 'text',
  name,
  autoComplete,
  placeholder = '',
  required = false,
}: {
  label: string;
  value: string;
  onChange: (val: string) => void;
  type?: string;
  name?: string;
  autoComplete?: string;
  placeholder?: string;
  required?: boolean;
}) {
  return (
    <div>
      <label className="block text-sm font-medium mb-1">{label}</label>
      <input
        name={name}
        type={type}
        autoComplete={autoComplete}
        required={required}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
      />
    </div>
  );
}

function AlertBox({ type, message }: { type: 'error' | 'success'; message: string }) {
  return (
    <div
      className={`flex items-start gap-2 p-3 rounded-xl text-xs font-medium ${
        type === 'error'
          ? 'bg-rose-50 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300'
          : 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
      }`}
    >
      {type === 'error' ? <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" /> : <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />}
      <span>{message}</span>
    </div>
  );
}
