import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Linking, Pressable, StyleSheet, Text, TextInput, View, useWindowDimensions } from 'react-native';
import { Image } from 'expo-image';
import { LinearGradient } from 'expo-linear-gradient';
import { router } from 'expo-router';
import * as WebBrowser from 'expo-web-browser';
import * as Haptics from 'expo-haptics';
import { Icon } from '@/components/Icon';
import { api } from '@/lib/api';
import { LINKS } from '@/lib/config';
import { tierLabel, timeAgo } from '@/lib/format';
import { getItem, setItem } from '@/lib/storage';
import type { Classement, Dashboard, FeedItem, FeedPage, LibItem, VeilleState } from '@/lib/types';
import { colors, fonts, libKindLabel } from '@/theme';
import {
  ART, FAV_MAX, NOTE_KEY, NOTE_MAX, WIDGETS, loadFavs, pack2, slotKeys, type Fav, type Slot, type WidgetKey,
} from './catalog';

const GAP = 10;
const R = 20;
const open = (url?: string | null) => { if (url) WebBrowser.openBrowserAsync(url).catch(() => Linking.openURL(url)); };
const tap = () => Haptics.selectionAsync().catch(() => {});
const DOTS: Record<string, string> = { cours: '#4F7DFF', devoir: '#E0A100', evenement: '#8B6CF0' };
const cap = (s?: string | null) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : '');
const fmtSize = (b?: number) => (!b ? '' : b > 1e6 ? `${(b / 1e6).toFixed(1)} Mo` : `${Math.max(1, Math.round(b / 1e3))} Ko`);
const heure = (iso: string) => new Date(iso).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
const dayKey = (d: Date) => `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`;

/** Données chargées à la demande, selon les encarts affichés. */
export type Extra = {
  podium?: Classement;
  veille?: VeilleState;
  posts?: FeedItem[];
  fil?: FeedItem[];
  catalogue?: LibItem[];
  parrain?: { status?: string; link?: string; eligible?: boolean };
  amb?: { status?: string; link?: string };
  favs?: Fav[];
};

export function useExtra(slots: Slot[], dashKey: unknown): [Extra, () => void] {
  const [x, setX] = useState<Extra>({});
  const [tick, setTick] = useState(0);
  const keys = useMemo(() => new Set(slots.flatMap(slotKeys)), [slots]);
  useEffect(() => {
    let alive = true;
    const put = (p: Partial<Extra>) => alive && setX((o) => ({ ...o, ...p }));
    if (keys.has('classement') || keys.has('classement_xl')) api<Classement>('/leaderboard/classement', { query: { limit: 6 } }).then((podium) => put({ podium })).catch(() => {});
    if (keys.has('series')) api<VeilleState>('/veille/state').then((veille) => put({ veille })).catch(() => {});
    if (keys.has('posts')) api<FeedPage>('/home/feed', { query: { type: 'post', limit: 2 } }).then((p) => put({ posts: p.items })).catch(() => put({ posts: [] }));
    if (keys.has('fil_xl')) api<FeedPage>('/home/feed', { query: { limit: 6 } }).then((p) => put({ fil: p.items })).catch(() => put({ fil: [] }));
    if (keys.has('favori')) {
      loadFavs().then((favs) => put({ favs }));
      api<{ items: LibItem[] }>('/lib/catalogue').then((c) => put({ catalogue: c.items })).catch(() => {});
    }
    if (keys.has('parrainage')) api<Extra['parrain']>('/parrainage/me').then((parrain) => put({ parrain: parrain || {} })).catch(() => put({ parrain: { status: 'none' } }));
    if (keys.has('ambassadeur')) api<Extra['amb']>('/ambassadors/me').then((amb) => put({ amb: amb || {} })).catch(() => put({ amb: { status: 'none' } }));
    return () => { alive = false; };
  }, [keys, dashKey, tick]);
  return [x, () => setTick((t) => t + 1)];
}

/* ================================================================ Grille */

export function HomeGrid({ d, slots, extra, onPickFav, onCustomize }: {
  d: Dashboard; slots: Slot[]; extra: Extra; onPickFav: () => void; onCustomize: () => void;
}) {
  const { width } = useWindowDimensions();
  const W = Math.min(width, 520) - 40;
  const cell = (W - GAP) / 2;

  const items = useMemo(() => [{ h: 2 as const }, ...slots.map((s) => ({ h: (!Array.isArray(s) && WIDGETS[s].tall ? 2 : 1) as 1 | 2 }))], [slots]);
  const pos = useMemo(() => pack2(items), [items]);
  // Cases vides restantes (jusqu'à 6 cases + l'annonce = 4 lignes)
  const used = new Set<string>();
  pos.forEach((p) => { used.add(`${p.c}:${p.r}`); if (p.h === 2) used.add(`${p.c}:${p.r + 1}`); });
  const empties: { c: number; r: number }[] = [];
  for (let r = 0; r < 4; r++) for (let c = 0; c < 2; c++) if (!used.has(`${c}:${r}`)) empties.push({ c, r });
  const rows = Math.max(4, ...pos.map((p) => p.r + p.h));
  const box = (p: { c: number; r: number; h?: number }) => ({
    position: 'absolute' as const, left: p.c * (cell + GAP), top: p.r * (cell + GAP), width: cell, height: (p.h ?? 1) * cell + ((p.h ?? 1) - 1) * GAP,
  });

  return (
    <View style={{ width: W, alignSelf: 'center', height: rows * cell + (rows - 1) * GAP }}>
      <View style={box(pos[0])}><Annonce d={d} /></View>
      {slots.map((s, i) => (
        <View key={slotKeys(s).join('+')} style={box(pos[i + 1])}>
          {Array.isArray(s)
            ? <Carousel keys={s} d={d} extra={extra} onPickFav={onPickFav} />
            : <Widget k={s} d={d} extra={extra} onPickFav={onPickFav} />}
        </View>
      ))}
      {empties.map((p) => (
        <Pressable key={`e${p.c}${p.r}`} style={[box(p), st.empty]} onPress={onCustomize}>
          <Icon name="plus" size={18} color={colors.text4} />
          <Text style={st.emptyTxt}>Ajouter</Text>
        </Pressable>
      ))}
    </View>
  );
}

