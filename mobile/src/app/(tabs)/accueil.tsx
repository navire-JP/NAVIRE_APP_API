import React, { useCallback, useEffect, useState } from 'react';
import { FlatList, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View, useWindowDimensions } from 'react-native';
import { router } from 'expo-router';
import * as WebBrowser from 'expo-web-browser';
import { Screen } from '@/components/Screen';
import { TopBar } from '@/components/TopBar';
import { ActuRow, FeedRow, LibCard } from '@/components/cards';
import { Icon } from '@/components/Icon';
import { Avatar, Button, Card, Empty, ErrorState, Glow, SectionTitle, Skeleton, T, Tabs } from '@/components/ui';
import { HomeGrid, useExtra } from '@/components/home/HomeGrid';
import { CustomizeSheet, FavPicker } from '@/components/home/Customize';
import { loadWidgets, saveFavs, saveWidgets, type Slot } from '@/components/home/catalog';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { LINKS } from '@/lib/config';
import { greeting, tierColor } from '@/lib/format';
import { useApi } from '@/lib/useApi';
import type { ActusPage, Classement, Dashboard, FeedItem, FeedPage, LibItem } from '@/lib/types';
import { TAB_BAR_SPACE, colors, fonts } from '@/theme';

type FeedTab = 'tout' | 'post' | 'actu' | 'article' | 'cours';
const FEED_TABS: { key: FeedTab; label: string }[] = [
  { key: 'tout', label: 'Pour toi' },
  { key: 'post', label: 'Posts' },
  { key: 'actu', label: 'Veille' },
  { key: 'article', label: 'Articles' },
  { key: 'cours', label: 'Cours' },
];
const PAGE = 10;

export default function Accueil() {
  const { user } = useAuth();
  return user ? <AccueilMembre /> : <AccueilVisiteur />;
}

/* ================================================================ Membre */

