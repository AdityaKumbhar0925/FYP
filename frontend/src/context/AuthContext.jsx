import React, { useState, useEffect, useCallback } from 'react';
import { authApi, getAdminToken, setAdminToken, clearAdminToken } from '../api/client';
import { AuthContext } from './useAuth';

export const AuthProvider = ({ children }) => {
  const [adminEnabled, setAdminEnabled] = useState(true);
  const [user, setUser] = useState(null); // { username, role }
  const [authLoading, setAuthLoading] = useState(true);

  const refreshAuth = useCallback(async () => {
    setAuthLoading(true);
    try {
      const status = await authApi.getStatus();
      const enabled = Boolean(status?.admin_enabled);
      setAdminEnabled(enabled);

      if (getAdminToken()) {
        try {
          const me = await authApi.me();
          if (me?.authenticated && me?.username && me?.role) {
            if (!enabled && (me.role === 'admin' || me.role === 'instructor')) {
              clearAdminToken();
              setUser(null);
            } else {
              setUser({ username: me.username, role: me.role });
            }
          } else {
            clearAdminToken();
            setUser(null);
          }
        } catch {
          clearAdminToken();
          setUser(null);
        }
      } else {
        setUser(null);
      }
    } catch {
      setUser(null);
    } finally {
      setAuthLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAuth();
  }, [refreshAuth]);

  const login = useCallback(async (username, password) => {
    const res = await authApi.login(username, password);
    setAdminToken(res.token);
    const nextUser = { username: res.username || username, role: res.role };
    setUser(nextUser);
    return nextUser;
  }, []);

  const registerStudent = useCallback(async (username, password) => {
    const res = await authApi.register(username, password);
    setAdminToken(res.token);
    const nextUser = { username: res.username || username, role: res.role || 'student' };
    setUser(nextUser);
    return nextUser;
  }, []);

  const logout = useCallback(() => {
    clearAdminToken();
    setUser(null);
  }, []);

  const role = user?.role || null;
  const isAuthenticated = Boolean(user);
  const isAdmin = adminEnabled && role === 'admin';
  const isInstructor = adminEnabled && role === 'instructor';
  const canAccessStudio = adminEnabled && (role === 'admin' || role === 'instructor');
  const canPublish = adminEnabled && role === 'admin';

  return (
    <AuthContext.Provider
      value={{
        adminEnabled,
        user,
        adminUser: user?.username || null,
        role,
        isAuthenticated,
        isAdmin,
        isInstructor,
        canAccessStudio,
        canPublish,
        authLoading,
        login,
        registerStudent,
        logout,
        refreshAuth,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};
