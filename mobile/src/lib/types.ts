/** Formes des réponses de l'API NAVIRE utilisées par l'app (champs lus seulement). */

export type Me = {
  id: number;
  email: string;
  username: string | null;
  avatar_url: string | null;
  university: string | null;
  study_level: string | null;
  score: number;
  plan: string;
  is_admin: boolean;
  is_ambassador: boolean;
  is_parrain: boolean;
  is_charge_td: boolean;
  badges: string[];
  discord_linked: boolean;
  onboarding_done: boolean;
  files_limit: number | null;
  qcm_per_day: number | null;
};

export type Author = { id: number; name: string; avatar_url: string | null; role?: string | null; university?: string | null };

export type Actu = {
  id: number;
  title: string;
  essentiel: string;
  impact: string;
  category: string;
  category_label: string;
  source_url: string | null;
  source_name: string | null;
  published_at: string | null;
  reading_minutes: number | null;
  is_read: boolean;
  is_saved: boolean;
  author: Author | null;
  kind: 'actu' | 'article' | string;
  url: string | null;
  slug: string | null;
  page_url: string | null;
  body_html?: string;
};

export type ActusPage = { total: number; offset: number; has_more: boolean; items: Actu[] };

export type Rubrique = { key: string; label: string; count: number; week_count: number };

export type LibItem = {
  id: number;
  kind: string;
  niveau: string;
  matiere: string;
  titre: string;
  sous_titre: string;
  kicker: string;
  maj: string;
  description: string;
  image_url: string | null;
  plus: boolean;
  acces: 'libre' | 'compte' | 'membre' | string;
  perso: boolean;
  prepa: boolean;
  verrouille: boolean;
  nb_etapes: number;
  nb_points_passage: number;
  valides: number;
  progression_pct: number;
  minutes: number | null;
  slug: string | null;
  page_url: string | null;
  favori: boolean;
};

export type LibBlock =
  | { id: string; t: 'h1' | 'h2' | 'h3' | 'p' | 'quote' | 'goal' | 'pdp'; html: string; text: string }
  | { id: string; t: 'table'; rows: string[][] }
  | { id: string; t: string; html?: string; text?: string; rows?: string[][] };

export type LibPlanEntry = { id: string; level: number; text: string; locked: boolean };

export type LibDocument = {
  mode: 'lib' | 'plus';
  document: LibItem;
  plan: LibPlanEntry[];
  blocks: LibBlock[];
  teaser: LibBlock[];
  gate: null | { type: 'compte'; lus: number; total: number } | { type: string; [k: string]: unknown };
};

export type FeedItem = {
  type: 'post' | 'actu' | 'article' | 'cours';
  id: number;
  date: string | null;
  title: string | null;
  text: string;
  author: Author | null;
  image_url?: string | null;
  document?: { url: string; name: string; size: number } | null;
  category?: string;
  category_label?: string;
  source_name?: string | null;
  kind?: string;
  niveau?: string;
  minutes?: number | null;
  is_saved?: boolean;
  saves_count?: number;
};

export type FeedPage = { offset: number; limit: number; total: number; has_more: boolean; items: FeedItem[] };

export type CalItem = {
  id: string;
  type: 'cours' | 'devoir' | 'evenement';
  titre: string;
  sous_titre: string | null;
  date: string;
  duree_minutes: number | null;
  annule: boolean;
  lien: string | null;
};

export type Dashboard = {
  user: {
    id: number;
    username: string;
    avatar_url: string | null;
    banner_url: string | null;
    university: string;
    study_level: string;
    plan: string;
    plan_label: string;
    elo: number;
    rank: number;
    tier: string;
    next_tier: string | null;
    next_tier_min: number | null;
    progress: number;
    streak: number;
  };
  prepa: { inscrit: boolean; niveau: string | null; matieres: string[] };
  actu: (Partial<Actu> & { id: number; title: string; today?: boolean }) | null;
  article: (Partial<Actu> & { id: number; title: string }) | null;
  cours: { id: number; kind: string; titre: string; sous_titre: string; niveau: string; minutes?: number } | null;
  fichiers: { total: number; items: { id: number; name: string; size_bytes: number; created_at: string }[] };
  calendrier: CalItem[];
  annonces: { id: number; titre: string; sous_titre: string | null; image_url: string | null; bouton_label: string | null; bouton_url: string | null }[];
  discord?: { linked: boolean; invite_url: string | null; server_url: string | null; cours_url: string | null; channel_url: string | null };
  devoir?: {
    mode: 'prepa' | 'promo';
    a_faire?: { id: number; titre: string; ouvre_le: string; ferme_le: string; etat: 'ouverte' | 'a_venir'; matiere: string | null }[];
  };
};

export type VeilleState = { read_today: number; goal: number; goal_reached: boolean; streak: number };

/* ---------------------------------------------------------------- QCM */

export type UserFile = { id: number; filename_original: string; size_bytes: number; created_at: string; expires_at: string | null };
export type FilesPage = { items: UserFile[]; quota: { used: number; limit: number | null } };

export type QcmState =
  | { status: 'ready'; index: number; total: number; question: string; choices: string[]; generated_count?: number }
  | { status: 'generating'; detail?: string; generated_count?: number; total: number }
  | { status: 'done'; detail?: string; total: number }
  | { status: 'error'; detail?: string; total: number };

export type QcmAnswer = {
  status: 'answered' | 'already_answered' | 'done';
  index: number;
  total: number;
  correct_index: number;
  is_correct: boolean;
  explanation: string;
  elo_delta: number;
  new_elo: number;
};

/* ---------------------------------------------------------------- Flashcards */

export type Deck = { id: number; title: string; description: string | null; cards_count: number };
export type FlashCard = {
  id: number;
  deck_id: number;
  front: string;
  back: string;
  tags: string | null;
  source_type: string | null;
  source_file_id: number | null;
  source_pages: string | null;
};
export type StudyStart = { session_id: string; total: number; index: number; card: FlashCard };
export type StudyNext = { status: 'ready' | 'done'; total: number; index: number; card: FlashCard | null; stats: { correct?: number; wrong?: number } | null };

export type ClassementItem = {
  rank: number;
  id: number;
  username: string;
  avatar_url: string | null;
  banner_url: string | null;
  elo: number;
  /** Elo (général) ou elo gagné sur la période (30j, 7j). */
  score: number;
  tier: string;
  university: string | null;
  study_level: string | null;
  gain_7j: number;
  is_current_user: boolean;
};

export type Classement = {
  periode: string;
  total_joueurs: number;
  items: ClassementItem[];
  me: ClassementItem | null;
};

export type ChatSource = { type?: string; kind: string; label: string; url: string | null; doc?: string };

export type ChatMessage = { role: 'user' | 'assistant'; content: string; sources?: ChatSource[]; tier?: string; pending?: boolean; error?: boolean };

export type Tier = { id: string; label: string; emoji: string; description: string; cost: number };

export type Quota = {
  plan: string;
  used: number;
  limit: number | null;
  remaining: number | null;
  credits: { allowance: number; bonus: number; used: number; balance: number; resets_at: string };
  tiers: Tier[];
};

export type Conversation = { id: number; title: string | null; mode: string; updated_at: string; message_count: number };
