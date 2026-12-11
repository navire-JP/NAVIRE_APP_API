import Constants from 'expo-constants';

const extra = (Constants.expoConfig?.extra ?? {}) as { apiUrl?: string; siteUrl?: string };

/** API NAVIRE (FastAPI sur Render). Surcharge possible : EXPO_PUBLIC_API_URL. */
export const API_URL = (process.env.EXPO_PUBLIC_API_URL || extra.apiUrl || 'https://navire-app-api.onrender.com').replace(/\/$/, '');

/** Site public : inscription, offres, pages non encore portées dans l'app. */
export const SITE_URL = (extra.siteUrl || 'https://navire-ai.com').replace(/\/$/, '');

export const LINKS = {
  register: `${SITE_URL}/register`,
  subscribe: `${SITE_URL}/subscribe`,
  prepa: `${SITE_URL}/prepa`,
  cgu: `${SITE_URL}/cgu`,
  qcm: `${SITE_URL}/qcm`,
  flashcards: `${SITE_URL}/flashcards`,
  fichiers: `${SITE_URL}/files`,
  profilWeb: `${SITE_URL}/profil`,
  parrainage: `${SITE_URL}/parrainage`,
  ambassadeur: `${SITE_URL}/ambassadeur`,
  linkedin: 'https://www.linkedin.com/company/navire-ai/',
};
