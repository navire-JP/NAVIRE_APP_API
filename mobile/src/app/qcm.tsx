import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Alert, Animated, Easing, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { Image } from 'expo-image';
import { router, useLocalSearchParams } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { Header, Screen } from '@/components/Screen';
import { Icon } from '@/components/Icon';
import { Button, Chips, Empty, ErrorState, Skeleton } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { pickAndUploadPdf } from '@/lib/files';
import { useApi } from '@/lib/useApi';
import type { FilesPage, QcmAnswer, QcmState } from '@/lib/types';
import { colors, fonts } from '@/theme';

type Diff = 'easy' | 'medium' | 'hard';
const DIFFS: { key: Diff; label: string }[] = [
  { key: 'easy', label: 'Facile' },
  { key: 'medium', label: 'Moyen' },
  { key: 'hard', label: 'Difficile' },
];
const LETTERS = ['A', 'B', 'C', 'D'];

/**
 * QCM sur un PDF de « Mes fichiers » (app/routers/qcm.py) : POST /qcm/start,
 * GET /current tant que l'IA génère, POST /answer (elo), POST /next, POST /close.
 */
export default function Qcm() {
  const { user } = useAuth();
  const params = useLocalSearchParams<{ file?: string }>();
  const [session, setSession] = useState<string | null>(null);
  if (!user) {
    return (
      <Screen>
        <Header title="QCM" />
        <Empty icon="target" title="Connecte-toi" text="Les QCM se font sur tes propres PDF, avec ton compte NAVIRE."
          action={<Button title="Se connecter" small onPress={() => router.push('/connexion')} />} />
      </Screen>
    );
  }
  return session
    ? <Play sessionId={session} onExit={() => setSession(null)} />
    : <Setup initialFile={params.file ? Number(params.file) : undefined} onStart={setSession} />;
}

/* ================================================================ Réglages */

function Setup({ initialFile, onStart }: { initialFile?: number; onStart: (sid: string) => void }) {
  const files = useApi(() => api<FilesPage>('/files'));
  const [file, setFile] = useState<number | undefined>(initialFile);
  const [diff, setDiff] = useState<Diff>('medium');
  const [pages, setPages] = useState('');
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    if (!file && files.data?.items.length) setFile(files.data.items[0].id);
  }, [files.data, file]);

  const start = async () => {
    if (!file) return;
    setBusy(true);
    try {
      const r = await api<{ session_id: string; reuse: boolean }>('/qcm/start', { method: 'POST', body: { file_id: file, difficulty: diff, pages } });
      onStart(r.session_id);
    } catch (e: any) {
      Alert.alert('QCM indisponible', e?.message || 'Réessaie.');
    } finally {
      setBusy(false);
    }
  };

  const upload = async () => {
    setUploading(true);
    try { if (await pickAndUploadPdf()) files.refresh(); } catch (e: any) { Alert.alert('Envoi impossible', e?.message); } finally { setUploading(false); }
  };

  return (
    <Screen>
      <Header title="QCM" sub="Cinq questions, corrigées, sur ton cours" />
      <ScrollView contentContainerStyle={{ paddingHorizontal: 20, paddingBottom: 40 }}>
        <View style={st.hero}>
          <Image source={require('../../assets/profil-qcm.png')} style={{ width: 64, height: 64 }} contentFit="contain" />
          <View style={{ flex: 1 }}>
            <Text style={st.heroT}>S'entraîner</Text>
            <Text style={st.heroS}>NAVIRE AI lit ton PDF et te pose des questions de type CRFPA. Chaque bonne réponse te fait gagner de l'elo.</Text>
          </View>
        </View>

        <Text style={st.lbl}>Ton cours</Text>
        {files.loading ? <View style={{ gap: 8 }}>{[0, 1].map((i) => <Skeleton key={i} h={52} r={14} />)}</View>
          : files.error ? <ErrorState message={files.error} onRetry={files.reload} />
          : (
            <View style={{ gap: 8 }}>
              {(files.data?.items ?? []).map((f) => {
                const on = f.id === file;
                return (
                  <Pressable key={f.id} onPress={() => setFile(f.id)} style={[st.file, on && st.fileOn]}>
                    <Image source={require('../../assets/files-cristal.png')} style={{ width: 24, height: 24 }} contentFit="contain" />
                    <Text style={st.fileName} numberOfLines={1}>{f.filename_original}</Text>
                    <View style={[st.radio, on && { borderColor: colors.blue }]}>{on && <View style={st.radioDot} />}</View>
                  </Pressable>
                );
              })}
              <Pressable onPress={upload} style={[st.file, { borderStyle: 'dashed' }]}>
                {uploading ? <ActivityIndicator color={colors.blue} size="small" /> : <Icon name="plus" size={18} color={colors.blue} />}
                <Text style={[st.fileName, { color: colors.blue }]}>Déposer un PDF</Text>
              </Pressable>
            </View>
          )}

        <Text style={st.lbl}>Difficulté</Text>
        <Chips items={DIFFS} value={diff} onChange={setDiff} style={{ paddingHorizontal: 0 }} />

        <Text style={st.lbl}>Pages (facultatif)</Text>
        <TextInput value={pages} onChangeText={setPages} placeholder="1-5, 8 : vide pour tout le PDF" placeholderTextColor={colors.text4} style={st.input} keyboardType="numbers-and-punctuation" />

        <Button title="Lancer le QCM" icon="bolt" loading={busy} disabled={!file} onPress={start} style={{ marginTop: 24 }} />
      </ScrollView>
    </Screen>
  );
}

