import React, { useEffect, useRef, useState } from 'react';
import { Alert, Animated, Easing, FlatList, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Image } from 'expo-image';
import { router, useLocalSearchParams } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { Header, Screen } from '@/components/Screen';
import { Icon } from '@/components/Icon';
import { Button, Empty, ErrorState, IconButton, Skeleton } from '@/components/ui';
import { CardForm, DeckForm, GenerateForm } from '@/components/flash/Forms';
import { api } from '@/lib/api';
import { useApi } from '@/lib/useApi';
import type { Deck, FlashCard, StudyNext, StudyStart } from '@/lib/types';
import { colors, fonts } from '@/theme';

/** Un deck : ses cartes, en ajouter, générer depuis un PDF, réviser. */
export default function DeckScreen() {
  const { id, file } = useLocalSearchParams<{ id: string; file?: string }>();
  const deckId = Number(id);
  const deck = useApi(() => api<Deck>(`/flash/decks/${deckId}`), [deckId]);
  const cards = useApi(() => api<{ items: FlashCard[] }>(`/flash/decks/${deckId}/cards`), [deckId]);
  const [card, setCard] = useState<FlashCard | 'new' | null>(null);
  const [gen, setGen] = useState(!!file);
  const [edit, setEdit] = useState(false);
  const [study, setStudy] = useState<StudyStart | null>(null);
  const [starting, setStarting] = useState(false);
  const refresh = () => { deck.refresh(); cards.refresh(); };

  const start = async () => {
    setStarting(true);
    try { setStudy(await api<StudyStart>(`/flash/decks/${deckId}/study/start`, { method: 'POST' })); }
    catch (e: any) { Alert.alert('Révision impossible', e?.message); }
    finally { setStarting(false); }
  };

  if (study) return <Study start={study} title={deck.data?.title ?? 'Révision'} onExit={() => setStudy(null)} onAgain={start} />;

  const n = cards.data?.items.length ?? deck.data?.cards_count ?? 0;
  return (
    <Screen>
      <Header title={deck.data?.title ?? 'Deck'} sub={`${n} carte${n > 1 ? 's' : ''}`}
        right={<View style={{ flexDirection: 'row', gap: 6 }}>
          <IconButton name="pen" onPress={() => setEdit(true)} />
          <IconButton name="plus" onPress={() => setCard('new')} />
        </View>} />
      <FlatList
        data={cards.data?.items ?? []}
        keyExtractor={(c) => String(c.id)}
        contentContainerStyle={{ paddingHorizontal: 20, paddingBottom: 40, gap: 8 }}
        refreshControl={<RefreshControl refreshing={cards.refreshing} onRefresh={refresh} tintColor={colors.blue} />}
        ListHeaderComponent={
          <View style={{ gap: 10, marginBottom: 10 }}>
            <Pressable onPress={start} disabled={!n || starting} style={({ pressed }) => [st.studyBtn, !n && { opacity: 0.5 }, pressed && { transform: [{ scale: 0.985 }] }]}>
              <Image source={require('../../../assets/files-diamant.png')} style={{ width: 46, height: 46 }} contentFit="contain" />
              <View style={{ flex: 1 }}>
                <Text style={st.studyT}>{starting ? 'Mélange des cartes…' : 'Réviser'}</Text>
                <Text style={st.studyS}>{n ? `${n} carte${n > 1 ? 's' : ''}, dans le désordre` : 'Ajoute des cartes pour réviser'}</Text>
              </View>
              <View style={st.play}><Icon name="chevron" size={16} color={colors.ink} strokeWidth={2.6} /></View>
            </Pressable>
            <Pressable onPress={() => setGen(true)} style={({ pressed }) => [st.genBtn, pressed && { backgroundColor: colors.panel2 }]}>
              <Icon name="sparkle" size={16} color={colors.blue} />
              <Text style={st.genTxt}>Générer depuis un PDF</Text>
              <Icon name="chevron" size={14} color={colors.text3} />
            </Pressable>
          </View>
        }
        renderItem={({ item: c }) => (
          <Pressable onPress={() => setCard(c)} style={({ pressed }) => [st.card, pressed && { backgroundColor: colors.panel2 }]}>
            <Text style={st.front} numberOfLines={2}>{c.front}</Text>
            <Text style={st.back} numberOfLines={2}>{c.back}</Text>
            {(!!c.tags || c.source_type === 'pdf') && (
              <View style={{ flexDirection: 'row', gap: 6, marginTop: 8, flexWrap: 'wrap' }}>
                {c.source_type === 'pdf' && <Text style={[st.tag, { color: colors.blue }]}>IA · PDF</Text>}
                {(c.tags || '').split(',').map((t) => t.trim()).filter(Boolean).slice(0, 3).map((t) => <Text key={t} style={st.tag}>{t}</Text>)}
              </View>
            )}
          </Pressable>
        )}
        ListEmptyComponent={cards.loading ? <View style={{ gap: 8 }}>{[0, 1, 2].map((i) => <Skeleton key={i} h={74} r={14} />)}</View>
          : cards.error ? <View style={{ height: 200 }}><ErrorState message={cards.error} onRetry={cards.reload} /></View>
          : <Empty icon="layers" title="Deck vide" text="Ajoute des cartes, ou génère-les depuis un PDF." action={<Button title="Nouvelle carte" small icon="plus" onPress={() => setCard('new')} />} />}
      />
      <CardForm visible={!!card} deckId={deckId} card={card && card !== 'new' ? card : null} onClose={() => setCard(null)} onSaved={refresh} />
      <GenerateForm visible={gen} deck={deck.data} initialFile={file ? Number(file) : undefined} onClose={() => setGen(false)}
        onDone={(k) => { setGen(false); refresh(); Alert.alert('Cartes créées', `${k} carte${k > 1 ? 's' : ''} ajoutée${k > 1 ? 's' : ''} au deck.`); }} />
      <DeckForm visible={edit} deck={deck.data} onClose={() => setEdit(false)} onSaved={() => { setEdit(false); deck.refresh(); }} />
    </Screen>
  );
}