/* ================================================================ Annonce verticale */

type Slide = { titre: string; sous_titre?: string | null; image_url?: string | null; bouton_label?: string | null; bouton_url?: string | null; medal?: number; tag?: string };

function Annonce({ d }: { d: Dashboard }) {
  const slides: Slide[] = d.annonces.length ? d.annonces : d.prepa.inscrit
    ? [{ titre: 'Pose ta question à NAVIRE AI', sous_titre: 'Une notion, un arrêt, une méthode : NAVIRE AI répond avec tes cours et ta veille.', bouton_label: 'Ouvrir NAVIRE AI', bouton_url: 'app:/navire-ai', medal: ART.logo, tag: 'NAVIRE AI' }]
    : [{ titre: "Fais-toi encadrer toute l'année", sous_titre: 'Un cours en direct chaque semaine, des devoirs corrigés par des chargés de TD, NAVIRE Lib+ et ton espace Prépa.', bouton_label: "Rejoindre la Prép'AdJuris", bouton_url: LINKS.subscribe, medal: ART.certification, tag: "Prép'AdJuris" }];
  const [i, setI] = useState(0);
  useEffect(() => {
    if (slides.length < 2) return;
    const t = setInterval(() => setI((k) => (k + 1) % slides.length), 7000);
    return () => clearInterval(t);
  }, [slides.length]);
  const a = slides[Math.min(i, slides.length - 1)];
  const go = () => {
    if (!a.bouton_url) return;
    if (a.bouton_url.startsWith('app:')) router.navigate(a.bouton_url.slice(4) as any);
    else open(a.bouton_url);
  };
  return (
    <Pressable onPress={go} style={[st.card, { padding: 0 }]}>
      {a.image_url ? (
        <>
          <Image source={{ uri: a.image_url }} style={StyleSheet.absoluteFill} contentFit="cover" transition={400} />
          <LinearGradient colors={['rgba(5,7,13,0.05)', 'rgba(5,7,13,0.7)', 'rgba(5,7,13,0.97)']} locations={[0.2, 0.55, 0.85]} style={StyleSheet.absoluteFill} />
        </>
      ) : (
        <LinearGradient colors={['rgba(79,125,255,0.24)', 'rgba(79,125,255,0)']} start={{ x: 0.2, y: 0 }} end={{ x: 0.6, y: 0.65 }} style={StyleSheet.absoluteFill} />
      )}
      {slides.length > 1 && (
        <View style={st.bars}>
          {slides.map((_, k) => <View key={k} style={[st.barSeg, k <= i && { backgroundColor: '#fff' }]} />)}
        </View>
      )}
      <View style={{ flex: 1, padding: 14, paddingTop: slides.length > 1 ? 26 : 14 }}>
        <View style={st.slideTag}>
          <Image source={ART.logo} style={{ width: 12, height: 12 }} />
          <Text style={st.slideTagTxt}>{a.tag || 'Annonce'}</Text>
        </View>
        <View style={{ flex: 1 }} />
        {a.medal ? <Image source={a.medal} style={{ width: 44, height: 44, marginBottom: 10 }} contentFit="contain" /> : null}
        <Text style={st.slideH} numberOfLines={4}>{a.titre}</Text>
        {!!a.sous_titre && <Text style={st.slideP} numberOfLines={5}>{a.sous_titre}</Text>}
        {!!a.bouton_label && !!a.bouton_url && (
          <View style={st.slideCta}><Text style={st.slideCtaTxt} numberOfLines={1}>{a.bouton_label}</Text></View>
        )}
      </View>
    </Pressable>
  );
}

/* ================================================================ Carrousel (deux encarts dans une case) */

function Carousel({ keys, d, extra, onPickFav }: { keys: WidgetKey[]; d: Dashboard; extra: Extra; onPickFav: () => void }) {
  const [j, setJ] = useState(0);
  useEffect(() => { const t = setInterval(() => setJ((x) => (x + 1) % keys.length), 6000); return () => clearInterval(t); }, [keys.length]);
  return (
    <View style={{ flex: 1 }}>
      <Widget k={keys[j]} d={d} extra={extra} onPickFav={onPickFav} />
      <View style={st.cdots} pointerEvents="box-none">
        {keys.map((_, x) => <Pressable key={x} hitSlop={8} onPress={() => setJ(x)} style={[st.cdot, x === j && { backgroundColor: '#fff', width: 12 }]} />)}
      </View>
    </View>
  );
}

/* ================================================================ Coque commune */

type ShellOpts = {
  onPress?: () => void;
  label?: string;
  variant?: 'actu' | 'article' | 'note' | 'cover';
  cover?: string | null;
  ico?: React.ReactNode | null;
  tall?: boolean;
};

function WIcon({ k, size = 26 }: { k: WidgetKey; size?: number }) {
  const w = WIDGETS[k];
  if (w.tile) {
    return (
      <View style={{ width: size, height: size, borderRadius: size * 0.28, backgroundColor: w.tile[0], alignItems: 'center', justifyContent: 'center' }}>
        <Icon name={w.tile[1]} size={size * 0.56} color="#fff" fill={w.tile[1] === 'discord' ? '#fff' : 'none'} strokeWidth={2} />
      </View>
    );
  }
  return <Image source={w.art} style={{ width: size, height: size }} contentFit="contain" />;
}

export { WIcon };

