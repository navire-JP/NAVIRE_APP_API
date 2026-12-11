import React, { useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import * as Haptics from 'expo-haptics';
import { api } from '@/lib/api';
import type { LibBlock } from '@/lib/types';
import { colors, fonts } from '@/theme';
import { InlineHtml } from './RichText';
import { Icon } from './Icon';

/** Deux palettes de lecture, comme lib.html : papier (par défaut) et sombre. */
export type ReaderPalette = {
  bg: string; text: string; text2: string; text3: string; strong: string; blue: string;
  blueSoft: string; goalBg: string; goalBorder: string; quoteBg: string; line: string; card: string; hl: string;
};

export const PAPER: ReaderPalette = {
  bg: '#F6F5F1', text: 'rgba(21,23,31,0.88)', text2: 'rgba(21,23,31,0.74)', text3: 'rgba(21,23,31,0.52)', strong: '#15171F',
  blue: '#2F62E8', blueSoft: 'rgba(47,98,232,0.12)', goalBg: 'rgba(47,98,232,0.06)', goalBorder: 'rgba(47,98,232,0.18)',
  quoteBg: 'rgba(47,98,232,0.05)', line: 'rgba(20,24,40,0.12)', card: '#FFFFFF', hl: 'rgba(255,196,0,0.28)',
};

export const NIGHT: ReaderPalette = {
  bg: colors.bg, text: 'rgba(255,255,255,0.86)', text2: 'rgba(255,255,255,0.72)', text3: 'rgba(255,255,255,0.45)', strong: '#FFFFFF',
  blue: colors.blue, blueSoft: 'rgba(122,167,255,0.18)', goalBg: 'rgba(122,167,255,0.07)', goalBorder: 'rgba(122,167,255,0.18)',
  quoteBg: 'rgba(122,167,255,0.06)', line: 'rgba(255,255,255,0.12)', card: 'rgba(14,16,30,0.92)', hl: 'rgba(255,209,102,0.2)',
};

export function Block({ b, p, size = 17 }: { b: LibBlock; p: ReaderPalette; size?: number }) {
  const lh = Math.round(size * 1.7);
  const theme = {
    base: { fontFamily: fonts.serif, fontSize: size, lineHeight: lh, color: p.text },
    lead: { fontFamily: fonts.bold, fontSize: size * 0.88, color: p.strong },
    art: { backgroundColor: p.blueSoft, color: p.strong },
    hl: { backgroundColor: p.hl, color: p.strong },
    link: { color: p.blue, textDecorationLine: 'underline' as const },
  };
  const html = 'html' in b && b.html ? b.html : '';

  switch (b.t) {
    case 'h1':
      return <Text selectable style={[r.h1, { color: p.strong }]}>{b.text}</Text>;
    case 'h2':
      return <Text selectable style={[r.h2, { color: p.strong }]}>{b.text}</Text>;
    case 'h3':
      return <Text selectable style={[r.h3, { color: p.strong }]}>{b.text}</Text>;
    case 'pdp':
      return (
        <View style={r.pdp}>
          <Text style={[r.pdpText, { color: p.blue }]}>{b.text}</Text>
          <View style={{ flex: 1, height: 1, backgroundColor: p.goalBorder }} />
        </View>
      );
    case 'goal':
      return (
        <View style={[r.goal, { backgroundColor: p.goalBg, borderColor: p.goalBorder }]}>
          <InlineHtml html={html.replace(/<\/?em>/g, '')} theme={{ ...theme, base: { fontFamily: fonts.medium, fontSize: 14, lineHeight: 22, color: p.strong } }} />
        </View>
      );
    case 'quote':
      return (
        <View style={[r.quote, { borderLeftColor: p.blue, backgroundColor: p.quoteBg }]}>
          <InlineHtml html={html} theme={{ ...theme, base: { ...theme.base, fontSize: size * 0.95, color: p.text2 } }} />
        </View>
      );
    case 'table': {
      const rows = (b as { rows?: string[][] }).rows ?? [];
      return (
        <View style={[r.table, { borderColor: p.line }]}>
          {rows.map((row, i) => (
            <View key={i} style={[r.tr, i > 0 && { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: p.line }, i === 0 && { backgroundColor: p.goalBg }]}>
              {row.map((cell, j) => (
                <Text key={j} selectable style={[r.td, { color: i === 0 || j === 0 ? p.strong : p.text2, fontFamily: i === 0 || j === 0 ? fonts.semibold : fonts.regular, flex: j === 0 ? 0.8 : 1.4 }]}>
                  {cell}
                </Text>
              ))}
            </View>
          ))}
        </View>
      );
    }
    default:
      return html ? <InlineHtml html={html} theme={theme} style={{ marginBottom: 14 }} /> : null;
  }
}

/* -------------------------------------------------------------- Point de passage (Lib+) */

type Question = { id: string; type: 'qcm' | 'short' | string; question: string; choices?: string[] };
type Result = {
  correction: { correct: boolean; expected?: string; explication?: string };
  passed: boolean; reussi: boolean; elo_gagne: number; unlocked: boolean; essais_restants: number; peut_passer: boolean;
};

export function Checkpoint({ gate, p, onUnlocked }: {
  gate: { id: number; titre?: string; recompense_elo?: number; attempts?: number; essais_max?: number; peut_passer?: boolean };
  p: ReaderPalette;
  onUnlocked: () => void;
}) {
  const [q, setQ] = useState<Question | null>(null);
  const [loading, setLoading] = useState(false);
  const [choice, setChoice] = useState<number | null>(null);
  const [text, setText] = useState('');
  const [res, setRes] = useState<Result | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true); setError(null); setRes(null); setChoice(null); setText('');
    try { setQ((await api<{ question: Question }>(`/lib/checkpoints/${gate.id}/question`)).question); }
    catch (e: any) { setError(e?.message); } finally { setLoading(false); }
  };

  const submit = async () => {
    if (!q) return;
    setLoading(true); setError(null);
    try {
      const out = await api<Result>(`/lib/checkpoints/${gate.id}/submit`, {
        method: 'POST', body: { question_id: q.id, answer: q.type === 'qcm' ? choice : text },
      });
      setRes(out);
      Haptics.notificationAsync(out.reussi ? Haptics.NotificationFeedbackType.Success : Haptics.NotificationFeedbackType.Error).catch(() => {});
    } catch (e: any) { setError(e?.message); } finally { setLoading(false); }
  };

  const skip = async () => {
    setLoading(true);
    try { await api(`/lib/checkpoints/${gate.id}/passer`, { method: 'POST' }); onUnlocked(); }
    catch (e: any) { setError(e?.message); } finally { setLoading(false); }
  };

  return (
    <View style={[r.cp, { backgroundColor: p.card, borderColor: p.goalBorder }]}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
        <View style={[r.cpIco, { backgroundColor: p.blue }]}><Icon name="target" size={16} color="#fff" /></View>
        <View style={{ flex: 1 }}>
          <Text style={[r.cpLabel, { color: p.blue }]}>Point de passage</Text>
          <Text style={[r.cpTitle, { color: p.strong }]}>{gate.titre || 'Vérifie ta compréhension'}</Text>
        </View>
        {!!gate.recompense_elo && <Text style={[r.cpElo, { backgroundColor: p.blue }]}>+{gate.recompense_elo} elo</Text>}
      </View>

      {!q ? (
        <>
          <Text style={[r.cpText, { color: p.text2 }]}>Une question pour débloquer la suite du cours. Trois essais, puis tu pourras passer.</Text>
          <Pressable onPress={load} style={[r.cpBtn, { backgroundColor: p.strong }]}>
            {loading ? <ActivityIndicator color={p.bg} /> : <Text style={[r.cpBtnText, { color: p.bg }]}>Répondre</Text>}
          </Pressable>
          {gate.peut_passer && <Pressable onPress={skip}><Text style={[r.cpLink, { color: p.text3 }]}>Passer à la suite (sans elo)</Text></Pressable>}
        </>
      ) : (
        <>
          <Text style={[r.cpQ, { color: p.strong }]}>{q.question}</Text>
          {q.type === 'qcm' ? (
            <View style={{ gap: 8 }}>
              {(q.choices ?? []).map((c, i) => {
                const on = choice === i;
                return (
                  <Pressable key={i} disabled={!!res?.passed} onPress={() => setChoice(i)} style={[r.choice, { borderColor: on ? p.blue : p.line, backgroundColor: on ? p.blueSoft : 'transparent' }]}>
                    <Text style={[r.kbd, { borderColor: on ? p.blue : p.line, color: on ? p.blue : p.text3 }]}>{String.fromCharCode(65 + i)}</Text>
                    <Text style={{ flex: 1, color: p.strong, fontFamily: fonts.regular, fontSize: 14.5, lineHeight: 20 }}>{c}</Text>
                  </Pressable>
                );
              })}
            </View>
          ) : (
            <TextInput value={text} onChangeText={setText} placeholder="Ta réponse" placeholderTextColor={p.text3}
              style={[r.input, { color: p.strong, borderColor: p.line }]} editable={!res?.passed} />
          )}

          {res && (
            <View style={[r.fb, { backgroundColor: res.reussi ? 'rgba(91,227,163,0.14)' : 'rgba(255,107,107,0.12)' }]}>
              <Text style={{ fontFamily: fonts.semibold, color: p.strong, fontSize: 14 }}>
                {res.reussi ? `Bien joué${res.elo_gagne ? ` · +${res.elo_gagne} elo` : ''}` : res.passed ? 'Déjà validé' : `Pas tout à fait · ${res.essais_restants} essai(s) restant(s)`}
              </Text>
              {!!res.correction.expected && (res.passed || res.peut_passer) && <Text style={{ color: p.text2, marginTop: 4, fontSize: 13.5 }}>Réponse : {res.correction.expected}</Text>}
              {!!res.correction.explication && <Text style={{ color: p.text2, marginTop: 4, fontSize: 13.5, lineHeight: 19 }}>{res.correction.explication}</Text>}
            </View>
          )}

          {res?.passed ? (
            <Pressable onPress={onUnlocked} style={[r.cpBtn, { backgroundColor: p.blue }]}><Text style={[r.cpBtnText, { color: '#fff' }]}>Continuer la lecture</Text></Pressable>
          ) : res && !res.reussi ? (
            <View style={{ gap: 6 }}>
              <Pressable onPress={load} style={[r.cpBtn, { backgroundColor: p.strong }]}><Text style={[r.cpBtnText, { color: p.bg }]}>Nouvelle question</Text></Pressable>
              {res.peut_passer && <Pressable onPress={skip}><Text style={[r.cpLink, { color: p.text3 }]}>Passer à la suite (sans elo)</Text></Pressable>}
            </View>
          ) : (
            <Pressable onPress={submit} disabled={loading || (q.type === 'qcm' ? choice == null : !text.trim())}
              style={[r.cpBtn, { backgroundColor: p.strong, opacity: (q.type === 'qcm' ? choice == null : !text.trim()) ? 0.4 : 1 }]}>
              {loading ? <ActivityIndicator color={p.bg} /> : <Text style={[r.cpBtnText, { color: p.bg }]}>Valider</Text>}
            </Pressable>
          )}
        </>
      )}
      {error && <Text style={{ color: colors.red, marginTop: 10, fontSize: 13 }}>{error}</Text>}
    </View>
  );
}