/* ================================================================ Révision */

function Study({ start, title, onExit, onAgain }: { start: StudyStart; title: string; onExit: () => void; onAgain: () => void }) {
  const [card, setCard] = useState<FlashCard | null>(start.card);
  const [index, setIndex] = useState(start.index);
  const [flipped, setFlipped] = useState(false);
  const [stats, setStats] = useState({ correct: 0, wrong: 0 });
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const rot = useRef(new Animated.Value(0)).current;
  const enter = useRef(new Animated.Value(1)).current;

  const flip = () => {
    Haptics.selectionAsync().catch(() => {});
    Animated.timing(rot, { toValue: flipped ? 0 : 1, duration: 420, easing: Easing.out(Easing.cubic), useNativeDriver: true }).start();
    setFlipped(!flipped);
  };

  const grade = async (ok: boolean) => {
    if (busy) return;
    setBusy(true);
    Haptics.impactAsync(ok ? Haptics.ImpactFeedbackStyle.Light : Haptics.ImpactFeedbackStyle.Medium).catch(() => {});
    try {
      const r = await api<StudyNext>(`/flash/study/${start.session_id}/grade`, { method: 'POST', body: { is_correct: ok } });
      setStats({ correct: r.stats?.correct ?? 0, wrong: r.stats?.wrong ?? 0 });
      if (r.status === 'done' || !r.card) { setDone(true); return; }
      enter.setValue(0);
      rot.setValue(0);
      setFlipped(false);
      setCard(r.card);
      setIndex(r.index);
      Animated.spring(enter, { toValue: 1, useNativeDriver: true, friction: 8 }).start();
    } catch (e: any) {
      Alert.alert('Erreur', e?.message);
    } finally { setBusy(false); }
  };

  useEffect(() => { enter.setValue(0); Animated.spring(enter, { toValue: 1, useNativeDriver: true, friction: 8 }).start(); }, [enter]);

  const frontRot = rot.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '180deg'] });
  const backRot = rot.interpolate({ inputRange: [0, 1], outputRange: ['180deg', '360deg'] });
  const answered = stats.correct + stats.wrong;

  if (done) {
    const pct = answered ? Math.round((stats.correct / answered) * 100) : 0;
    return (
      <Screen>
        <Header title={title} sub="Révision terminée" onBack={onExit} />
        <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', padding: 28, paddingBottom: 90 }}>
          <Image source={require('../../../assets/files-diamant.png')} style={{ width: 90, height: 90 }} contentFit="contain" />
          <Text style={st.score}>{pct}<Text style={st.scoreSm}> %</Text></Text>
          <Text style={st.studyS}>{stats.correct} su{stats.correct > 1 ? 'es' : 'e'} · {stats.wrong} à revoir</Text>
          <View style={{ flexDirection: 'row', gap: 10, marginTop: 26 }}>
            <Button title="Recommencer" icon="refresh" onPress={onAgain} />
            <Button title="Retour au deck" variant="ghost" onPress={onExit} />
          </View>
        </View>
      </Screen>
    );
  }

  return (
    <Screen>
      <Header title={title} sub={`Carte ${index} sur ${start.total}`} onBack={() => Alert.alert('Arrêter la révision ?', undefined, [{ text: 'Continuer', style: 'cancel' }, { text: 'Arrêter', onPress: onExit }])} />
      <View style={st.progress}><View style={[st.progressIn, { width: `${(answered / start.total) * 100}%` }]} /></View>
      <View style={{ flexDirection: 'row', justifyContent: 'center', gap: 16, marginTop: 10 }}>
        <Text style={[st.count, { color: colors.green }]}>{stats.correct} su{stats.correct > 1 ? 'es' : 'e'}</Text>
        <Text style={[st.count, { color: colors.orange }]}>{stats.wrong} à revoir</Text>
      </View>

      <Animated.View style={{ flex: 1, padding: 20, opacity: enter, transform: [{ translateY: enter.interpolate({ inputRange: [0, 1], outputRange: [24, 0] }) }] }}>
        <Pressable onPress={flip} style={{ flex: 1 }}>
          <Animated.View style={[st.face, { transform: [{ perspective: 1200 }, { rotateY: frontRot }] }]}>
            <Text style={[st.faceLbl, { color: colors.blue }]}>Question</Text>
            <ScrollView contentContainerStyle={{ flexGrow: 1, justifyContent: 'center' }}><Text style={st.faceTxt}>{card?.front}</Text></ScrollView>
            <View style={st.hint}><Icon name="refresh" size={13} color={colors.text3} /><Text style={st.hintTxt}>Touche pour retourner</Text></View>
          </Animated.View>
          <Animated.View style={[st.face, st.faceBack, { transform: [{ perspective: 1200 }, { rotateY: backRot }] }]}>
            <Text style={[st.faceLbl, { color: colors.text3 }]}>Réponse</Text>
            <ScrollView contentContainerStyle={{ flexGrow: 1, justifyContent: 'center' }}><Text style={[st.faceTxt, { fontSize: 18, lineHeight: 27 }]}>{card?.back}</Text></ScrollView>
          </Animated.View>
        </Pressable>
      </Animated.View>

      <View style={{ flexDirection: 'row', gap: 10, paddingHorizontal: 20, paddingBottom: 26 }}>
        {flipped ? (
          <>
            <Pressable onPress={() => grade(false)} disabled={busy} style={[st.gradeBtn, { backgroundColor: 'rgba(255,159,90,0.14)' }]}>
              <Icon name="close" size={15} color={colors.orange} strokeWidth={2.6} /><Text style={[st.gradeTxt, { color: colors.orange }]}>À revoir</Text>
            </Pressable>
            <Pressable onPress={() => grade(true)} disabled={busy} style={[st.gradeBtn, { backgroundColor: colors.green }]}>
              <Icon name="check" size={16} color={colors.ink} strokeWidth={2.8} /><Text style={[st.gradeTxt, { color: colors.ink }]}>Je savais</Text>
            </Pressable>
          </>
        ) : (
          <Button title="Voir la réponse" onPress={flip} style={{ flex: 1 }} />
        )}
      </View>
    </Screen>
  );
}