function Shell({ k, children, o = {} }: { k: WidgetKey; children: React.ReactNode; o?: ShellOpts }) {
  const v = o.variant;
  return (
    <Pressable
      onPress={o.onPress ? () => { tap(); o.onPress!(); } : undefined}
      style={({ pressed }) => [st.card, v === 'cover' && { backgroundColor: '#11152a' }, pressed && o.onPress && { transform: [{ scale: 0.97 }] }]}
    >
      {v === 'actu' && <LinearGradient colors={['rgba(255,159,67,0.16)', 'rgba(255,159,67,0.025)']} start={{ x: 0.25, y: 0 }} end={{ x: 0.75, y: 0.7 }} style={StyleSheet.absoluteFill} />}
      {v === 'article' && <LinearGradient colors={['rgba(155,111,255,0.19)', 'rgba(155,111,255,0.03)']} start={{ x: 0.25, y: 0 }} end={{ x: 0.75, y: 0.7 }} style={StyleSheet.absoluteFill} />}
      {v === 'note' && <LinearGradient colors={['rgba(255,209,102,0.1)', 'rgba(255,209,102,0.015)']} start={{ x: 0.25, y: 0 }} end={{ x: 0.75, y: 0.7 }} style={StyleSheet.absoluteFill} />}
      {v === 'cover' && (
        <>
          {o.cover ? <Image source={{ uri: o.cover }} style={StyleSheet.absoluteFill} contentFit="cover" /> : null}
          <LinearGradient colors={['rgba(8,10,18,0.15)', 'rgba(8,10,18,0.7)', 'rgba(8,10,18,0.95)']} locations={[0, 0.45, 0.8]} style={StyleSheet.absoluteFill} />
        </>
      )}
      <View style={st.wh}>
        {o.ico === undefined ? <WIcon k={k} /> : o.ico}
        <Text style={st.lbl} numberOfLines={1}>{o.label ?? WIDGETS[k].label}</Text>
        {o.onPress ? <Icon name="arrow" size={12} color={colors.text4} strokeWidth={2.4} /> : null}
      </View>
      <View style={[st.wb, o.tall && { justifyContent: 'flex-start', marginTop: 14 }]}>{children}</View>
    </Pressable>
  );
}

const Big = ({ n, unit }: { n: React.ReactNode; unit?: string }) => (
  <Text style={st.big} numberOfLines={1}>{n}{unit ? <Text style={st.bigUnit}> {unit}</Text> : null}</Text>
);
const Tt = ({ children, lines = 3, style }: { children: React.ReactNode; lines?: number; style?: any }) => <Text style={[st.t, style]} numberOfLines={lines}>{children}</Text>;
const Ss = ({ children, lines = 2, style }: { children: React.ReactNode; lines?: number; style?: any }) => <Text style={[st.s, style]} numberOfLines={lines}>{children}</Text>;
const B = ({ children }: { children: React.ReactNode }) => <Text style={st.b}>{children}</Text>;
const Kick = ({ children, color }: { children: React.ReactNode; color?: string }) => <Text style={[st.kick, color ? { color } : null]} numberOfLines={1}>{children}</Text>;

function Faces({ list, size = 24 }: { list: { id: number; avatar_url: string | null; username: string }[]; size?: number }) {
  return (
    <View style={{ flexDirection: 'row', marginTop: 10 }}>
      {list.map((x, i) => (
        <View key={x.id} style={{ width: size, height: size, borderRadius: size / 2, marginLeft: i ? -6 : 0, backgroundColor: '#1a2133', borderWidth: 2, borderColor: '#0b0d16', overflow: 'hidden', alignItems: 'center', justifyContent: 'center' }}>
          {x.avatar_url ? <Image source={{ uri: x.avatar_url }} style={StyleSheet.absoluteFill} contentFit="cover" /> : <Text style={{ fontFamily: fonts.bold, fontSize: 9, color: colors.text2 }}>{x.username.slice(0, 1).toUpperCase()}</Text>}
        </View>
      ))}
    </View>
  );
}

/* ================================================================ Encarts */

