import React, { useCallback, useEffect, useState } from 'react';
import { FlatList, Linking, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Image } from 'expo-image';
import { router } from 'expo-router';
import * as WebBrowser from 'expo-web-browser';
import { Screen } from '@/components/Screen';
import { TopBar } from '@/components/TopBar';
import { ActuRow, FeedRow, LibCard } from '@/components/cards';
import { Icon } from '@/components/Icon';
import { Avatar, Button, Card, Empty, ErrorState, Glow, ProgressBar, SectionTitle, Skeleton, T, Tabs, Tag } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { LINKS } from '@/lib/config';
import { eventDate, greeting, tierColor, tierLabel } from '@/lib/format';
import { useApi } from '@/lib/useApi';
import type { ActusPage, CalItem, Classement, Dashboard, FeedItem, FeedPage, LibItem } from '@/lib/types';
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
  const [tab, setTab] = useState<FeedTab>('tout');
  const [items, setItems] = useState<FeedItem[]>([]);
  const [hasMore, setHasMore] = useState(true);
  const [loadingFeed, setLoadingFeed] = useState(false);
  const [feedError, setFeedError] = useState<string | null>(null);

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

  const onRefresh = () => { dash.refresh(); loadFeed(true); };

  const header = (
    <View>
      <TopBar elo={dash.data?.user.elo} rank={dash.data?.user.rank} />
      {dash.loading && !dash.data ? <DashSkeleton /> : dash.error && !dash.data ? (
        <View style={{ height: 260 }}><ErrorState message={dash.error} onRetry={dash.reload} /></View>
      ) : dash.data ? <DashboardBlocks d={dash.data} /> : null}
      <View style={{ marginTop: 26, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.line2 }}>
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
        showsVerticalScrollIndicator={false}
      />
    </Screen>
  );
}

function DashboardBlocks({ d }: { d: Dashboard }) {
  const u = d.user;
  const next = d.calendrier.filter((c) => !c.annule && new Date(c.date).getTime() > Date.now() - 2 * 3600e3).slice(0, 3);
  const tc = tierColor(u.tier);

  return (
    <View>
      <View style={{ paddingHorizontal: 20, marginTop: 8 }}>
        <T v="display">{greeting()}, {u.username}</T>
        <T v="small" style={{ marginTop: 4 }}>{[u.study_level, u.university].filter(Boolean).join(' · ') || 'Bienvenue sur NAVIRE'}</T>
      </View>

      {/* Profil : rang, Elo, palier */}
      <View style={{ paddingHorizontal: 20, marginTop: 18 }}>
        <Card onPress={() => router.push('/classement')} padded={false}>
          {u.banner_url ? (
            <Image source={{ uri: u.banner_url }} style={StyleSheet.absoluteFill} contentFit="cover" />
          ) : null}
          {u.banner_url ? <View style={[StyleSheet.absoluteFill, { backgroundColor: 'rgba(10,10,18,0.72)' }]} /> : null}
          <View style={{ padding: 16 }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
              <Avatar uri={u.avatar_url} name={u.username} size={46} ring />
              <View style={{ flex: 1 }}>
                <Text style={[st.tier, { color: tc }]}>{tierLabel(u.tier)}</Text>
                <Text style={st.elo}>{u.elo} <Text style={st.eloUnit}>elo</Text></Text>
              </View>
              <View style={{ alignItems: 'flex-end' }}>
                <Text style={st.rank}>#{u.rank}</Text>
                <T v="label">rang</T>
              </View>
            </View>
            <ProgressBar value={u.progress} style={{ marginTop: 16 }} />
            <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: 8 }}>
              <T v="caption">{u.next_tier ? `${Math.max(0, (u.next_tier_min ?? 0) - u.elo)} elo avant ${tierLabel(u.next_tier)}` : 'Palier maximal atteint'}</T>
              {u.streak > 0 && (
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}>
                  <Icon name="flame" size={13} color={colors.orange} />
                  <T v="caption" style={{ color: colors.orange }}>{u.streak} j</T>
                </View>
              )}
            </View>
          </View>
        </Card>
      </View>

      {/* Annonces de la console */}
      {d.annonces.length > 0 && (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12, paddingHorizontal: 20, marginTop: 14 }} snapToInterval={292} decelerationRate="fast">
          {d.annonces.map((a) => (
            <Card key={a.id} padded={false} glow={false} style={{ width: 280, height: 150 }} onPress={a.bouton_url ? () => WebBrowser.openBrowserAsync(a.bouton_url!) : undefined}>
              {a.image_url && <Image source={{ uri: a.image_url }} style={StyleSheet.absoluteFill} contentFit="cover" />}
              <View style={[StyleSheet.absoluteFill, { backgroundColor: 'rgba(10,10,18,0.45)' }]} />
              <View style={{ flex: 1, justifyContent: 'flex-end', padding: 14 }}>
                <Text style={st.annTitle} numberOfLines={2}>{a.titre}</Text>
                {!!a.sous_titre && <T v="small" numberOfLines={1} style={{ color: colors.text2 }}>{a.sous_titre}</T>}
                {!!a.bouton_label && <Text style={st.annBtn}>{a.bouton_label} →</Text>}
              </View>
            </Card>
          ))}
        </ScrollView>
      )}

      {/* Agenda / Prép'AdJuris */}
      <SectionTitle title={d.prepa.inscrit ? "Prép'AdJuris · prochainement" : 'Agenda'} />
      <View style={{ paddingHorizontal: 20 }}>
        {next.length ? (
          <Card glow={false} padded={false}>
            {next.map((c, i) => <AgendaRow key={c.id} c={c} last={i === next.length - 1} />)}
          </Card>
        ) : d.prepa.inscrit ? (
          <Card><T v="small">Aucune séance prévue dans les prochains jours.</T></Card>
        ) : (
          <Card onPress={() => WebBrowser.openBrowserAsync(LINKS.subscribe)}>
            <View style={{ flexDirection: 'row', gap: 14, alignItems: 'center' }}>
              <Image source={require('../../../assets/certification.png')} style={{ width: 44, height: 44 }} contentFit="contain" />
              <View style={{ flex: 1 }}>
                <T v="h3">Prép'AdJuris</T>
                <T v="small" style={{ marginTop: 2 }}>Cours hebdo avec des chargés de TD, copies corrigées, Lib+ et Discord.</T>
              </View>
              <Icon name="chevron" color={colors.text3} />
            </View>
          </Card>
        )}
      </View>

      {/* Dernières publications */}
      <SectionTitle title="À la une" />
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12, paddingHorizontal: 20 }}>
        {d.actu && (
          <Tile tint={colors.orange} label={d.actu.today ? "Actu du jour" : 'Dernière actu'} title={d.actu.title}
            icon={require('../../../assets/home-veilles.png')} onPress={() => router.push(`/actus/${d.actu!.id}`)} />
        )}
        {d.article && (
          <Tile tint={colors.violet} label="Dernier article" title={d.article.title}
            icon={require('../../../assets/NAVIRE_Articles_icon.png')} onPress={() => router.push(`/actus/${d.article!.id}`)} />
        )}
        {d.cours && (
          <Tile tint={colors.blue} label="Dernier cours" title={d.cours.titre}
            icon={require('../../../assets/home-cours.png')} onPress={() => router.push(`/lib/${d.cours!.id}`)} />
        )}
        <Tile tint={colors.green} label={`Mes fichiers · ${d.fichiers.total}`} title={d.fichiers.items[0]?.name ?? 'Ajoute tes PDF depuis le site'}
          icon={require('../../../assets/home-fichiers.png')} onPress={() => WebBrowser.openBrowserAsync(LINKS.fichiers)} />
      </ScrollView>
    </View>
  );
}

