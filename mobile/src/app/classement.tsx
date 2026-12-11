import React, { useState } from 'react';
import { FlatList, RefreshControl, StyleSheet, Text, View } from 'react-native';
import { Image } from 'expo-image';
import { LinearGradient } from 'expo-linear-gradient';
import { router } from 'expo-router';
import { Screen } from '@/components/Screen';
import { Avatar, Chips, ErrorState, IconButton, Skeleton, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { tierColor, tierLabel } from '@/lib/format';
import { useApi } from '@/lib/useApi';
import type { Classement, ClassementItem } from '@/lib/types';
import { colors, fonts } from '@/theme';

type Periode = 'general' | '30j' | '7j';
/** Visiteur : podium + 10 élèves (GUEST de classement.html). */
const GUEST = 13;

/** Classement : GET /leaderboard/classement (Général / 30 jours / 7 jours, Tous / Ma fac). */
export default function ClassementScreen() {
  const { user } = useAuth();
  const [periode, setPeriode] = useState<Periode>('general');
  const [fac, setFac] = useState<'tous' | 'fac'>('tous');
  const res = useApi(
    () => api<Classement>('/leaderboard/classement', {
      query: { periode, limit: user ? 100 : GUEST, fac: fac === 'fac' && user?.university ? user.university : undefined },
    }),
    [periode, fac, user?.id],
  );
  const items = res.data?.items ?? [];
  const podium = items.slice(0, 3);
  const rest = items.slice(3);
  const me = res.data?.me;
  const metric = (p: ClassementItem) => (periode === 'general' ? `${p.elo}` : `+${p.score ?? 0}`);

  return (
    <Screen>
      <View style={st.bar}>
        <IconButton name="back" onPress={() => router.back()} />
        <T v="h3">Classement</T>
        <View style={{ width: 38 }} />
      </View>
      <FlatList
        data={res.loading ? [] : rest}
        keyExtractor={(it) => String(it.id)}
        refreshControl={<RefreshControl refreshing={res.refreshing} onRefresh={res.refresh} tintColor={colors.blue} />}
        contentContainerStyle={{ paddingBottom: 40 }}
        renderItem={({ item }) => <Line p={item} metric={metric(item)} />}
        ListHeaderComponent={
          <View>
            <Chips
              items={[{ key: 'general', label: 'Général' }, { key: '30j', label: '30 jours' }, { key: '7j', label: '7 jours' }]}
              value={periode} onChange={(k) => setPeriode(k as Periode)}
            />
            {user?.university ? (
              <Chips items={[{ key: 'tous', label: 'Tous' }, { key: 'fac', label: 'Ma fac' }]} value={fac} onChange={(k) => setFac(k as 'tous' | 'fac')} style={{ marginTop: 8 }} />
            ) : null}
            {me && !items.some((i) => i.is_current_user) && (
              <View style={{ paddingHorizontal: 20, marginTop: 16 }}>
                <T v="label" style={{ marginBottom: 8 }}>Ta place</T>
                <Line p={me} metric={metric(me)} boxed />
              </View>
            )}
            {res.loading ? (
              <View style={{ flexDirection: 'row', gap: 10, padding: 20 }}>{[0, 1, 2].map((i) => <Skeleton key={i} h={170} r={16} style={{ flex: 1 }} />)}</View>
            ) : res.error ? (
              <View style={{ height: 300 }}><ErrorState message={res.error} onRetry={res.reload} /></View>
            ) : (
              <View style={st.podium}>
                {[podium[1], podium[0], podium[2]].map((p, i) => p ? <Podium key={p.id} p={p} big={i === 1} metric={metric(p)} /> : <View key={i} style={{ flex: 1 }} />)}
              </View>
            )}
            {!!res.data && <T v="caption" style={{ paddingHorizontal: 20, marginBottom: 8 }}>{res.data.total_joueurs} joueurs classés</T>}
          </View>
        }
        ListFooterComponent={!user && items.length ? (
          <T v="small" style={{ textAlign: 'center', padding: 24 }}>Connecte-toi pour voir tout le classement et ta place.</T>
        ) : undefined}
      />
    </Screen>
  );
}

function Podium({ p, big, metric }: { p: ClassementItem; big?: boolean; metric: string }) {
  const tc = tierColor(p.tier);
  return (
    <View style={[st.pod, big && { marginTop: 0, borderColor: colors.blueLine }, !big && { marginTop: 26 }]}>
      <View style={st.podBanner}>
        {p.banner_url ? <Image source={{ uri: p.banner_url }} style={StyleSheet.absoluteFill} contentFit="cover" /> : (
          <LinearGradient colors={[big ? '#2A3F7A' : '#1A2244', colors.bgRaised]} style={StyleSheet.absoluteFill} />
        )}
      </View>
      <View style={{ alignItems: 'center', marginTop: -26, paddingHorizontal: 6, paddingBottom: 12 }}>
        <View style={{ padding: 3, borderRadius: 40, backgroundColor: colors.bgRaised }}>
          <Avatar uri={p.avatar_url} name={p.username} size={big ? 58 : 48} />
        </View>
        <Text style={[st.podRank, big && { color: colors.yellow }]}>#{p.rank}</Text>
        <Text style={st.podName} numberOfLines={1}>{p.username}</Text>
        <Text style={[st.podElo, { color: tc }]}>{metric} elo</Text>
      </View>
    </View>
  );
}

function Line({ p, metric, boxed }: { p: ClassementItem; metric: string; boxed?: boolean }) {
  return (
    <View style={[st.line, p.is_current_user && { backgroundColor: colors.blueSoft }, boxed && st.boxed]}>
      <Text style={st.lineRank}>{p.rank}</Text>
      <Avatar uri={p.avatar_url} name={p.username} size={38} />
      <View style={{ flex: 1, minWidth: 0 }}>
        <Text style={st.lineName} numberOfLines={1}>{p.username}{p.is_current_user ? ' (toi)' : ''}</Text>
        <T v="caption" numberOfLines={1}>{[tierLabel(p.tier), p.study_level, p.university].filter(Boolean).join(' · ')}</T>
      </View>
      <View style={{ alignItems: 'flex-end' }}>
        <Text style={st.lineElo}>{metric}</Text>
        {p.gain_7j > 0 && <Text style={st.gain}>+{p.gain_7j} /7j</Text>}
      </View>
    </View>
  );
}

const st = StyleSheet.create({
  bar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: 16, paddingVertical: 8 },
  podium: { flexDirection: 'row', gap: 10, paddingHorizontal: 20, paddingTop: 20, paddingBottom: 18, alignItems: 'flex-start' },
  pod: { flex: 1, borderRadius: 16, overflow: 'hidden', backgroundColor: colors.panel, borderWidth: 1, borderColor: colors.line },
  podBanner: { height: 56 },
  podRank: { fontFamily: fonts.monoBold, fontSize: 12, color: colors.text3, marginTop: 8 },
  podName: { fontFamily: fonts.semibold, fontSize: 13, color: colors.text, marginTop: 2 },
  podElo: { fontFamily: fonts.mono, fontSize: 11, marginTop: 3 },
  line: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 20, paddingVertical: 10 },
  boxed: { paddingHorizontal: 12, borderRadius: 14, borderWidth: 1, borderColor: colors.blueLine },
  lineRank: { width: 26, fontFamily: fonts.monoBold, fontSize: 12, color: colors.text3, textAlign: 'center' },
  lineName: { fontFamily: fonts.semibold, fontSize: 14, color: colors.text },
  lineElo: { fontFamily: fonts.bold, fontSize: 15, color: colors.text },
  gain: { fontFamily: fonts.mono, fontSize: 10.5, color: colors.green, marginTop: 1 },
});