function Widget({ k, d, extra, onPickFav }: { k: WidgetKey; d: Dashboard; extra: Extra; onPickFav: () => void }) {
  const u = d.user;
  const upcoming = (n: number) => d.calendrier.filter((e) => !e.annule && new Date(e.date).getTime() + (e.duree_minutes || 0) * 60000 >= Date.now()).slice(0, n);
  const dayShort = (iso: string) => {
    const kk = dayKey(new Date(iso));
    if (kk === dayKey(new Date())) return "aujourd'hui";
    if (kk === dayKey(new Date(Date.now() + 864e5))) return 'demain';
    return new Date(iso).toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric' });
  };

  switch (k) {
    case 'prepa': {
      if (!d.prepa.inscrit) return <Shell k={k} o={{ onPress: () => open(LINKS.subscribe) }}><Tt>Fais-toi encadrer toute l'année</Tt><Ss>Cours en direct, devoirs corrigés, Lib+.</Ss></Shell>;
      const a = d.devoir?.mode === 'prepa' ? d.devoir.a_faire?.[0] : null;
      if (a) {
        const ouverte = a.etat === 'ouverte';
        const dt = (iso: string) => new Date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });
        return (
          <Shell k={k} o={{ onPress: () => open(LINKS.prepa), label: 'Prochain devoir' }}>
            <Kick color={colors.yellow}>{ouverte ? 'À rendre' : 'Bientôt'}</Kick>
            <Tt>{a.titre}</Tt>
            <Ss>{ouverte ? `avant le ${dt(a.ferme_le)} · ${heure(a.ferme_le)}` : `ouvre le ${dt(a.ouvre_le)}`}</Ss>
          </Shell>
        );
      }
      const e = upcoming(5).find((x) => x.type === 'cours');
      if (e) return (
        <Shell k={k} o={{ onPress: () => open(LINKS.prepa), label: 'Prochain cours' }}>
          <Big n={new Date(e.date).getDate()} unit={new Date(e.date).toLocaleDateString('fr-FR', { month: 'short' })} />
          <Ss><B>{e.titre}</B> · {heure(e.date)}</Ss>
        </Shell>
      );
      return <Shell k={k} o={{ onPress: () => open(LINKS.prepa) }}><Tt>Rien à rendre</Tt><Ss>Ton espace Prépa{d.prepa.niveau ? ` ${d.prepa.niveau}` : ''}.</Ss></Shell>;
    }

    case 'profil':
      return (
        <Shell k={k} o={{ onPress: () => router.navigate('/profil'), variant: 'cover', cover: u.banner_url, ico: null, label: cap(tierLabel(u.tier) || 'Profil') }}>
          <View style={st.pp}>
            {u.avatar_url ? <Image source={{ uri: u.avatar_url }} style={StyleSheet.absoluteFill} contentFit="cover" /> : <Text style={{ fontFamily: fonts.bold, color: colors.text2, fontSize: 16 }}>{u.username.slice(0, 1).toUpperCase()}</Text>}
          </View>
          <Tt lines={1}>{u.username}</Tt>
          <Ss><B>{u.elo}</B> elo · <B>#{u.rank}</B> · {u.next_tier ? <>{Math.max(0, (u.next_tier_min ?? 0) - u.elo)} elo avant <B>{tierLabel(u.next_tier)}</B></> : 'Grade maximal'}</Ss>
          <View style={st.bar}>
            <LinearGradient colors={[colors.blueDeep, colors.blueHi]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 0 }} style={{ height: '100%', width: `${u.next_tier ? Math.max(4, Math.min(100, u.progress)) : 100}%`, borderRadius: 9 }} />
          </View>
        </Shell>
      );

    case 'agenda':
      return <AgendaCard d={d} />;

    case 'agenda_min': {
      const nx = upcoming(2);
      const now = new Date();
      return (
        <Shell k={k} o={{ onPress: () => open(LINKS.prepa), label: 'Agenda' }}>
          <Big n={now.getDate()} unit={now.toLocaleDateString('fr-FR', { month: 'short' })} />
          {nx.length ? nx.map((x) => (
            <View key={x.id} style={st.ev}>
              <View style={[st.evDot, { backgroundColor: DOTS[x.type] || colors.blue }]} />
              <Text style={st.evT} numberOfLines={1}>{x.titre}</Text>
              <Text style={st.evS}>{dayShort(x.date)} {heure(x.date)}</Text>
            </View>
          )) : <Ss>Rien de prévu pour l'instant.</Ss>}
        </Shell>
      );
    }

    case 'actu': {
      const ac = d.actu;
      if (!ac) return <Shell k={k} o={{ onPress: () => router.navigate('/actus'), variant: 'actu' }}><Ss>Aucune actu pour l'instant.</Ss></Shell>;
      return (
        <Shell k={k} o={{ onPress: () => router.push(`/actus/${ac.id}`), variant: 'actu' }}>
          <Kick color="#FFB066">{(ac.category_label || 'Veille') + (ac.today ? ' · du jour' : '')}</Kick>
          <Tt lines={4}>{ac.title}</Tt>
          {!!ac.source_name && <Ss lines={1}>{ac.source_name} · {timeAgo(ac.published_at)}</Ss>}
        </Shell>
      );
    }

    case 'article': {
      const ar = d.article;
      if (!ar) return <Shell k={k} o={{ onPress: () => router.navigate('/actus'), variant: 'article' }}><Ss>Aucun article pour l'instant.</Ss></Shell>;
      return (
        <Shell k={k} o={{ onPress: () => router.push(`/actus/${ar.id}`), variant: 'article' }}>
          <Kick color="#B79CFF">{ar.category_label || 'Article'}</Kick>
          <Tt lines={4} style={{ color: '#DCCEFF' }}>{ar.title}</Tt>
          <Ss lines={1}>Article NAVIRE · {timeAgo(ar.published_at)}</Ss>
        </Shell>
      );
    }

    case 'cours': {
      const c = d.cours;
      if (!c) return <Shell k={k} o={{ onPress: () => router.navigate('/lib') }}><Ss>Aucun cours publié pour l'instant.</Ss></Shell>;
      return (
        <Shell k={k} o={{ onPress: () => router.push(`/lib/${c.id}`) }}>
          <Tt>{c.titre}</Tt>
          <Ss>{[libKindLabel[c.kind] || 'Cours', c.niveau, c.minutes ? `${c.minutes} min` : ''].filter(Boolean).join(' · ')}</Ss>
        </Shell>
      );
    }

    case 'favori': {
      const favs = extra.favs ?? [];
      const prog = new Map((extra.catalogue ?? []).map((x) => [x.id, x]));
      if (!favs.length) return (
        <Shell k={k}>
          <Tt>Ton cours favori</Tt>
          <Ss>Épingle un cours de la Lib pour le reprendre d'ici.</Ss>
          <Pressable onPress={onPickFav} style={st.cta}><Icon name="plus" size={12} color={colors.ink} strokeWidth={2.6} /><Text style={st.ctaTxt}>Choisir un cours</Text></Pressable>
        </Shell>
      );
      return (
        <Shell k={k}>
          <View style={{ gap: 6 }}>
            {favs.map((f) => {
              const p = prog.get(f.id);
              const pct = p ? p.progression_pct || 0 : null;
              return (
                <Pressable key={f.id} onPress={() => router.push(`/lib/${f.id}`)}>
                  <Text style={st.favT} numberOfLines={1}>{p?.titre || f.titre}</Text>
                  {pct != null && <View style={st.fbar}><View style={{ width: `${pct}%`, height: '100%', backgroundColor: colors.blue, borderRadius: 9 }} /></View>}
                </Pressable>
              );
            })}
          </View>
          <Pressable onPress={onPickFav} hitSlop={6}><Text style={st.mini}>{favs.length < FAV_MAX ? 'Ajouter ou modifier' : 'Modifier'}</Text></Pressable>
        </Shell>
      );
    }

    case 'fichiers': {
      const f = d.fichiers;
      return (
        <Shell k={k} o={{ onPress: () => router.push('/fichiers') }}>
          <Big n={f.total || 0} unit={`fichier${f.total > 1 ? 's' : ''}`} />
          <Ss>{f.items?.length ? <>Dernier : <B>{f.items[0].name}</B></> : 'Dépose tes PDF et tes copies.'}</Ss>
        </Shell>
      );
    }

    case 'classement':
      return (
        <Shell k={k} o={{ onPress: () => router.push('/classement') }}>
          <Big n={`#${u.rank}`} />
          <Ss lines={1}><B>{u.elo}</B> elo · grade {tierLabel(u.tier)}</Ss>
          {extra.podium && <Faces list={extra.podium.items.slice(0, 5)} />}
        </Shell>
      );

    case 'series':
      return (
        <Shell k={k} o={{ onPress: () => router.navigate('/actus') }}>
          <Big n={u.streak || 0} unit="j" />
          <Ss lines={1}>Série Discord · deep work</Ss>
          {extra.veille && <Ss lines={1} style={{ marginTop: 3 }}>Veille : <B>{extra.veille.streak || 0} j</B> · {Math.min(extra.veille.read_today || 0, extra.veille.goal || 5)}/{extra.veille.goal || 5} aujourd'hui</Ss>}
        </Shell>
      );

    case 'qcm':
      return <Shell k={k} o={{ onPress: () => router.push('/qcm') }}><Tt>S'entraîner</Tt><Ss>Des questions sur tes cours, corrigées.</Ss></Shell>;

    case 'flashcards':
      return <Shell k={k} o={{ onPress: () => router.push('/flashcards') }}><Tt>Réviser</Tt><Ss>Tes notions en cinq minutes.</Ss></Shell>;

    case 'discord': {
      const dc = d.discord;
      if (!dc?.linked) return <Shell k={k} o={{ onPress: () => open(LINKS.profilWeb) }}><Tt>Connecte ton Discord</Tt><Ss>Entraide, cours en direct, rôles.</Ss></Shell>;
      const url = (d.prepa.inscrit && dc.cours_url) || dc.server_url || dc.invite_url;
      return (
        <Shell k={k} o={{ onPress: url ? () => Linking.openURL(url) : undefined }}>
          <Tt>{d.prepa.inscrit && dc.cours_url ? 'Salon des cours' : 'Serveur NAVIRE'}</Tt>
          <Ss>{d.prepa.inscrit ? 'Cours en direct et annonces.' : 'Entraide et deep work.'}</Ss>
        </Shell>
      );
    }

    case 'ai':
      return <AiCard />;

    case 'posts': {
      const ps = extra.posts;
      return (
        <Shell k={k} o={{ onPress: () => router.navigate('/accueil') }}>
          {!ps ? <Ss>Chargement…</Ss> : ps.length ? ps.map((p) => (
            <View key={p.id} style={{ flexDirection: 'row', gap: 7, marginTop: 6 }}>
              <View style={{ width: 18, height: 18, borderRadius: 9, backgroundColor: '#1a2133', overflow: 'hidden' }}>
                {p.author?.avatar_url ? <Image source={{ uri: p.author.avatar_url }} style={StyleSheet.absoluteFill} /> : null}
              </View>
              <Text style={[st.s, { flex: 1, marginTop: 0 }]} numberOfLines={2}><B>{p.author?.name || 'Un élève'}</B> {p.text || p.document?.name || 'a partagé une image'}</Text>
            </View>
          )) : <><Tt>Le fil</Tt><Ss>Les posts des élèves arrivent ici.</Ss></>}
        </Shell>
      );
    }

    case 'fichiers_xl': {
      const fx = d.fichiers;
      return (
        <Shell k={k} o={{ onPress: () => router.push('/fichiers'), tall: true }}>
          <Big n={fx.total || 0} unit={`fichier${fx.total > 1 ? 's' : ''}`} />
          <View style={{ flex: 1, gap: 8, marginTop: 12 }}>
            {fx.items?.length ? fx.items.slice(0, 4).map((x) => (
              <View key={x.id} style={st.xlRow}>
                <Image source={ART.cristal} style={{ width: 22, height: 22 }} contentFit="contain" />
                <View style={{ flex: 1 }}>
                  <Text style={st.xlT} numberOfLines={1}>{x.name}</Text>
                  <Text style={st.xlS} numberOfLines={1}>{[fmtSize(x.size_bytes), timeAgo(x.created_at)].filter(Boolean).join(' · ')}</Text>
                </View>
              </View>
            )) : <Ss lines={4}>Dépose tes PDF et tes copies : ils te suivent partout.</Ss>}
          </View>
          <View style={[st.cta, { alignSelf: 'stretch', justifyContent: 'center' }]}><Text style={st.ctaTxt}>Ouvrir mes fichiers</Text></View>
        </Shell>
      );
    }

    case 'fil_xl': {
      const fil = extra.fil;
      const colorOf = (t: string) => (t === 'actu' ? '#FFB066' : t === 'article' ? '#B79CFF' : t === 'cours' ? colors.blue : colors.text3);
      const goItem = (it: FeedItem) => (it.type === 'cours' ? router.push(`/lib/${it.id}`) : it.type === 'post' ? null : router.push(`/actus/${it.id}`));
      return (
        <Shell k={k} o={{ tall: true }}>
          <View style={{ flex: 1, gap: 9 }}>
            {!fil ? <Ss>Chargement…</Ss> : fil.length ? fil.slice(0, 5).map((it) => (
              <Pressable key={`${it.type}${it.id}`} onPress={() => goItem(it)} style={st.xlRow}>
                <View style={{ width: 3, alignSelf: 'stretch', borderRadius: 2, backgroundColor: colorOf(it.type) }} />
                <View style={{ flex: 1 }}>
                  <Text style={[st.xlT, it.type === 'article' && { color: '#DCCEFF' }]} numberOfLines={2}>{it.title || it.text || it.document?.name}</Text>
                  <Text style={st.xlS} numberOfLines={1}>{it.type === 'post' ? it.author?.name : it.category_label || libKindLabel[it.kind || ''] || 'Cours'} · {timeAgo(it.date)}</Text>
                </View>
              </Pressable>
            )) : <Ss>Rien pour l'instant.</Ss>}
          </View>
        </Shell>
      );
    }

    case 'classement_xl': {
      const list = extra.podium?.items ?? [];
      return (
        <Shell k={k} o={{ onPress: () => router.push('/classement'), tall: true }}>
          <Big n={`#${u.rank}`} unit={`${u.elo} elo`} />
          <View style={{ flex: 1, gap: 7, marginTop: 12 }}>
            {!extra.podium ? <Ss>Chargement…</Ss> : list.slice(0, 5).map((x) => (
              <View key={x.id} style={st.xlRow}>
                <Text style={[st.xlS, { width: 16, fontFamily: fonts.monoBold }]}>{x.rank}</Text>
                <Faces list={[x]} size={22} />
                <Text style={[st.xlT, { flex: 1, marginTop: 10 }, x.is_current_user && { color: colors.blue }]} numberOfLines={1}>{x.username}</Text>
                <Text style={[st.xlS, { marginTop: 10 }]}>{x.elo}</Text>
              </View>
            ))}
          </View>
        </Shell>
      );
    }

    case 'parrainage': {
      const p = extra.parrain;
      if (!p) return <Shell k={k} o={{ onPress: () => open(LINKS.parrainage) }}><Tt>Parraine un ami</Tt><Ss>Chargement…</Ss></Shell>;
      if (p.status === 'active' && p.link) return <Shell k={k} o={{ onPress: () => open(LINKS.parrainage) }}><Tt>Ton lien de parrainage</Tt><Ss>Ton ami économise sur sa facture, toi aussi.</Ss><Text style={st.reflink} numberOfLines={1}>{p.link.replace(/^https?:\/\//, '')}</Text></Shell>;
      if (p.status === 'suspended') return <Shell k={k} o={{ onPress: () => open(LINKS.parrainage) }}><Tt>Parrainage en pause</Tt><Ss>Écris-nous pour le réactiver.</Ss></Shell>;
      if (p.eligible) return <Shell k={k} o={{ onPress: () => open(LINKS.parrainage) }}><Tt>Parraine un ami</Tt><Ss>Active ton lien en un clic : une réduction pour lui et pour toi.</Ss></Shell>;
      return <Shell k={k} o={{ onPress: () => open(LINKS.parrainage) }}><Tt>Parraine un ami</Tt><Ss>Le parrainage est ouvert aux élèves de la Prép'AdJuris.</Ss></Shell>;
    }

    case 'ambassadeur': {
      const a = extra.amb;
      if (a?.status === 'approved' && a.link) return <Shell k={k} o={{ onPress: () => open(LINKS.ambassadeur) }}><Tt>Ton lien ambassadeur</Tt><Ss>Une commission sur chaque inscription.</Ss><Text style={st.reflink} numberOfLines={1}>{a.link.replace(/^https?:\/\//, '')}</Text></Shell>;
      if (a?.status === 'pending') return <Shell k={k} o={{ onPress: () => open(LINKS.ambassadeur) }}><Tt>Candidature envoyée</Tt><Ss>L'équipe la regarde, tu reçois la réponse par mail.</Ss></Shell>;
      return <Shell k={k} o={{ onPress: () => open(LINKS.ambassadeur) }}><Tt>Deviens ambassadeur</Tt><Ss>Fais connaître NAVIRE dans ta fac et touche une commission.</Ss></Shell>;
    }

    case 'linkedin':
      return <Shell k={k} o={{ onPress: () => Linking.openURL(LINKS.linkedin) }}><Tt>Suis NAVIRE sur LinkedIn</Tt><Ss>Les nouveautés, les réussites et les conseils de la team.</Ss></Shell>;

    case 'notes':
      return <NotesCard />;
  }
  return null;
}

/* ================================================================ Agenda (mois, points, aperçu en verre) */

function AgendaCard({ d }: { d: Dashboard }) {
  const today = new Date();
  const [month, setMonth] = useState(new Date(today.getFullYear(), today.getMonth(), 1));
  const [sel, setSel] = useState<string | null>(null);
  const byDay = useMemo(() => {
    const m = new Map<string, Dashboard['calendrier']>();
    d.calendrier.forEach((e) => { const kk = dayKey(new Date(e.date)); m.set(kk, [...(m.get(kk) ?? []), e]); });
    return m;
  }, [d.calendrier]);
  const first = (month.getDay() + 6) % 7;
  const start = new Date(month.getFullYear(), month.getMonth(), 1 - first);
  const days = Array.from({ length: 42 }, (_, i) => new Date(start.getFullYear(), start.getMonth(), start.getDate() + i));
  const weeks = Math.ceil((first + new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate()) / 7);
  const shown = days.slice(0, weeks * 7);
  const isCur = month.getFullYear() === today.getFullYear() && month.getMonth() === today.getMonth();
  const selEvents = sel ? byDay.get(sel) ?? [] : [];
  const selDate = sel ? shown.find((x) => dayKey(x) === sel) : null;

  return (
    <View style={[st.card, { backgroundColor: '#fff', padding: 11 }]}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
        <Image source={ART.agenda} style={{ width: 18, height: 18 }} contentFit="contain" />
        <Text style={st.calMonth} numberOfLines={1}>{month.toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' })}</Text>
        <Pressable hitSlop={6} disabled={isCur} onPress={() => { setSel(null); setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1)); }} style={[st.calNav, isCur && { opacity: 0.3 }]}><Icon name="back" size={11} color={colors.ink} strokeWidth={2.6} /></Pressable>
        <Pressable hitSlop={6} onPress={() => { setSel(null); setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1)); }} style={st.calNav}><Icon name="chevron" size={11} color={colors.ink} strokeWidth={2.6} /></Pressable>
      </View>
      <View style={{ flexDirection: 'row', marginTop: 4 }}>
        {['L', 'M', 'M', 'J', 'V', 'S', 'D'].map((x, i) => <Text key={i} style={st.dow}>{x}</Text>)}
      </View>
      <View style={{ flex: 1 }}>
        {Array.from({ length: weeks }, (_, w) => (
          <View key={w} style={{ flex: 1, flexDirection: 'row' }}>
            {shown.slice(w * 7, w * 7 + 7).map((day) => {
              const kk = dayKey(day);
              const evs = byDay.get(kk) ?? [];
              const out = day.getMonth() !== month.getMonth();
              const isToday = kk === dayKey(today);
              const past = day < today && !isToday;
              return (
                <Pressable key={kk} onPress={() => { tap(); setSel(evs.length ? kk : null); }} style={[st.day, isToday && { backgroundColor: colors.ink }, sel === kk && { borderWidth: 1.5, borderColor: colors.blueDeep }]}>
                  <Text style={[st.dayTxt, out && { opacity: 0.3 }, past && { color: 'rgba(10,10,18,0.4)' }, evs.length > 0 && { fontFamily: fonts.bold, color: colors.ink }, isToday && { color: '#fff', fontFamily: fonts.black }]}>{day.getDate()}</Text>
                  <View style={{ flexDirection: 'row', gap: 2, height: 3 }}>
                    {evs.slice(0, 3).map((e, i) => <View key={i} style={{ width: 3, height: 3, borderRadius: 2, backgroundColor: isToday ? '#fff' : DOTS[e.type] || colors.blue }} />)}
                  </View>
                </Pressable>
              );
            })}
          </View>
        ))}
      </View>
      {sel && selDate && (
        <View style={st.pop}>
          <View style={{ flexDirection: 'row', alignItems: 'center', marginBottom: 6 }}>
            <Text style={{ flex: 1, fontFamily: fonts.bold, fontSize: 11, color: colors.ink }}>{selDate.toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })}</Text>
            <Pressable hitSlop={8} onPress={() => setSel(null)} style={st.popX}><Icon name="close" size={10} color={colors.ink} strokeWidth={2.6} /></Pressable>
          </View>
          {selEvents.slice(0, 3).map((e) => (
            <Pressable key={e.id} disabled={!e.lien} onPress={() => e.lien && Linking.openURL(e.lien)} style={st.pev}>
              <View style={{ width: 3, alignSelf: 'stretch', borderRadius: 9, backgroundColor: DOTS[e.type] || colors.blue }} />
              <View style={{ flex: 1 }}>
                <Text style={[st.pevT, e.annule && { textDecorationLine: 'line-through', color: 'rgba(10,10,18,0.45)' }]} numberOfLines={1}>{e.titre}</Text>
                <Text style={st.pevS} numberOfLines={1}>{heure(e.date)}{e.duree_minutes ? ` · ${e.duree_minutes} min` : ''}{e.annule ? ' · annulé' : ''}</Text>
              </View>
            </Pressable>
          ))}
        </View>
      )}
    </View>
  );
}

