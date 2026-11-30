"use client";

import { useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useState } from "react";

import { api, ApiError, token, type Me } from "./api";

type Ctx = {
  me: Me | null;
  loading: boolean;
  refresh: () => Promise<void>;
  signIn: (t: string, me: Me) => void;
  signOut: () => void;
};

const SessionCtx = createContext<Ctx | null>(null);

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    if (!token.get()) {
      setMe(null);
      setLoading(false);
      return;
    }
    try {
      setMe(await api.me());
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) token.set(null);
      setMe(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- loading the signed-in user once on mount
    refresh();
  }, [refresh]);

  const signIn = (t: string, user: Me) => {
    token.set(t);
    setMe(user);
  };
  const signOut = () => {
    token.set(null);
    setMe(null);
  };

  return <SessionCtx.Provider value={{ me, loading, refresh, signIn, signOut }}>{children}</SessionCtx.Provider>;
}

export function useSession() {
  const c = useContext(SessionCtx);
  if (!c) throw new Error("useSession outside SessionProvider");
  return c;
}

/** Redirects to /start when signed out (or to the right home when the role doesn't match). */
export function useRequire(role?: Me["role"]) {
  const s = useSession();
  const router = useRouter();
  useEffect(() => {
    if (s.loading) return;
    if (!s.me) router.replace("/start");
    else if (role && s.me.role !== role) router.replace(homeFor(s.me.role));
  }, [s.loading, s.me, role, router]);
  return s;
}

export const homeFor = (role: Me["role"]) =>
  role === "school_admin" ? "/school" : role === "receiver" ? "/receive" : "/home";
