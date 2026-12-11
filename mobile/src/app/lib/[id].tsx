import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Modal, Pressable, ScrollView, ScrollViewInstance, Share, StyleSheet, Text, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { LinearGradient } from 'expo-linear-gradient';
import * as WebBrowser from 'expo-web-browser';
import * as Haptics from 'expo-haptics';
import { Block, Checkpoint, NIGHT, PAPER, ReaderPalette } from '@/components/LibReader';
import { Icon, IconName } from '@/components/Icon';
import { Button, ErrorState, Loader } from '@/components/ui';
import { api, ApiError } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { LINKS, SITE_URL } from '@/lib/config';
import { getItem, setItem } from '@/lib/storage';
import type { LibDocument } from '@/lib/types';
import { colors, fonts, libKindLabel } from '@/theme';

type Mode = 'lib' | 'plus';
type Gate = { kind: 'compte' } | { kind: 'membre' } | null;

/** Lecteur NAVIRE Lib : GET /lib/documents/{id}?mode=lib|plus, plan, points de passage Lib+. */
export default function LibLecteur() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user } = useAuth();
  const insets = useSafeAreaInsets();
  const [doc, setDoc] = useState<LibDocument | null>(null);
  const [mode, setMode] = useState<Mode>('lib');
  const [plusOk, setPlusOk] = useState(false);
  const [gate, setGate] = useState<Gate>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [night, setNight] = useState(false);
  const [size, setSize] = useState(17);
  const [planOpen, setPlanOpen] = useState(false);
  const [progress, setProgress] = useState(0);
  const [favori, setFavori] = useState(false);
  const scroll = useRef<ScrollViewInstance>(null);
  const offsets = useRef<Record<string, number>>({});

  const p: ReaderPalette = night ? NIGHT : PAPER;

  useEffect(() => {
    getItem('nv_reader_night').then((v) => setNight(v === '1'));
    getItem('nv_reader_size').then((v) => v && setSize(Number(v) || 17));
  }, []);

  const fetchDoc = useCallback(async (m: Mode) => api<LibDocument>(`/lib/documents/${id}`, { query: { mode: m } }), [id]);

  /** Connecté : Lib+ d'abord (points de passage), sinon Lib. Visiteur : Lib. */
  const load = useCallback(async (prefer?: Mode) => {
    setLoading(true); setError(null); setGate(null);
    try {
      if (user && prefer !== 'lib') {
        try {
          const d = await fetchDoc('plus');
          setPlusOk(true); setMode('plus'); setDoc(d); setFavori(!!d.document.favori);
          return;
        } catch (e) {
          if (!(e instanceof ApiError) || ![401, 402, 403].includes(e.status)) throw e;
        }
      }
      const d = await fetchDoc('lib');
      setMode('lib'); setDoc(d); setFavori(!!d.document.favori);
      if (d.gate?.type === 'compte') setGate({ kind: 'compte' });
    } catch (e: any) {
      if (e instanceof ApiError && (e.status === 403 || e.status === 401)) { setGate({ kind: 'membre' }); setDoc(null); }
      else setError(e?.message || 'Document introuvable.');
    } finally {
      setLoading(false);
    }
  }, [fetchDoc, user]);

  useEffect(() => { load(); }, [load]);

  const toggleNight = () => { const v = !night; setNight(v); setItem('nv_reader_night', v ? '1' : '0'); };
  const bump = (d: number) => { const v = Math.max(14, Math.min(22, size + d)); setSize(v); setItem('nv_reader_size', String(v)); };

  const toggleFavori = async () => {
    if (!user || !doc) return;
    const next = !favori;
    setFavori(next);
    Haptics.selectionAsync().catch(() => {});
    try { await api(`/lib/documents/${doc.document.id}/favori`, { method: next ? 'PUT' : 'DELETE' }); }
    catch { setFavori(!next); }
  };

  const share = () => {
    const url = doc?.document.page_url || `${SITE_URL}/lib?doc=${id}`;
    Share.share({ message: `${doc?.document.titre} · NAVIRE Lib\n${url}`, url }).catch(() => {});
  };

  const jump = (blockId: string) => {
    setPlanOpen(false);
    const y = offsets.current[blockId];
    if (y != null) setTimeout(() => scroll.current?.scrollTo({ y: Math.max(0, y - 12), animated: true }), 250);
  };

  const d = doc?.document;
  const cpGate = doc?.gate && doc.gate.type === 'checkpoint' ? (doc.gate as any) : null;
  const eloGate = doc?.gate && doc.gate.type === 'document' ? (doc.gate as any) : null;

  return (
    <View style={{ flex: 1, backgroundColor: p.bg }}>
      <StatusBar style={night ? 'light' : 'dark'} />
      {/* Barre du lecteur */}
      <View style={[st.bar, { paddingTop: insets.top + 6, backgroundColor: p.bg, borderBottomColor: p.line }]}>
        <BarBtn icon="back" p={p} onPress={() => router.back()} />
        <View style={{ flex: 1, alignItems: 'center' }}>
          {plusOk ? (
            <View style={[st.seg, { backgroundColor: night ? colors.panel2 : 'rgba(20,24,40,0.06)' }]}>
              {(['lib', 'plus'] as Mode[]).map((m) => (
                <Pressable key={m} onPress={() => m !== mode && load(m)} style={[st.segBtn, mode === m && { backgroundColor: p.strong }]}>
                  <Text style={[st.segText, { color: mode === m ? p.bg : p.text3 }]}>{m === 'lib' ? 'Lib' : 'Lib+'}</Text>
                </Pressable>
              ))}
            </View>
          ) : (
            <Text style={[st.barTitle, { color: p.text3 }]} numberOfLines={1}>{d ? (libKindLabel[d.kind] ?? 'Cours') : 'NAVIRE Lib'}</Text>
          )}
        </View>
        {user && d && <BarBtn icon="bookmark" p={p} active={favori} onPress={toggleFavori} />}
        {d && <BarBtn icon="share" p={p} onPress={share} />}
        {d && <BarBtn icon="list" p={p} onPress={() => setPlanOpen(true)} />}
      </View>
      <View style={{ height: 2, backgroundColor: p.line }}>
        <View style={{ height: 2, width: `${progress * 100}%`, backgroundColor: p.blue }} />
      </View>

      {loading ? <Loader label="Ouverture du cours…" /> : error ? (
        <ErrorState message={error} onRetry={() => load()} />
      ) : gate?.kind === 'membre' ? (
        <MembreGate p={p} logged={!!user} />
      ) : doc && d ? (
        <ScrollView
          ref={scroll}
          contentContainerStyle={{ paddingHorizontal: 22, paddingTop: 22, paddingBottom: insets.bottom + 80 }}
          scrollEventThrottle={32}
          onScroll={(e) => {
            const { contentOffset, contentSize, layoutMeasurement } = e.nativeEvent;
            const max = contentSize.height - layoutMeasurement.height;
            setProgress(max > 0 ? Math.min(1, Math.max(0, contentOffset.y / max)) : 0);
          }}
        >
          <Text style={[st.kicker, { color: p.blue }]}>{d.kicker || `NAVIRE LIB · ${d.niveau}`}</Text>
          <Text selectable style={[st.title, { color: p.strong }]}>{d.titre}</Text>
          {!!d.sous_titre && <Text style={[st.sub, { color: p.text2 }]}>{d.sous_titre}</Text>}
          <View style={st.metaRow}>
            {d.minutes ? <Text style={[st.meta, { color: p.text3 }]}>{d.minutes} min de lecture</Text> : null}
            {d.maj ? <Text style={[st.meta, { color: p.text3 }]}>· {d.maj}</Text> : null}
          </View>
          {mode === 'plus' && d.nb_points_passage > 0 && (
            <View style={{ marginTop: 14 }}>
              <View style={{ height: 4, borderRadius: 4, backgroundColor: p.line, overflow: 'hidden' }}>
                <View style={{ height: 4, width: `${d.progression_pct}%`, backgroundColor: p.blue }} />
              </View>
              <Text style={[st.meta, { color: p.text3, marginTop: 6 }]}>{d.valides}/{d.nb_points_passage} points de passage validés</Text>
            </View>
          )}
          <View style={{ height: 1, backgroundColor: p.line, marginTop: 20, marginBottom: 6 }} />

          {doc.blocks.map((b) => (
            <View key={b.id} onLayout={(e) => { offsets.current[b.id] = e.nativeEvent.layout.y; }}>
              <Block b={b} p={p} size={size} />
            </View>
          ))}

          {doc.teaser.length > 0 && (
            <View style={{ opacity: 0.35, maxHeight: 220, overflow: 'hidden' }} pointerEvents="none">
              {doc.teaser.map((b) => <Block key={b.id} b={b} p={p} size={size} />)}
              <LinearGradient colors={[`${p.bg}00`, p.bg]} style={StyleSheet.absoluteFill} />
            </View>
          )}

          {gate?.kind === 'compte' && <CompteGate p={p} lus={(doc.gate as any)?.lus} total={(doc.gate as any)?.total} />}
          {cpGate && <Checkpoint key={cpGate.id} gate={cpGate} p={p} onUnlocked={() => load('plus')} />}
          {eloGate && (
            <View style={[st.gateCard, { backgroundColor: p.card, borderColor: p.line }]}>
              <Icon name="lock" color={p.blue} />
              <Text style={[st.gateTitle, { color: p.strong }]}>{eloGate.elo_requis} elo requis</Text>
              <Text style={[st.gateText, { color: p.text2 }]}>Il te manque {Math.max(0, eloGate.elo_requis - eloGate.elo)} elo pour ouvrir ce document. Valide des points de passage et des QCM pour progresser.</Text>
            </View>
          )}
          {!doc.gate && !doc.teaser.length && (
            <View style={{ alignItems: 'center', marginTop: 30, gap: 6 }}>
              <Icon name="check" color={p.blue} />
              <Text style={[st.meta, { color: p.text3 }]}>Fin du document</Text>
            </View>
          )}
        </ScrollView>
      ) : null}

      {/* Plan du cours + réglages de lecture */}
      <Modal visible={planOpen} animationType="slide" transparent onRequestClose={() => setPlanOpen(false)}>
        <Pressable style={st.scrim} onPress={() => setPlanOpen(false)} />
        <View style={[st.sheet, { paddingBottom: insets.bottom + 12 }]}>
          <View style={st.grabber} />
          <View style={st.sheetHead}>
            <Text style={st.sheetTitle}>Plan du cours</Text>
            <View style={{ flexDirection: 'row', gap: 8 }}>
              <SheetBtn label="A−" onPress={() => bump(-1)} />
              <SheetBtn label="A+" onPress={() => bump(1)} />
              <SheetBtn label={night ? 'Clair' : 'Sombre'} onPress={toggleNight} />
            </View>
          </View>
          <ScrollView style={{ maxHeight: 460 }} contentContainerStyle={{ paddingBottom: 10 }}>
            {(doc?.plan ?? []).map((h) => (
              <Pressable key={h.id} disabled={h.locked} onPress={() => jump(h.id)} style={({ pressed }) => [st.planItem, { paddingLeft: 20 + (h.level - 1) * 14 }, pressed && { backgroundColor: colors.panel2 }]}>
                <Text style={[st.planText, h.level === 1 && { color: colors.text, fontFamily: fonts.semibold }, h.locked && { color: colors.text4 }]} numberOfLines={2}>{h.text}</Text>
                {h.locked && <Icon name="lock" size={13} color={colors.text4} />}
              </Pressable>
            ))}
          </ScrollView>
        </View>
      </Modal>
    </View>
  );
}