/* ================================================================ NAVIRE AI : question rapide */

function AiCard() {
  const [q, setQ] = useState('');
  const send = () => {
    const v = q.trim();
    if (!v) { router.navigate('/navire-ai'); return; }
    setQ('');
    router.navigate({ pathname: '/navire-ai', params: { q: v } });
  };
  return (
    <Shell k="ai" o={{ onPress: () => router.navigate('/navire-ai') }}>
      <Tt>Une question ?</Tt>
      <View style={st.aiRow}>
        <TextInput value={q} onChangeText={setQ} placeholder="Demande à NAVIRE AI…" placeholderTextColor={colors.text4} style={st.aiInput} maxLength={400} returnKeyType="send" onSubmitEditing={send} />
        <Pressable onPress={send} style={st.aiSend}><Icon name="send" size={13} color={colors.ink} strokeWidth={2.6} /></Pressable>
      </View>
    </Shell>
  );
}

/* ================================================================ Notes (gardées sur le téléphone) */

function NotesCard() {
  const [v, setV] = useState<string | null>(null);
  const [status, setStatus] = useState('');
  const t = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => { getItem(NOTE_KEY).then((x) => setV(x || '')); }, []);
  const change = (x: string) => {
    setV(x);
    setStatus('…');
    if (t.current) clearTimeout(t.current);
    t.current = setTimeout(() => { setItem(NOTE_KEY, x).then(() => setStatus('Enregistré')); }, 500);
  };
  return (
    <Shell k="notes" o={{ variant: 'note' }}>
      <TextInput
        value={v ?? ''}
        onChangeText={change}
        multiline
        maxLength={NOTE_MAX}
        placeholder="Écris une note : un article à revoir, une date, une idée…"
        placeholderTextColor={colors.text4}
        style={st.note}
        textAlignVertical="top"
      />
      {!!status && <Text style={[st.xlS, { textAlign: 'right' }]}>{status}</Text>}
    </Shell>
  );
}

