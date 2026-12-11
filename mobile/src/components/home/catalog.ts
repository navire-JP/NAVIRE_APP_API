/**
 * Encarts de l'accueil, repris de embeds/home_minimal.html : même catalogue,
 * mêmes visuels, même règle des six cases (un encart haut en compte deux).
 * La disposition est gardée sur le téléphone (nv_home_min_widgets).
 */
import { getItem, setItem } from '@/lib/storage';
import type { IconName } from '@/components/Icon';

export type WidgetKey =
  | 'prepa' | 'profil' | 'agenda' | 'agenda_min' | 'actu' | 'article' | 'cours' | 'favori'
  | 'fichiers' | 'classement' | 'series' | 'qcm' | 'flashcards' | 'discord' | 'ai' | 'posts'
  | 'fichiers_xl' | 'fil_xl' | 'classement_xl' | 'parrainage' | 'ambassadeur' | 'linkedin' | 'notes';

/** Une case : un encart, ou deux encarts fusionnés en carrousel. */
export type Slot = WidgetKey | [WidgetKey, WidgetKey];

export const ART = {
  certification: require('../../../assets/certification.png'),
  agenda: require('../../../assets/home-agenda.png'),
  diamant: require('../../../assets/files-diamant.png'),
  articles: require('../../../assets/NAVIRE_Articles_icon.png'),
  fichiers: require('../../../assets/home-fichiers.png'),
  cristal: require('../../../assets/files-cristal.png'),
  rang: require('../../../assets/profil-rang.png'),
  deepwork: require('../../../assets/profil-deepwork.png'),
  qcm: require('../../../assets/profil-qcm.png'),
  logo: require('../../../assets/logo.png'),
  veilles: require('../../../assets/home-veilles.png'),
  cours: require('../../../assets/home-cours.png'),
} as const;

export type WidgetDef = {
  label: string;
  art?: number;
  tall?: boolean;
  /** Pastille de couleur à la place d'un visuel. */
  tile?: [string, IconName];
};

export const WIDGETS: Record<WidgetKey, WidgetDef> = {
  prepa: { label: "Prép'AdJuris", art: ART.certification },
  profil: { label: 'Profil', tile: ['#2A3350', 'user'] },
  agenda: { label: 'Agenda', art: ART.agenda },
  agenda_min: { label: 'Agenda résumé', art: ART.agenda },
  actu: { label: 'Dernière actu', art: ART.diamant },
  article: { label: 'Dernier article', art: ART.articles },
  cours: { label: 'Dernier cours', art: ART.fichiers },
  favori: { label: 'Cours favoris', art: ART.fichiers },
  fichiers: { label: 'Mes fichiers', art: ART.cristal },
  classement: { label: 'Classement', art: ART.rang },
  series: { label: 'Séries', art: ART.deepwork },
  qcm: { label: 'QCM', art: ART.qcm },
  flashcards: { label: 'Flashcards', art: ART.diamant },
  discord: { label: 'Discord', tile: ['#5865F2', 'discord'] },
  ai: { label: 'NAVIRE AI', art: ART.logo },
  posts: { label: 'Derniers posts', art: ART.logo },
  fichiers_xl: { label: 'Mes fichiers', art: ART.fichiers, tall: true },
  fil_xl: { label: 'Le fil', art: ART.logo, tall: true },
  classement_xl: { label: 'Classement', art: ART.rang, tall: true },
  parrainage: { label: 'Parrainage', tile: ['#1F8A5B', 'gift'] },
  ambassadeur: { label: 'Ambassadeur', tile: ['#4F7DFF', 'star'] },
  linkedin: { label: 'LinkedIn', tile: ['#0A66C2', 'linkedin'] },
  notes: { label: 'Notes', tile: ['#B8860B', 'pen'] },
};

export const W_KEY = 'nv_home_min_widgets';
export const FAV_KEY = 'nv_home_min_favs';
export const NOTE_KEY = 'nv_home_min_note';
export const W_MAX = 6;
export const FAV_MAX = 3;
export const NOTE_MAX = 2000;
export const W_DEFAULT: Slot[] = ['classement', 'agenda', 'profil', 'fichiers', 'actu', 'article'];

export const isTall = (s: Slot) => !Array.isArray(s) && !!WIDGETS[s]?.tall;
export const cellsOf = (s: Slot) => (isTall(s) ? 2 : 1);
export const cellsUsed = (list: Slot[]) => list.reduce((n, s) => n + cellsOf(s), 0);
export const slotKeys = (s: Slot): WidgetKey[] => (Array.isArray(s) ? s : [s]);
export const slotLabel = (s: Slot) => slotKeys(s).map((k) => WIDGETS[k].label).join(' + ');

/** Retire les doublons et les clés inconnues, puis garde six cases au plus. */
export function cleanSlots(v: unknown): Slot[] {
  const seen = new Set<string>();
  const out: Slot[] = [];
  (Array.isArray(v) ? v : []).forEach((s: unknown) => {
    if (Array.isArray(s)) {
      const ks = s.filter((k): k is WidgetKey => typeof k === 'string' && k in WIDGETS && !WIDGETS[k as WidgetKey].tall && !seen.has(k) && !!seen.add(k)).slice(0, 2);
      if (ks.length === 2) out.push([ks[0], ks[1]]);
      else if (ks.length === 1) out.push(ks[0]);
    } else if (typeof s === 'string' && s in WIDGETS && !seen.has(s)) {
      seen.add(s);
      out.push(s as WidgetKey);
    }
  });
  const kept: Slot[] = [];
  let n = 0;
  out.forEach((s) => { const c = cellsOf(s); if (n + c <= W_MAX) { kept.push(s); n += c; } });
  return kept;
}

export async function loadWidgets(): Promise<Slot[]> {
  try {
    const v = cleanSlots(JSON.parse((await getItem(W_KEY)) || 'null'));
    if (v.length) return v;
  } catch {}
  return cleanSlots(W_DEFAULT);
}

export async function saveWidgets(list: Slot[]): Promise<Slot[]> {
  const clean = cleanSlots(list);
  await setItem(W_KEY, JSON.stringify(clean)).catch(() => {});
  return clean;
}

export type Fav = { id: number; titre: string; kind?: string; matiere?: string; niveau?: string; minutes?: number | null };

export async function loadFavs(): Promise<Fav[]> {
  try {
    const v = JSON.parse((await getItem(FAV_KEY)) || '[]');
    return Array.isArray(v) ? v.filter((x) => x && x.id).slice(0, FAV_MAX) : [];
  } catch {
    return [];
  }
}

export async function saveFavs(list: Fav[]) {
  await setItem(FAV_KEY, JSON.stringify(list.slice(0, FAV_MAX))).catch(() => {});
}

/**
 * Place les cases sur deux colonnes (comme le site sur petit écran :
 * grid-auto-flow: row dense). L'annonce verticale prend la colonne de gauche
 * des deux premières lignes ; un encart haut prend deux lignes.
 */
export function pack2(items: { h: 1 | 2 }[]): { c: number; r: number; h: number }[] {
  const used = new Set<string>();
  const free = (c: number, r: number) => !used.has(`${c}:${r}`);
  return items.map((it) => {
    for (let r = 0; r < 40; r++) {
      for (let c = 0; c < 2; c++) {
        if (it.h === 2 ? free(c, r) && free(c, r + 1) : free(c, r)) {
          used.add(`${c}:${r}`);
          if (it.h === 2) used.add(`${c}:${r + 1}`);
          return { c, r, h: it.h };
        }
      }
    }
    return { c: 0, r: 0, h: it.h };
  });
}