function AccueilMembre() {
  const dash = useApi(() => api<Dashboard>('/home/dashboard'));
  const [slots, setSlots] = useState<Slot[] | null>(null);
  const [custom, setCustom] = useState(false);
  const [favOpen, setFavOpen] = useState(false);
  const [extra, reloadExtra] = useExtra(slots ?? [], dash.data);
  const [tab, setTab] = useState<FeedTab>('tout');
  const [items, setItems] = useState<FeedItem[]>([]);
  const [hasMore, setHasMore] = useState(true);
  const [loadingFeed, setLoadingFeed] = useState(false);
  const [feedError, setFeedError] = useState<string | null>(null);

  useEffect(() => { loadWidgets().then(setSlots); }, []);

  const loadFeed = useCallback(async (reset: boolean, t: FeedTab = tab) => {
    setLoadingFeed(true);
    try {
      const offset = reset ? 0 : items.length;
      const page = await api<FeedPage>('/home/feed', { query: { offset, limit: PAGE, type: t === 'tout' ? undefined : t } });
      setItems((prev) => (reset ? page.items : [...prev, ...page.items]));
      setHasMore(page.has_more);
      setFeedError(null);
    } catch (e: any) {
      setFeedError(e?.message);
    } finally {
      setLoadingFeed(false);
    }
  }, [items.length, tab]);

  useEffect(() => { loadFeed(true, tab); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [tab]);

  const onRefresh = () => { dash.refresh(); reloadExtra(); loadFeed(true); };
  const u = dash.data?.user;

  const header = (
    <View>
      <TopBar elo={u?.elo} rank={u?.rank} />
      <View style={st.hello}>
        <Text style={st.helloSmall}>{new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })}</Text>
        <Text style={st.helloH}>{greeting()}{u ? <>, <Text style={st.helloB}>{u.username}</Text></> : null}</Text>
      </View>
      {(dash.loading && !dash.data) || !slots ? <GridSkeleton /> : dash.error && !dash.data ? (
        <View style={{ height: 260 }}><ErrorState message={dash.error} onRetry={dash.reload} /></View>
      ) : dash.data ? (
        <HomeGrid d={dash.data} slots={slots} extra={extra} onPickFav={() => setFavOpen(true)} onCustomize={() => setCustom(true)} />
      ) : null}
      <View style={{ alignItems: 'center', marginTop: 14 }}>
        <Pressable onPress={() => setCustom(true)} style={({ pressed }) => [st.custom, pressed && { backgroundColor: colors.panel2 }]}>
          <Icon name="settings" size={14} color={colors.text3} />
          <Text style={st.customTxt}>Personnaliser</Text>
        </Pressable>
      </View>
      <View style={{ marginTop: 18, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.line2 }}>
        <Tabs items={FEED_TABS} value={tab} onChange={(k) => { setItems([]); setHasMore(true); setTab(k); }} />
      </View>
    </View>
  );

  return (
    <Screen>
      <FlatList
        data={items}
        keyExtractor={(it) => `${it.type}-${it.id}`}
        renderItem={({ item }) => <FeedRow item={item} />}
        ListHeaderComponent={header}
        onEndReachedThreshold={0.6}
        onEndReached={() => { if (hasMore && !loadingFeed && items.length) loadFeed(false); }}
        refreshControl={<RefreshControl refreshing={dash.refreshing} onRefresh={onRefresh} tintColor={colors.blue} />}
        ListEmptyComponent={loadingFeed ? <FeedSkeleton /> : feedError ? (
          <View style={{ height: 220 }}><ErrorState message={feedError} onRetry={() => loadFeed(true)} /></View>
        ) : <Empty title="Rien pour l'instant" text="Le fil se remplit avec les posts, la veille et les nouveaux cours." />}
        ListFooterComponent={items.length && loadingFeed ? <View style={{ padding: 20 }}><Skeleton h={80} r={14} /></View> : undefined}
        contentContainerStyle={{ paddingBottom: TAB_BAR_SPACE }}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      />
      {slots && (
        <CustomizeSheet visible={custom} value={slots} onClose={() => setCustom(false)}
          onSave={async (v) => { setSlots(await saveWidgets(v)); setCustom(false); }} />
      )}
      <FavPicker visible={favOpen} value={extra.favs ?? []} onClose={() => setFavOpen(false)}
        onSave={async (v) => { await saveFavs(v); setFavOpen(false); reloadExtra(); }} />
    </Screen>
  );
}

function GridSkeleton() {
  const { width } = useWindowDimensions();
  const W = Math.min(width, 520) - 40;
  const c = (W - 10) / 2;
  return (
    <View style={{ width: W, alignSelf: 'center', flexDirection: 'row', flexWrap: 'wrap', gap: 10 }}>
      <Skeleton h={c * 2 + 10} w={c} r={20} />
      <View style={{ gap: 10 }}><Skeleton h={c} w={c} r={20} /><Skeleton h={c} w={c} r={20} /></View>
      {[0, 1, 2, 3].map((i) => <Skeleton key={i} h={c} w={c} r={20} />)}
    </View>
  );
}

function FeedSkeleton() {
  return (
    <View style={{ padding: 20, gap: 26 }}>
      {[0, 1, 2].map((i) => (
        <View key={i} style={{ gap: 10 }}>
          <View style={{ flexDirection: 'row', gap: 10, alignItems: 'center' }}><Skeleton h={34} w={34} r={17} /><Skeleton h={12} w="40%" /></View>
          <Skeleton h={18} w="90%" />
          <Skeleton h={12} />
          <Skeleton h={12} w="75%" />
        </View>
      ))}
    </View>
  );
}

/* ================================================================ Visiteur */