function BarBtn({ icon, onPress, p, active }: { icon: IconName; onPress: () => void; p: ReaderPalette; active?: boolean }) {
  return (
    <Pressable hitSlop={6} onPress={onPress} style={({ pressed }) => [st.barBtn, pressed && { opacity: 0.5 }]}>
      <Icon name={icon} size={20} color={active ? p.blue : p.strong} fill={active ? p.blue : 'none'} />
    </Pressable>
  );
}

function SheetBtn({ label, onPress }: { label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={st.sheetBtn}><Text style={st.sheetBtnText}>{label}</Text></Pressable>
  );
}

function CompteGate({ p, lus, total }: { p: ReaderPalette; lus?: number; total?: number }) {
  return (
    <View style={[st.gateCard, { backgroundColor: p.card, borderColor: p.line }]}>
      <Text style={[st.gateKicker, { color: p.text3 }]}>{lus && total ? `${Math.round((lus / total) * 100)} % du cours lu` : 'Aperçu'}</Text>
      <Text style={[st.gateTitle, { color: p.strong }]}>Lis la suite gratuitement</Text>
      <Text style={[st.gateText, { color: p.text2 }]}>Crée ton compte NAVIRE pour lire ce cours en entier, suivre ta progression et poser tes questions à NAVIRE AI.</Text>
      <Button title="Créer mon compte gratuit" onPress={() => WebBrowser.openBrowserAsync(LINKS.register)} style={{ alignSelf: 'stretch', backgroundColor: p.strong }} color={p.bg} />
      <Pressable onPress={() => router.push('/connexion')}><Text style={[st.gateLink, { color: p.blue }]}>Se connecter</Text></Pressable>
    </View>
  );
}

