import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiClient } from '../api/client';

export interface User {
  id: string;
  full_name: string;
  email: string;
  mobile_number: string;
  college_name: string;
  is_verified: boolean;
  created_at: string;
}

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  darkMode: boolean;
  toggleDarkMode: () => void;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    full_name: string;
    email: string;
    mobile_number: string;
    password: string;
    college_name: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [darkMode, setDarkMode] = useState(() => localStorage.getItem('applymate_theme') === 'dark');

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
      localStorage.setItem('applymate_theme', 'dark');
    } else {
      document.documentElement.classList.remove('dark');
      localStorage.setItem('applymate_theme', 'light');
    }
  }, [darkMode]);

  const toggleDarkMode = () => setDarkMode((d) => !d);

  const refreshUser = async () => {
    const token = localStorage.getItem('applymate_access_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await apiClient.get<User>('/auth/me');
      setUser(data);
    } catch {
      localStorage.removeItem('applymate_access_token');
      localStorage.removeItem('applymate_refresh_token');
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const { data } = await apiClient.post('/auth/login', { email, password });
    localStorage.setItem('applymate_access_token', data.access_token);
    localStorage.setItem('applymate_refresh_token', data.refresh_token);
    setUser(data.user);
  };

  const register = async (payload: {
    full_name: string;
    email: string;
    mobile_number: string;
    password: string;
    college_name: string;
  }) => {
    const { data } = await apiClient.post('/auth/register', payload);
    localStorage.setItem('applymate_access_token', data.access_token);
    localStorage.setItem('applymate_refresh_token', data.refresh_token);
    setUser(data.user);
  };

  const logout = async () => {
    const refreshToken = localStorage.getItem('applymate_refresh_token');
    try {
      await apiClient.post('/auth/logout', { refresh_token: refreshToken });
    } catch {
      // Ignore network errors during logout
    } finally {
      localStorage.removeItem('applymate_access_token');
      localStorage.removeItem('applymate_refresh_token');
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, darkMode, toggleDarkMode, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
