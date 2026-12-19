import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Layout } from './components/Layout';
import { ForgotPasswordPage, LoginPage, RegisterPage } from './pages/AuthPages';
import { DashboardPage } from './pages/DashboardPage';
import { PlacementInboxPage } from './pages/PlacementInboxPage';
import { ProfilePage } from './pages/ProfilePage';
import { ResumesPage } from './pages/ResumesPage';
import { SmartApplyPage } from './pages/SmartApplyPage';
import { AutofillPage } from './pages/AutofillPage';
import { MessagesPage } from './pages/MessagesPage';
import { AssistantPage } from './pages/AssistantPage';
import { ApplicationsPage } from './pages/ApplicationsPage';
import { HelpPage, IntegrationsPage, NotificationsPage, SettingsPage } from './pages/OtherPages';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="min-h-screen flex items-center justify-center text-slate-500">Loading ApplyMate...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />

          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="placement-inbox" element={<PlacementInboxPage />} />
            <Route path="profile" element={<ProfilePage />} />
            <Route path="resumes" element={<ResumesPage />} />
            <Route path="smart-apply" element={<SmartApplyPage />} />
            <Route path="autofill" element={<AutofillPage />} />
            <Route path="messages" element={<MessagesPage />} />
            <Route path="assistant" element={<AssistantPage />} />
            <Route path="applications" element={<ApplicationsPage />} />
            <Route path="notifications" element={<NotificationsPage />} />
            <Route path="integrations" element={<IntegrationsPage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="help" element={<HelpPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
