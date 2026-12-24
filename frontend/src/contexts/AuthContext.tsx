import { createContext, useContext, useEffect, useMemo, useState } from "react";

import { apiRequest, setAccessToken } from "../services/api";

export type User = { id: string; name: string; email: string; created_at?: string | null };
type AuthResponse = { access_token: string; user: User };
type AuthContextValue = { user: User | null; loading: boolean; login: (email: string, password: string) => Promise<void>; register: (name: string, email: string, password: string) => Promise<void>; logout: () => Promise<void> };

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest<AuthResponse>("/auth/refresh", { method: "POST" })
      .then((result) => { setAccessToken(result.access_token); setUser(result.user); })
      .catch(() => setAccessToken(null))
      .finally(() => setLoading(false));
  }, []);

  const value = useMemo<AuthContextValue>(() => ({
    user,
    loading,
    async login(email, password) {
      const result = await apiRequest<AuthResponse>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
      setAccessToken(result.access_token);
      setUser(result.user);
    },
    async register(name, email, password) {
      const result = await apiRequest<AuthResponse>("/auth/register", { method: "POST", body: JSON.stringify({ name, email, password }) });
      setAccessToken(result.access_token);
      setUser(result.user);
    },
    async logout() {
      await apiRequest<void>("/auth/logout", { method: "POST" }).catch(() => undefined);
      setAccessToken(null);
      setUser(null);
    },
  }), [loading, user]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}

