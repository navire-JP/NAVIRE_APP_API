import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api, setToken, setUnauthorizedHandler } from './api';
import { getItem, setItem } from './storage';
import type { Me } from './types';

/** Même clé que les embeds du site (navire_token). */
const TOKEN_KEY = 'navire_token';
const GUEST_KEY = 'navire_guest';

type AuthState = {
  ready: boolean;
  user: Me | null;
  /** Visiteur : parcourt Lib, Actus et Classement sans compte. */
  guest: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signInWithToken: (token: string) => Promise<void>;
  signOut: () => Promise<void>;
  continueAsGuest: () => Promise<void>;
  refresh: () => Promise<void>;
};

const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [ready, setReady] = useState(false);
  const [user, setUser] = useState<Me | null>(null);
  const [guest, setGuest] = useState(false);

  const signOut = useCallback(async () => {
    setToken(null);
    setUser(null);
    setGuest(false);
    await setItem(TOKEN_KEY, null);
    await setItem(GUEST_KEY, null);
  }, []);

  const signInWithToken = useCallback(async (token: string) => {
    setToken(token);
    const me = await api<Me>('/auth/me');
    await setItem(TOKEN_KEY, token);
    await setItem(GUEST_KEY, null);
    setGuest(false);
    setUser(me);
  }, []);

  const signIn = useCallback(async (email: string, password: string) => {
    const res = await api<{ access_token: string }>('/auth/login', {
      method: 'POST',
      body: { email: email.trim().toLowerCase(), password },
      auth: false,
    });
    await signInWithToken(res.access_token);
  }, [signInWithToken]);

  const continueAsGuest = useCallback(async () => {
    await setItem(GUEST_KEY, '1');
    setGuest(true);
  }, []);

  const refresh = useCallback(async () => {
    try { setUser(await api<Me>('/auth/me')); } catch {}
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => { signOut(); });
    (async () => {
      try {
        const saved = await getItem(TOKEN_KEY);
        if (saved) {
          setToken(saved);
          try {
            setUser(await api<Me>('/auth/me', { timeoutMs: 60000 }));
          } catch (e: any) {
            // Jeton expiré : retour à l'accueil. Réseau coupé : on garde le jeton.
            if (e?.status === 401) await signOut();
          }
        } else if (await getItem(GUEST_KEY)) {
          setGuest(true);
        }
      } finally {
        setReady(true);
      }
    })();
    return () => setUnauthorizedHandler(null);
  }, [signOut]);

  const value = useMemo(
    () => ({ ready, user, guest, signIn, signInWithToken, signOut, continueAsGuest, refresh }),
    [ready, user, guest, signIn, signInWithToken, signOut, continueAsGuest, refresh],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error('useAuth hors de AuthProvider');
  return v;
}
