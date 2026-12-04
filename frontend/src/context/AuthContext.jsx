import React, { useState, useEffect, useCallback } from 'react';
import { adminApi, getAdminToken, setAdminToken, clearAdminToken } from '../api/client';
import { AuthContext } from './useAuth';

export const AuthProvider = ({ children }) => {
  const [adminEnabled, setAdminEnabled] = useState(true);
  const [isAdmin, setIsAdmin] = useState(false);
  const [adminUser, setAdminUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);

  const refreshAuth = useCallback(async () => {
    setAuthLoading(true);
    try {
      const status = await adminApi.getStatus();
      const enabled = Boolean(status?.admin_enabled);
      setAdminEnabled(enabled);

      if (!enabled) {
        clearAdminToken();
        setIsAdmin(false);
        setAdminUser(null);
        return;
      }

      if (getAdminToken()) {
        try {
          const me = await adminApi.me();
          setIsAdmin(Boolean(me?.authenticated));
          setAdminUser(me?.username || 'admin');
        } catch {
          clearAdminToken();
          setIsAdmin(false);
          setAdminUser(null);
        }
      } else {
        setIsAdmin(false);
        setAdminUser(null);
      }
    } catch {
      setIsAdmin(false);
      setAdminUser(null);
    } finally {
      setAuthLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAuth();
  }, [refreshAuth]);

  const login = useCallback(async (username, password) => {
    const res = await adminApi.login(username, password);
    setAdminToken(res.token);
    setAdminEnabled(true);
    setIsAdmin(true);
    setAdminUser(res.username || username);
    return res;
  }, []);

  const logout = useCallback(() => {
    clearAdminToken();
    setIsAdmin(false);
    setAdminUser(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        adminEnabled,
        isAdmin,
        adminUser,
        authLoading,
        login,
        logout,
        refreshAuth,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};