/* ================================================================ Partie */

type Ready = Extract<QcmState, { status: 'ready' }>;

function Play({ sessionId, onExit }: { sessionId: string; onExit: () => void }) {
  const [q, setQ] = useState<Ready | null>(null);
  const [gen, setGen] = useState<{ detail?: string; n: number; total: number } | null>({ n: 0, total: 5 });
  const [error, setError] = useState<string | null>(null);
  const [picked, setPicked] = useState<number | null>(null);
  const [answer, setAnswer] = useState<QcmAnswer | null>(null);
  const [sending, setSending] = useState(false);
  const [done, setDone] = useState(false);
  const [score, setScore] = useState({ ok: 0, n: 0, elo: 0 });
  const poll = useRef<ReturnType<typeof setTimeout> | null>(null);
  const alive = useRef(true);

  const apply = useCallback((s: QcmState) => {
    if (s.status === 'ready') { setQ(s); setGen(null); setPicked(null); setAnswer(null); }
    else if (s.status === 'generating') { setGen({ detail: s.detail, n: s.generated_count ?? 0, total: s.total }); schedule(); }
    else if (s.status === 'done') { setDone(true); setGen(null); }
    else setError(s.detail || 'La génération a échoué.');
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fetchCurrent = useCallback(async () => {
    try {
      const s = await api<QcmState>(`/qcm/${sessionId}/current`, { timeoutMs: 30000 });
      if (alive.current) apply(s);
    } catch (e: any) {
      if (alive.current) schedule(4000);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId]);

  function schedule(ms = 2000) {
    if (poll.current) clearTimeout(poll.current);
    poll.current = setTimeout(fetchCurrent, ms);
  }

  useEffect(() => {
    alive.current = true;
    fetchCurrent();
    return () => { alive.current = false; if (poll.current) clearTimeout(poll.current); };
  }, [fetchCurrent]);

  const choose = async (i: number) => {
    if (answer || sending || !q) return;
    setPicked(i);
    setSending(true);
    try {
      const r = await api<QcmAnswer>(`/qcm/${sessionId}/answer`, { method: 'POST', body: { choice_index: i } });
      setAnswer(r);
      Haptics.notificationAsync(r.is_correct ? Haptics.NotificationFeedbackType.Success : Haptics.NotificationFeedbackType.Error).catch(() => {});
      if (r.status === 'answered') setScore((s) => ({ ok: s.ok + (r.is_correct ? 1 : 0), n: s.n + 1, elo: s.elo + (r.elo_delta || 0) }));
    } catch (e: any) {
      setPicked(null);
      Alert.alert('Réponse non envoyée', e?.message);
    } finally {
      setSending(false);
    }
  };

  const next = async () => {
    setSending(true);
    try {
      const s = await api<QcmState>(`/qcm/${sessionId}/next`, { method: 'POST' });
      if (s.status === 'generating') { setQ(null); setAnswer(null); setPicked(null); }
      apply(s);
    } catch (e: any) {
      Alert.alert('Erreur', e?.message);
    } finally {
      setSending(false);
    }
  };

  const quit = () => {
    api(`/qcm/${sessionId}/close`, { method: 'POST' }).catch(() => {});
    onExit();
  };

  const confirmQuit = () => {
    if (done || error) return quit();
    Alert.alert('Quitter le QCM ?', 'La session sera fermée.', [{ text: 'Continuer', style: 'cancel' }, { text: 'Quitter', style: 'destructive', onPress: quit }]);
  };

  const total = q?.total ?? gen?.total ?? 5;
  const index = q?.index ?? Math.min(score.n + 1, total);

  return (
    <Screen>
      <Header title="QCM" sub={done ? 'Terminé' : `Question ${index} sur ${total}`} onBack={confirmQuit}
        right={!done && <View style={st.eloPill}><Text style={st.eloPillTxt}>{score.elo >= 0 ? '+' : ''}{score.elo} elo</Text></View>} />
      <View style={st.progress}>
        {Array.from({ length: total }, (_, i) => (
          <View key={i} style={[st.progSeg, i < score.n && { backgroundColor: colors.blue }, i === score.n && !done && { backgroundColor: colors.blueLine }]} />
        ))}
      </View>

      {error ? (
        <ErrorState message={error} onRetry={quit} />
      ) : done ? (
        <Summary score={score} total={total} onAgain={quit} />
      ) : !q ? (
        <Generating n={gen?.n ?? 0} total={total} detail={gen?.detail} />
      ) : (
        <ScrollView contentContainerStyle={{ paddingHorizontal: 20, paddingBottom: 40 }}>
          <Text style={st.question}>{q.question}</Text>
          <View style={{ gap: 10, marginTop: 20 }}>
            {q.choices.map((c, i) => {
              const isRight = answer && answer.correct_index === i;
              const isWrong = answer && picked === i && !answer.is_correct;
              return (
                <Pressable key={i} onPress={() => choose(i)} disabled={!!answer || sending}
                  style={({ pressed }) => [st.choice, pressed && !answer && { backgroundColor: colors.panel2 },
                    picked === i && !answer && { borderColor: colors.blue },
                    isRight && { borderColor: colors.green, backgroundColor: 'rgba(91,227,163,0.1)' },
                    isWrong && { borderColor: colors.red, backgroundColor: 'rgba(255,107,107,0.1)' },
                    answer && !isRight && !isWrong && { opacity: 0.5 }]}>
                  <View style={[st.letter, isRight && { backgroundColor: colors.green }, isWrong && { backgroundColor: colors.red }]}>
                    {isRight ? <Icon name="check" size={13} color={colors.ink} strokeWidth={3} /> : isWrong ? <Icon name="close" size={12} color={colors.ink} strokeWidth={3} />
                      : <Text style={st.letterTxt}>{LETTERS[i]}</Text>}
                  </View>
                  <Text style={st.choiceTxt}>{c}</Text>
                  {sending && picked === i && <ActivityIndicator size="small" color={colors.blue} />}
                </Pressable>
              );
            })}
          </View>

          {answer && (
            <View style={[st.verdict, { borderColor: answer.is_correct ? 'rgba(91,227,163,0.35)' : 'rgba(255,107,107,0.35)' }]}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
                <Text style={[st.verdictT, { color: answer.is_correct ? colors.green : colors.red }]}>{answer.is_correct ? 'Bonne réponse' : 'Raté'}</Text>
                {answer.elo_delta !== 0 && <Text style={st.delta}>{answer.elo_delta > 0 ? '+' : ''}{answer.elo_delta} elo</Text>}
              </View>
              {answer.explanation.split('\n').map((l) => l.trim()).filter(Boolean).map((l, i) => {
                const ok = l.startsWith('✅');
                const ko = l.startsWith('❌');
                return (
                  <View key={i} style={{ flexDirection: 'row', gap: 8, marginTop: 8 }}>
                    {(ok || ko) && <View style={[st.dot, { backgroundColor: ok ? colors.green : 'rgba(255,107,107,0.7)' }]} />}
                    <Text style={[st.expl, ok && { color: colors.text }]}>{l.replace(/^[✅❌]\s*/, '')}</Text>
                  </View>
                );
              })}
              <Button title={answer.index >= answer.total ? 'Voir mon score' : 'Question suivante'} loading={sending} onPress={next} style={{ marginTop: 16 }} />
            </View>
          )}
        </ScrollView>
      )}
    </Screen>
  );
}

function Generating({ n, total, detail }: { n: number; total: number; detail?: string }) {
  const spin = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    const loop = Animated.loop(Animated.timing(spin, { toValue: 1, duration: 2600, easing: Easing.inOut(Easing.ease), useNativeDriver: true }));
    loop.start();
    return () => loop.stop();
  }, [spin]);
  const rotate = spin.interpolate({ inputRange: [0, 0.5, 1], outputRange: ['-6deg', '6deg', '-6deg'] });
  const scale = spin.interpolate({ inputRange: [0, 0.5, 1], outputRange: [1, 1.06, 1] });
  return (
    <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', padding: 30, paddingBottom: 90 }}>
      <Animated.View style={{ transform: [{ rotate }, { scale }] }}>
        <Image source={require('../../assets/profil-qcm.png')} style={{ width: 96, height: 96 }} contentFit="contain" />
      </Animated.View>
      <Text style={[st.heroT, { marginTop: 18, textAlign: 'center' }]}>NAVIRE AI prépare tes questions</Text>
      <Text style={[st.heroS, { textAlign: 'center' }]}>{n > 0 ? `${n} sur ${total} prêtes` : detail && !/^Démarrage/.test(detail) ? detail : 'Lecture du PDF…'}</Text>
    </View>
  );
}

function Summary({ score, total, onAgain }: { score: { ok: number; n: number; elo: number }; total: number; onAgain: () => void }) {
  const pct = score.n ? Math.round((score.ok / score.n) * 100) : 0;
  return (
    <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', padding: 28, paddingBottom: 90 }}>
      <Image source={require('../../assets/profil-rang.png')} style={{ width: 96, height: 96 }} contentFit="contain" />
      <Text style={st.bigScore}>{score.ok}<Text style={st.bigScoreSm}> / {score.n || total}</Text></Text>
      <Text style={st.heroS}>{pct >= 80 ? 'Excellent, la notion est acquise.' : pct >= 50 ? 'Pas mal : relis les explications ratées.' : 'Reprends ce passage du cours, puis retente.'}</Text>
      <View style={[st.eloPill, { marginTop: 14 }]}><Text style={st.eloPillTxt}>{score.elo >= 0 ? '+' : ''}{score.elo} elo</Text></View>
      <View style={{ flexDirection: 'row', gap: 10, marginTop: 26 }}>
        <Button title="Nouveau QCM" icon="refresh" onPress={onAgain} />
        <Button title="Classement" variant="ghost" onPress={() => router.push('/classement')} />
      </View>
    </View>
  );
}

const st = StyleSheet.create({
  hero: { flexDirection: 'row', alignItems: 'center', gap: 14, padding: 16, borderRadius: 20, backgroundColor: colors.panel },
  heroT: { fontFamily: fonts.semibold, fontSize: 16, color: colors.text },
  heroS: { fontFamily: fonts.regular, fontSize: 12.5, lineHeight: 18, color: colors.text3, marginTop: 4 },
  lbl: { marginTop: 22, marginBottom: 10, fontFamily: fonts.monoBold, fontSize: 9.5, letterSpacing: 1.2, textTransform: 'uppercase', color: colors.text4 },
  file: { flexDirection: 'row', alignItems: 'center', gap: 12, height: 52, paddingHorizontal: 14, borderRadius: 14, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.panel },
  fileOn: { borderColor: colors.blueLine, backgroundColor: colors.blueSoft },
  fileName: { flex: 1, fontFamily: fonts.medium, fontSize: 13.5, color: colors.text },
  radio: { width: 18, height: 18, borderRadius: 9, borderWidth: 1.5, borderColor: colors.line2, alignItems: 'center', justifyContent: 'center' },
  radioDot: { width: 8, height: 8, borderRadius: 4, backgroundColor: colors.blue },
  input: { height: 46, paddingHorizontal: 14, borderRadius: 14, backgroundColor: colors.panel2, fontFamily: fonts.regular, fontSize: 14, color: colors.text },
  progress: { flexDirection: 'row', gap: 4, paddingHorizontal: 20, marginBottom: 18 },
  progSeg: { flex: 1, height: 3, borderRadius: 9, backgroundColor: colors.panel3 },
  eloPill: { paddingHorizontal: 10, height: 26, borderRadius: 13, backgroundColor: colors.blueSoft, alignItems: 'center', justifyContent: 'center' },
  eloPillTxt: { fontFamily: fonts.monoBold, fontSize: 11.5, color: colors.blue },
  question: { fontFamily: fonts.semibold, fontSize: 19, lineHeight: 27, letterSpacing: -0.3, color: colors.text },
  choice: { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 14, borderRadius: 16, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.panel },
  letter: { width: 28, height: 28, borderRadius: 9, backgroundColor: colors.panel3, alignItems: 'center', justifyContent: 'center' },
  letterTxt: { fontFamily: fonts.monoBold, fontSize: 12.5, color: colors.text2 },
  choiceTxt: { flex: 1, fontFamily: fonts.regular, fontSize: 14.5, lineHeight: 21, color: colors.text },
  verdict: { marginTop: 20, padding: 16, borderRadius: 18, borderWidth: 1, backgroundColor: colors.panel },
  verdictT: { fontFamily: fonts.bold, fontSize: 16 },
  delta: { fontFamily: fonts.monoBold, fontSize: 12, color: colors.blue },
  dot: { width: 6, height: 6, borderRadius: 3, marginTop: 7 },
  expl: { flex: 1, fontFamily: fonts.regular, fontSize: 13.5, lineHeight: 20, color: colors.text2 },
  bigScore: { marginTop: 14, fontFamily: fonts.light, fontSize: 64, letterSpacing: -2.5, color: colors.text },
  bigScoreSm: { fontFamily: fonts.regular, fontSize: 24, letterSpacing: 0, color: colors.text3 },
});
