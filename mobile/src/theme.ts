/**
 * Charte NAVIRE, reprise des embeds (lib.html, navire_ai.html, home.html) :
 * fond très sombre, panneaux blancs translucides sans traits marqués,
 * accent bleu #7AA7FF, bouton principal blanc, Inter + IBM Plex Mono,
 * Source Serif 4 pour la lecture des cours.
 */
export const colors = {
  bg: '#0A0A12',
  bgRaised: '#0F1019',
  sheet: '#14151F',
  panel: 'rgba(255,255,255,0.035)',
  panel2: 'rgba(255,255,255,0.06)',
  panel3: 'rgba(255,255,255,0.1)',
  line: 'rgba(255,255,255,0.07)',
  line2: 'rgba(255,255,255,0.14)',
  text: '#FFFFFF',
  text2: 'rgba(255,255,255,0.72)',
  text3: 'rgba(255,255,255,0.45)',
  text4: 'rgba(255,255,255,0.28)',
  blue: '#7AA7FF',
  blueHi: '#B5CDFF',
  blueDeep: '#4F7DFF',
  blueSoft: 'rgba(122,167,255,0.1)',
  blueLine: 'rgba(122,167,255,0.35)',
  ink: '#0A0A12',
  green: '#5BE3A3',
  yellow: '#FFD166',
  red: '#FF6B6B',
  orange: '#FF9F5A',
  violet: '#B48CFF',
} as const;

export const fonts = {
  light: 'Inter_300Light',
  regular: 'Inter_400Regular',
  medium: 'Inter_500Medium',
  semibold: 'Inter_600SemiBold',
  bold: 'Inter_700Bold',
  black: 'Inter_800ExtraBold',
  mono: 'IBMPlexMono_400Regular',
  monoBold: 'IBMPlexMono_600SemiBold',
  serif: 'SourceSerif4_400Regular',
  serifItalic: 'SourceSerif4_400Regular_Italic',
  serifBold: 'SourceSerif4_600SemiBold',
} as const;

export const radius = { sm: 8, md: 14, lg: 16, xl: 20, pill: 99 } as const;

export const space = { xs: 4, sm: 8, md: 12, lg: 16, xl: 20, xxl: 28 } as const;

/** Rubriques de la veille : une teinte par rubrique (pastilles). */
export const rubriqueColor: Record<string, string> = {
  civil: '#7AA7FF',
  penal: '#FF8A8A',
  public: '#5BE3A3',
  affaires: '#FFD166',
  general: '#B48CFF',
};

/** Libellés des formats NAVIRE Lib (app/routers/lib.py, KINDS). */
export const libKindLabel: Record<string, string> = {
  cours: 'Cours',
  fiche: 'Fiche',
  fiche_arret: "Fiche d'arrêt",
  commentaire: 'Commentaire',
  dissertation: 'Dissertation',
  cas_pratique: 'Cas pratique',
};

/** Hauteur réservée en bas des listes des onglets, pour ne pas passer sous le dock. */
export const TAB_BAR_SPACE = 110;