function AgendaRow({ c, last }: { c: CalItem; last: boolean }) {
  const color = c.type === 'cours' ? colors.blue : c.type === 'devoir' ? colors.yellow : colors.violet;
  const label = c.type === 'cours' ? 'Cours' : c.type === 'devoir' ? 'Devoir' : 'Événement';
  const live = c.type === 'cours' && Math.abs(new Date(c.date).getTime() - Date.now()) < 20 * 60e3;
  return (
    <Pressable
      disabled={!c.lien}
      onPress={() => c.lien && Linking.openURL(c.lien)}
      style={[{ flexDirection: 'row', gap: 12, padding: 14, alignItems: 'center' }, !last && { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.line2 }]}
    >
      <View style={{ width: 3, alignSelf: 'stretch', borderRadius: 2, backgroundColor: color }} />
      <View style={{ flex: 1 }}>
        <Text style={{ fontFamily: fonts.semibold, fontSize: 14, color: colors.text }} numberOfLines={1}>{c.titre}</Text>
        <T v="caption" numberOfLines={1} style={{ marginTop: 2 }}>{eventDate(c.date)}{c.duree_minutes ? ` · ${c.duree_minutes} min` : ''}</T>
      </View>
      {live ? <Tag label="En direct" tone={colors.red} /> : <Tag label={label} tone={color} />}
    </Pressable>
  );
}

function Tile({ tint, label, title, icon, onPress }: { tint: string; label: string; title: string; icon: number; onPress: () => void }) {
  return (
    <Card onPress={onPress} glow={false} style={{ width: 168, height: 168 }}>
      <View style={{ position: 'absolute', top: -40, right: -40, width: 120, height: 120, borderRadius: 60, backgroundColor: tint, opacity: 0.12 }} />
      <Image source={icon} style={{ width: 36, height: 36 }} contentFit="contain" />
      <View style={{ flex: 1 }} />
      <Text style={{ fontFamily: fonts.monoBold, fontSize: 10, color: tint, letterSpacing: 0.5, textTransform: 'uppercase' }}>{label}</Text>
      <Text style={{ fontFamily: fonts.semibold, fontSize: 14, lineHeight: 19, color: colors.text, marginTop: 4 }} numberOfLines={3}>{title}</Text>
    </Card>
  );
}

function DashSkeleton() {
  return (
    <View style={{ paddingHorizontal: 20, gap: 12, marginTop: 8 }}>
      <Skeleton h={32} w="70%" />
      <Skeleton h={14} w="45%" />
      <Skeleton h={130} r={16} style={{ marginTop: 10 }} />
      <Skeleton h={90} r={16} style={{ marginTop: 18 }} />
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
  tier: { fontFamily: fonts.monoBold, fontSize: 10.5, letterSpacing: 0.8, textTransform: 'uppercase' },
  elo: { fontFamily: fonts.black, fontSize: 26, color: colors.text, letterSpacing: -0.6, marginTop: 2 },
  eloUnit: { fontFamily: fonts.medium, fontSize: 13, color: colors.text3 },
  rank: { fontFamily: fonts.black, fontSize: 22, color: colors.text },
  annTitle: { fontFamily: fonts.bold, fontSize: 16, lineHeight: 21, color: colors.text },
  annBtn: { fontFamily: fonts.semibold, fontSize: 12.5, color: colors.blueHi, marginTop: 6 },
});
