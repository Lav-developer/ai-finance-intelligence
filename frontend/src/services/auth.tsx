import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { API } from "./api";
import type { ApiUser, Profile } from "./api";

interface AuthState {
  user: ApiUser | null;
  profile: Profile | null;
  loading: boolean;
}

interface AuthContextValue extends AuthState {
  refresh: () => Promise<void>;
  logout: () => void;
  hasToken: boolean;
  setProfile: (p: Profile) => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<ApiUser | null>(null);
  const [profile, setProfileState] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);

  const hasToken = !!API.token;

  const refresh = useCallback(async () => {
    if (!API.token) {
      setUser(null);
      setProfileState(null);
      setLoading(false);
      return;
    }
    try {
      const u = await API.me();
      setUser(u);
      try {
        const p = await API.getProfile();
        setProfileState(p);
      } catch {
        setProfileState(null);
      }
    } catch {
      API.clearToken();
      setUser(null);
      setProfileState(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const logout = useCallback(() => {
    API.clearToken();
    setUser(null);
    setProfileState(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, profile, loading, refresh, logout, hasToken, setProfile: setProfileState }),
    [user, profile, loading, refresh, logout, hasToken]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