function AccueilVisiteur() {
  const actus = useApi(() => api<ActusPage>('/veille/actus', { query: { limit: 4 } }));
  const lib = useApi(() => api<{ items: LibItem[] }>('/lib/catalogue'));
  const top = useApi(() => api<Classement>('/leaderboard/classement', { query: { limit: 3 } }));
  const refreshing = actus.refreshing || lib.refreshing;

  return (
    <Screen>
      <ScrollView
        contentContainerStyle={{ paddingBottom: TAB_BAR_SPACE }}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { actus.refresh(); lib.refresh(); top.refresh(); }} tintColor={colors.blue} />}
        showsVerticalScrollIndicator={false}
      >
        <TopBar />
        <View style={{ paddingHorizontal: 20, marginTop: 8 }}>
          <T v="display">Le droit, à ton rythme.</T>
          <T v="body" style={{ marginTop: 8 }}>Cours, veille juridique et NAVIRE AI, pensés pour les étudiants en droit.</T>
        </View>

        <View style={{ paddingHorizontal: 20, marginTop: 20 }}>
          <Card>
            <Glow size={260} opacity={0.3} />
            <T v="h2">Crée ton compte gratuit</T>
            <T v="small" style={{ marginTop: 6 }}>Lis les cours en entier, garde ta veille, pose tes questions à NAVIRE AI et grimpe au classement.</T>
            <View style={{ flexDirection: 'row', gap: 10, marginTop: 16 }}>
              <Button title="Commencer" small onPress={() => WebBrowser.openBrowserAsync(LINKS.register)} />
              <Button title="Se connecter" small variant="ghost" onPress={() => router.push('/connexion')} />
            </View>
          </Card>
        </View>

        <SectionTitle title="NAVIRE Lib" action="Tout voir" onAction={() => router.navigate('/lib')} />
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12, paddingHorizontal: 20 }}>
          {lib.loading ? [0, 1].map((i) => <Skeleton key={i} h={150} w={250} r={16} />) :
            (lib.data?.items ?? []).filter((i) => i.kind === 'cours').slice(0, 6).map((it) => <LibCard key={it.id} item={it} compact />)}
        </ScrollView>

        <SectionTitle title="Veille juridique" action="Tout voir" onAction={() => router.navigate('/actus')} />
        <View style={{ borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.line2 }}>
          {actus.loading ? <FeedSkeleton /> : (actus.data?.items ?? []).map((a) => <ActuRow key={a.id} item={a} />)}
        </View>

        <SectionTitle title="Classement" action="Voir" onAction={() => router.push('/classement')} />
        <View style={{ flexDirection: 'row', gap: 10, paddingHorizontal: 20 }}>
          {(top.data?.items ?? []).map((p) => (
            <Card key={p.id} glow={false} style={{ flex: 1, alignItems: 'center' }} onPress={() => router.push('/classement')}>
              <Text style={{ fontFamily: fonts.monoBold, color: colors.text3, fontSize: 11 }}>#{p.rank}</Text>
              <View style={{ marginVertical: 8 }}><Avatar uri={p.avatar_url} name={p.username} size={44} ring={p.rank === 1} /></View>
              <Text style={{ fontFamily: fonts.semibold, color: colors.text, fontSize: 12.5 }} numberOfLines={1}>{p.username}</Text>
              <Text style={{ fontFamily: fonts.mono, color: tierColor(p.tier), fontSize: 11, marginTop: 2 }}>{p.elo} elo</Text>
            </Card>
          ))}
        </View>
      </ScrollView>
    </Screen>
  );
}

const st = StyleSheet.create({
  hello: { width: '100%', maxWidth: 520, alignSelf: 'center', paddingHorizontal: 20, marginTop: 6, marginBottom: 16 },
  helloSmall: { fontFamily: fonts.monoBold, fontSize: 9.5, letterSpacing: 1.3, textTransform: 'uppercase', color: colors.text4 },
  helloH: { marginTop: 6, fontFamily: fonts.light, fontSize: 26, letterSpacing: -0.8, lineHeight: 31, color: colors.text2 },
  helloB: { fontFamily: fonts.semibold, color: '#fff' },
  custom: { flexDirection: 'row', alignItems: 'center', gap: 7, height: 32, paddingHorizontal: 14, borderRadius: 99 },
  customTxt: { fontFamily: fonts.medium, fontSize: 12, color: colors.text3 },
});