const st = StyleSheet.create({
  studyBtn: { flexDirection: 'row', alignItems: 'center', gap: 14, padding: 16, borderRadius: 20, backgroundColor: 'rgba(122,167,255,0.1)', borderWidth: 1, borderColor: colors.blueLine },
  studyT: { fontFamily: fonts.bold, fontSize: 17, color: colors.text },
  studyS: { fontFamily: fonts.regular, fontSize: 12.5, color: colors.text3, marginTop: 3 },
  play: { width: 36, height: 36, borderRadius: 18, backgroundColor: '#fff', alignItems: 'center', justifyContent: 'center' },
  genBtn: { flexDirection: 'row', alignItems: 'center', gap: 10, height: 48, paddingHorizontal: 16, borderRadius: 14, backgroundColor: colors.panel },
  genTxt: { flex: 1, fontFamily: fonts.semibold, fontSize: 14, color: colors.text },
  card: { padding: 14, borderRadius: 14, backgroundColor: colors.panel },
  front: { fontFamily: fonts.semibold, fontSize: 14.5, lineHeight: 20, color: colors.text },
  back: { fontFamily: fonts.regular, fontSize: 13, lineHeight: 19, color: colors.text3, marginTop: 4 },
  tag: { fontFamily: fonts.mono, fontSize: 10.5, color: colors.text3, backgroundColor: colors.panel2, paddingHorizontal: 7, paddingVertical: 2, borderRadius: 6, overflow: 'hidden' },
  progress: { height: 3, marginHorizontal: 20, borderRadius: 9, backgroundColor: colors.panel3, overflow: 'hidden' },
  progressIn: { height: '100%', backgroundColor: colors.blue, borderRadius: 9 },
  count: { fontFamily: fonts.monoBold, fontSize: 11.5 },
  face: { ...StyleSheet.absoluteFill, padding: 22, borderRadius: 26, backgroundColor: '#121a33', borderWidth: 1, borderColor: colors.blueLine, backfaceVisibility: 'hidden' },
  faceBack: { backgroundColor: '#14151F', borderColor: colors.line2 },
  faceLbl: { fontFamily: fonts.monoBold, fontSize: 10, letterSpacing: 1.3, textTransform: 'uppercase' },
  faceTxt: { fontFamily: fonts.semibold, fontSize: 21, lineHeight: 30, letterSpacing: -0.3, color: colors.text, textAlign: 'center' },
  hint: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6 },
  hintTxt: { fontFamily: fonts.medium, fontSize: 11.5, color: colors.text3 },
  gradeBtn: { flex: 1, height: 54, borderRadius: 16, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8 },
  gradeTxt: { fontFamily: fonts.bold, fontSize: 15 },
  score: { marginTop: 14, fontFamily: fonts.light, fontSize: 64, letterSpacing: -2.5, color: colors.text },
  scoreSm: { fontFamily: fonts.regular, fontSize: 24, color: colors.text3 },
});