/* ================================================================ Styles */

const st = StyleSheet.create({
  card: { flex: 1, borderRadius: R, padding: 14, backgroundColor: 'rgba(255,255,255,0.04)', overflow: 'hidden' },
  wh: { flexDirection: 'row', alignItems: 'center', gap: 7 },
  lbl: { flex: 1, fontFamily: fonts.monoBold, fontSize: 8.5, letterSpacing: 0.6, textTransform: 'uppercase', color: colors.text4 },
  wb: { flex: 1, justifyContent: 'flex-end', marginTop: 8 },
  big: { fontFamily: fonts.light, fontSize: 40, letterSpacing: -1.6, lineHeight: 44, color: colors.text },
  bigUnit: { fontFamily: fonts.regular, fontSize: 15, letterSpacing: 0, color: colors.text3 },
  t: { fontFamily: fonts.semibold, fontSize: 14.5, lineHeight: 19, letterSpacing: -0.3, color: colors.text },
  s: { marginTop: 5, fontFamily: fonts.regular, fontSize: 11.5, lineHeight: 16, color: colors.text3 },
  b: { fontFamily: fonts.semibold, color: colors.text2 },
  kick: { marginBottom: 6, fontFamily: fonts.bold, fontSize: 9.5, letterSpacing: 0.6, textTransform: 'uppercase', color: colors.text3 },
  pp: { width: 40, height: 40, borderRadius: 20, marginBottom: 8, backgroundColor: '#1a2133', overflow: 'hidden', borderWidth: 2, borderColor: 'rgba(255,255,255,0.18)', alignItems: 'center', justifyContent: 'center' },
  bar: { height: 3, borderRadius: 9, backgroundColor: 'rgba(255,255,255,0.1)', marginTop: 10, overflow: 'hidden' },
  ev: { flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: 6 },
  evDot: { width: 6, height: 6, borderRadius: 3 },
  evT: { flex: 1, fontFamily: fonts.semibold, fontSize: 11.5, color: colors.text2 },
  evS: { fontFamily: fonts.regular, fontSize: 10, color: colors.text4 },
  cta: { flexDirection: 'row', alignItems: 'center', alignSelf: 'flex-start', gap: 5, height: 28, paddingHorizontal: 11, borderRadius: 99, backgroundColor: '#fff', marginTop: 10 },
  ctaTxt: { fontFamily: fonts.bold, fontSize: 11, color: colors.ink },
  mini: { marginTop: 8, fontFamily: fonts.medium, fontSize: 10.5, color: colors.text4, textDecorationLine: 'underline' },
  favT: { fontFamily: fonts.semibold, fontSize: 12, color: colors.text },
  fbar: { height: 2.5, borderRadius: 9, backgroundColor: 'rgba(255,255,255,0.1)', marginTop: 4, overflow: 'hidden' },
  xlRow: { flexDirection: 'row', alignItems: 'center', gap: 9 },
  xlT: { fontFamily: fonts.semibold, fontSize: 12.5, lineHeight: 16, color: colors.text },
  xlS: { fontFamily: fonts.regular, fontSize: 10.5, color: colors.text4, marginTop: 1 },
  reflink: { marginTop: 8, paddingHorizontal: 9, paddingVertical: 5, borderRadius: 99, backgroundColor: colors.panel2, fontFamily: fonts.mono, fontSize: 10, color: colors.text2, overflow: 'hidden' },
  aiRow: { flexDirection: 'row', alignItems: 'center', gap: 5, marginTop: 10, height: 34, paddingLeft: 11, paddingRight: 3, borderRadius: 99, backgroundColor: colors.panel2 },
  aiInput: { flex: 1, fontFamily: fonts.regular, fontSize: 12, color: colors.text, paddingVertical: 0 },
  aiSend: { width: 28, height: 28, borderRadius: 14, backgroundColor: '#fff', alignItems: 'center', justifyContent: 'center' },
  note: { flex: 1, fontFamily: fonts.regular, fontSize: 12.5, lineHeight: 18, color: colors.text, padding: 0 },
  empty: { borderRadius: R, borderWidth: 1.5, borderColor: 'rgba(255,255,255,0.08)', borderStyle: 'dashed', alignItems: 'center', justifyContent: 'center', gap: 6 },
  emptyTxt: { fontFamily: fonts.medium, fontSize: 12, color: colors.text4 },
  // Annonce
  bars: { position: 'absolute', zIndex: 3, left: 14, right: 14, top: 12, flexDirection: 'row', gap: 4 },
  barSeg: { flex: 1, height: 3, borderRadius: 9, backgroundColor: 'rgba(255,255,255,0.25)' },
  slideTag: { alignSelf: 'flex-start', flexDirection: 'row', alignItems: 'center', gap: 5, height: 20, paddingLeft: 5, paddingRight: 8, borderRadius: 99, backgroundColor: 'rgba(255,255,255,0.14)' },
  slideTagTxt: { fontFamily: fonts.bold, fontSize: 9.5, color: '#fff' },
  slideH: { fontFamily: fonts.bold, fontSize: 17, lineHeight: 20, letterSpacing: -0.5, color: '#fff' },
  slideP: { marginTop: 6, fontFamily: fonts.regular, fontSize: 11.5, lineHeight: 16.5, color: 'rgba(255,255,255,0.8)' },
  slideCta: { marginTop: 12, height: 32, borderRadius: 99, backgroundColor: '#fff', alignItems: 'center', justifyContent: 'center', paddingHorizontal: 10 },
  slideCtaTxt: { fontFamily: fonts.bold, fontSize: 11.5, color: colors.ink },
  cdots: { position: 'absolute', bottom: 8, right: 12, flexDirection: 'row', gap: 4 },
  cdot: { width: 5, height: 5, borderRadius: 3, backgroundColor: 'rgba(255,255,255,0.3)' },
  // Agenda
  calMonth: { flex: 1, fontFamily: fonts.bold, fontSize: 11.5, color: colors.ink, textTransform: 'capitalize' },
  calNav: { width: 20, height: 20, borderRadius: 6, backgroundColor: 'rgba(10,14,31,0.06)', alignItems: 'center', justifyContent: 'center' },
  dow: { flex: 1, textAlign: 'center', fontFamily: fonts.bold, fontSize: 8, color: 'rgba(10,10,18,0.4)', paddingVertical: 1 },
  day: { flex: 1, borderRadius: 6, alignItems: 'center', justifyContent: 'center', gap: 1 },
  dayTxt: { fontFamily: fonts.medium, fontSize: 10, color: 'rgba(10,10,18,0.7)' },
  pop: { position: 'absolute', left: 6, right: 6, bottom: 6, padding: 8, borderRadius: 13, backgroundColor: 'rgba(255,255,255,0.94)', shadowColor: '#0A0E1F', shadowOpacity: 0.22, shadowRadius: 20, shadowOffset: { width: 0, height: 10 }, elevation: 8, borderWidth: 1, borderColor: 'rgba(10,14,31,0.06)' },
  popX: { width: 18, height: 18, borderRadius: 6, backgroundColor: 'rgba(10,14,31,0.06)', alignItems: 'center', justifyContent: 'center' },
  pev: { flexDirection: 'row', alignItems: 'center', gap: 7, paddingVertical: 4, paddingHorizontal: 6, borderRadius: 8, backgroundColor: 'rgba(10,14,31,0.04)', marginTop: 3 },
  pevT: { fontFamily: fonts.bold, fontSize: 11, color: colors.ink },
  pevS: { fontFamily: fonts.regular, fontSize: 9.5, color: 'rgba(10,10,18,0.5)' },
});