function MembreGate({ p, logged }: { p: ReaderPalette; logged: boolean }) {
  return (
    <View style={{ flex: 1, justifyContent: 'center', padding: 22 }}>
      <View style={[st.gateCard, { backgroundColor: p.card, borderColor: p.line }]}>
        <Text style={[st.gateKicker, { color: p.blue }]}>NAVIRE Lib+</Text>
        <Text style={[st.gateTitle, { color: p.strong }]}>Document réservé aux membres</Text>
        <Text style={[st.gateText, { color: p.text2 }]}>Lib+ est inclus dans Prép'AdJuris et les offres Membre : plus de cours, des points de passage qui rapportent de l'elo, et NAVIRE AI sur chaque passage.</Text>
        <Button title="Voir les offres" onPress={() => WebBrowser.openBrowserAsync(LINKS.subscribe)} style={{ alignSelf: 'stretch', backgroundColor: p.strong }} color={p.bg} />
        {!logged && <Pressable onPress={() => router.push('/connexion')}><Text style={[st.gateLink, { color: p.blue }]}>J'ai déjà un compte</Text></Pressable>}
      </View>
    </View>
  );
}

const st = StyleSheet.create({
  bar: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 8, paddingBottom: 6, gap: 2 },
  barBtn: { width: 40, height: 40, alignItems: 'center', justifyContent: 'center' },
  barTitle: { fontFamily: fonts.monoBold, fontSize: 11, letterSpacing: 1, textTransform: 'uppercase' },
  seg: { flexDirection: 'row', borderRadius: 99, padding: 3 },
  segBtn: { paddingHorizontal: 16, height: 28, borderRadius: 99, justifyContent: 'center' },
  segText: { fontFamily: fonts.semibold, fontSize: 12.5 },
  kicker: { fontFamily: fonts.monoBold, fontSize: 10.5, letterSpacing: 1.3, textTransform: 'uppercase' },
  title: { fontFamily: fonts.black, fontSize: 30, lineHeight: 35, letterSpacing: -0.9, marginTop: 8 },
  sub: { fontFamily: fonts.serif, fontSize: 17, lineHeight: 25, marginTop: 10 },
  metaRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 4, marginTop: 12 },
  meta: { fontFamily: fonts.medium, fontSize: 12.5 },
  gateCard: { padding: 22, borderRadius: 20, borderWidth: 1, alignItems: 'center', gap: 10, marginTop: 8 },
  gateKicker: { fontFamily: fonts.monoBold, fontSize: 10, letterSpacing: 1.2, textTransform: 'uppercase' },
  gateTitle: { fontFamily: fonts.bold, fontSize: 19, textAlign: 'center', letterSpacing: -0.3 },
  gateText: { fontFamily: fonts.regular, fontSize: 14, lineHeight: 21, textAlign: 'center', marginBottom: 6 },
  gateLink: { fontFamily: fonts.semibold, fontSize: 14, paddingVertical: 6 },
  scrim: { flex: 1, backgroundColor: 'rgba(0,0,0,0.5)' },
  sheet: { backgroundColor: colors.sheet, borderTopLeftRadius: 24, borderTopRightRadius: 24, paddingTop: 8 },
  grabber: { alignSelf: 'center', width: 38, height: 4, borderRadius: 2, backgroundColor: colors.line2, marginBottom: 8 },
  sheetHead: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: 20, paddingVertical: 10 },
  sheetTitle: { fontFamily: fonts.bold, fontSize: 17, color: colors.text },
  sheetBtn: { height: 32, paddingHorizontal: 12, borderRadius: 99, backgroundColor: colors.panel3, justifyContent: 'center' },
  sheetBtnText: { fontFamily: fonts.semibold, fontSize: 12.5, color: colors.text },
  planItem: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingRight: 20, paddingVertical: 11 },
  planText: { flex: 1, fontFamily: fonts.regular, fontSize: 14, lineHeight: 19, color: colors.text2 },
});
