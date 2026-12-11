import { API_URL } from './config';

export class ApiError extends Error {
  status: number;
  code?: string;
  data?: unknown;
  constructor(status: number, message: string, code?: string, data?: unknown) {
    super(message);
    this.status = status;
    this.code = code;
    this.data = data;
  }
}

let token: string | null = null;
let onUnauthorized: (() => void) | null = null;

export function setToken(t: string | null) { token = t; }
export function getToken() { return token; }
export function setUnauthorizedHandler(fn: (() => void) | null) { onUnauthorized = fn; }

type Query = Record<string, string | number | boolean | null | undefined>;

function buildUrl(path: string, query?: Query) {
  const url = new URL(path.startsWith('http') ? path : API_URL + path);
  if (query) {
    for (const [k, v] of Object.entries(query)) {
      if (v !== undefined && v !== null && v !== '') url.searchParams.set(k, String(v));
    }
  }
  return url.toString();
}

/** Message lisible depuis les réponses FastAPI (detail texte, objet ou liste pydantic). */
function messageFrom(data: any, status: number): { message: string; code?: string } {
  const d = data?.detail ?? data;
  if (typeof d === 'string') return { message: d };
  if (Array.isArray(d)) {
    const first = d[0];
    const field = Array.isArray(first?.loc) ? first.loc[first.loc.length - 1] : '';
    if (field === 'email') return { message: 'Adresse email invalide.' };
    if (field === 'password' || field === 'new_password') return { message: 'Le mot de passe doit faire au moins 8 caractères.' };
    return { message: first?.msg || 'Requête invalide.' };
  }
  if (d && typeof d === 'object') return { message: d.message || 'Erreur.', code: d.code };
  if (status >= 500) return { message: 'Le serveur NAVIRE ne répond pas. Réessaie dans un instant.' };
  return { message: 'Une erreur est survenue.' };
}

export async function api<T = any>(
  path: string,
  opts: { method?: string; body?: unknown; query?: Query; timeoutMs?: number; auth?: boolean } = {},
): Promise<T> {
  const { method = 'GET', body, query, timeoutMs = 45000, auth = true } = opts;
  const headers: Record<string, string> = { Accept: 'application/json' };
  const isForm = typeof FormData !== 'undefined' && body instanceof FormData;
  if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json';
  if (auth && token) headers.Authorization = `Bearer ${token}`;

  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  let res: Response;
  try {
    res = await fetch(buildUrl(path, query), {
      method,
      headers,
      body: body === undefined ? undefined : isForm ? (body as FormData) : JSON.stringify(body),
      signal: ctrl.signal,
    });
  } catch (e: any) {
    throw new ApiError(0, e?.name === 'AbortError'
      ? 'Le serveur met du temps à répondre (il se réveille peut-être). Réessaie.'
      : 'Pas de connexion. Vérifie ton réseau.');
  } finally {
    clearTimeout(timer);
  }

  const text = await res.text();
  let data: any = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }

  if (!res.ok) {
    if (res.status === 401 && auth && token && onUnauthorized) onUnauthorized();
    const { message, code } = messageFrom(data, res.status);
    throw new ApiError(res.status, message, code, data);
  }
  return data as T;
}
