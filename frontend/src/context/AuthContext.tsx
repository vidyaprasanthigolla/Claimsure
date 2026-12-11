import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { toast } from 'react-toastify';
import {
  clearStoredSession,
  getStoredToken,
  getStoredUserJson,
  registerUnauthorizedHandler,
  setStoredSession,
} from '../services/api';
import { authService, type LoginPayload } from '../services/authService';
import type { User, UserRole } from '../types';

interface AuthContextValue {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isInitializing: boolean;
  login: (payload: LoginPayload) => Promise<User>;
  logout: (reason?: string) => void;
  refreshUser: () => Promise<void>;
  hasRole: (...roles: UserRole[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    const raw = getStoredUserJson();
    if (!raw) return null;
    try {
      return JSON.parse(raw) as User;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState<string | null>(() => getStoredToken());
  const [isInitializing, setIsInitializing] = useState<boolean>(true);

  const logout = useCallback((reason?: string) => {
    clearStoredSession();
    setToken(null);
    setUser(null);
    if (reason) {
      toast.warning(reason);
    }
  }, []);

  useEffect(() => {
    registerUnauthorizedHandler(() => {
      logout('Your session has expired. Please sign in again.');
    });
  }, [logout]);

  const refreshUser = useCallback(async () => {
    const existingToken = getStoredToken();
    if (!existingToken) {
      setIsInitializing(false);
      return;
    }
    try {
      const me = await authService.getCurrentUser();
      setUser(me);
      setToken(existingToken);
      setStoredSession(existingToken, JSON.stringify(me));
    } catch {
      clearStoredSession();
      setToken(null);
      setUser(null);
    } finally {
      setIsInitializing(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const login = useCallback(async (payload: LoginPayload): Promise<User> => {
    const res = await authService.login(payload);
    setStoredSession(res.access_token, JSON.stringify(res.user));
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  }, []);

  const hasRole = useCallback(
    (...roles: UserRole[]) => {
      if (!user) return false;
      return roles.includes(user.role);
    },
    [user]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: Boolean(token && user),
        isInitializing,
        login,
        logout,
        refreshUser,
        hasRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider.');
  }
  return ctx;
}

export function getRoleHomePath(role: UserRole): string {
  switch (role) {
    case 'CUSTOMER':
      return '/customer/dashboard';
    case 'REVIEWER':
      return '/reviewer/dashboard';
    case 'ADMIN':
      return '/admin/dashboard';
  }
}