const r = StyleSheet.create({
  h1: { fontFamily: fonts.black, fontSize: 22, lineHeight: 28, letterSpacing: -0.4, marginTop: 36, marginBottom: 10 },
  h2: { fontFamily: fonts.bold, fontSize: 18.5, lineHeight: 25, letterSpacing: -0.3, marginTop: 26, marginBottom: 10 },
  h3: { fontFamily: fonts.semibold, fontSize: 16, lineHeight: 22, marginTop: 18, marginBottom: 8 },
  pdp: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 28, marginBottom: 10 },
  pdpText: { fontFamily: fonts.bold, fontSize: 11, letterSpacing: 1.3, textTransform: 'uppercase' },
  goal: { padding: 14, borderRadius: 12, borderWidth: 1, marginTop: 6, marginBottom: 18 },
  quote: { borderLeftWidth: 3, paddingVertical: 12, paddingHorizontal: 16, borderTopRightRadius: 12, borderBottomRightRadius: 12, marginBottom: 16 },
  table: { borderWidth: 1, borderRadius: 12, overflow: 'hidden', marginBottom: 18 },
  tr: { flexDirection: 'row' },
  td: { padding: 10, fontSize: 13, lineHeight: 19 },
  cp: { marginTop: 10, marginBottom: 16, padding: 18, borderRadius: 20, borderWidth: 1, gap: 14 },
  cpIco: { width: 32, height: 32, borderRadius: 16, alignItems: 'center', justifyContent: 'center' },
  cpLabel: { fontFamily: fonts.monoBold, fontSize: 10, letterSpacing: 1.2, textTransform: 'uppercase' },
  cpTitle: { fontFamily: fonts.bold, fontSize: 15.5, marginTop: 2 },
  cpElo: { color: '#fff', fontFamily: fonts.bold, fontSize: 11.5, paddingHorizontal: 9, paddingVertical: 3, borderRadius: 99, overflow: 'hidden' },
  cpText: { fontFamily: fonts.regular, fontSize: 14, lineHeight: 20 },
  cpQ: { fontFamily: fonts.serif, fontSize: 17, lineHeight: 26 },
  cpBtn: { height: 44, borderRadius: 99, alignItems: 'center', justifyContent: 'center' },
  cpBtnText: { fontFamily: fonts.semibold, fontSize: 14.5 },
  cpLink: { textAlign: 'center', fontFamily: fonts.medium, fontSize: 13, paddingVertical: 6 },
  choice: { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 12, borderRadius: 12, borderWidth: 1 },
  kbd: { width: 26, height: 26, borderRadius: 7, borderWidth: 1, textAlign: 'center', lineHeight: 24, fontFamily: fonts.monoBold, fontSize: 12 },
  input: { height: 48, borderRadius: 12, borderWidth: 1, paddingHorizontal: 14, fontSize: 15, fontFamily: fonts.regular },
  fb: { padding: 12, borderRadius: 12 },
});
