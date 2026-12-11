const MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
const MOIS_LONG = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
const JOURS = ['dim.', 'lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.'];

/** « à l'instant », « il y a 3 h », « hier », « 12 nov. », « 12 nov. 2025 ». */
export function timeAgo(iso?: string | null): string {
  if (!iso) return '';
  const d = new Date(iso);
  const s = (Date.now() - d.getTime()) / 1000;
  if (s < 60) return "à l'instant";
  if (s < 3600) return `il y a ${Math.floor(s / 60)} min`;
  if (s < 86400) return `il y a ${Math.floor(s / 3600)} h`;
  if (s < 172800) return 'hier';
  if (s < 7 * 86400) return `il y a ${Math.floor(s / 86400)} j`;
  const sameYear = d.getFullYear() === new Date().getFullYear();
  return `${d.getDate()} ${MOIS[d.getMonth()]}${sameYear ? '' : ' ' + d.getFullYear()}`;
}

export function longDate(iso?: string | null): string {
  if (!iso) return '';
  const d = new Date(iso);
  return `${d.getDate()} ${MOIS_LONG[d.getMonth()]} ${d.getFullYear()}`;
}

/** « lun. 14 déc. · 18:30 » */
export function eventDate(iso: string): string {
  const d = new Date(iso);
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  return `${JOURS[d.getDay()]} ${d.getDate()} ${MOIS[d.getMonth()]} · ${hh}:${mm}`;
}

export function greeting(): string {
  const h = new Date().getHours();
  if (h < 5) return 'Bonne nuit';
  if (h < 18) return 'Bonjour';
  return 'Bonsoir';
}

/** Rangs Elo (app/services/elo.py) : « consultant or » → « Consultant Or ». */
export function tierLabel(tier?: string | null): string {
  if (!tier) return '';
  return tier.split(' ').map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

export function tierColor(tier?: string | null): string {
  const t = (tier || '').toLowerCase();
  if (t.includes('polaris')) return '#B5CDFF';
  if (t.includes('partner')) return '#B48CFF';
  if (t.includes('senior')) return '#5BE3A3';
  if (t.includes(' or')) return '#FFD166';
  if (t.includes('argent')) return '#D7DCE6';
  if (t.includes('bronze')) return '#E0A07A';
  return '#7AA7FF';
}

export function planLabel(plan?: string | null): string {
  const p = (plan || 'free').toLowerCase();
  if (p === 'free') return 'Free';
  if (p.includes('plus') || p.includes('+')) return 'Membre+';
  if (p.includes('prepa') || p.includes('adjuris')) return 'Prépa';
  return 'Membre';
}

export function stripTags(html: string): string {
  return html.replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
}

export function initials(name?: string | null): string {
  return (name || '?').trim().charAt(0).toUpperCase();
}
