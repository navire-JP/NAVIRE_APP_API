import React, { useCallback, useEffect, useRef, useState } from 'react';
import { FlatList, RefreshControl, StyleSheet, TextInput, View } from 'react-native';
import * as WebBrowser from 'expo-web-browser';
import { Screen } from '@/components/Screen';
import { ActuRow } from '@/components/cards';
import { Icon } from '@/components/Icon';
import { Button, Card, Chips, Empty, ErrorState, Skeleton, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { LINKS } from '@/lib/config';
import { useApi } from '@/lib/useApi';
import type { Actu, ActusPage, Rubrique } from '@/lib/types';
import { TAB_BAR_SPACE, colors, fonts } from '@/theme';

type Filtre = 'all' | 'actu' | 'article' | 'unread' | 'saved';
const PAGE = 15;
/** Visiteur : les 8 premières actus, puis l'encart de création de compte (GUEST_SIZE de veille.html). */
const GUEST_SIZE = 8;

/** Veille juridique : GET /veille/actus (rubrique, recherche, actus / articles, non lues, à relire). */
export default function Actus() {
  const { user } = useAuth();
  const rub = useApi(() => api<{ rubriques: Rubrique[]; total: number }>('/veille/rubriques', { auth: false }));
  const [category, setCategory] = useState('all');
  const [filtre, setFiltre] = useState<Filtre>('all');
  const [q, setQ] = useState('');
  const [query, setQuery] = useState('');
  const [items, setItems] = useState<Actu[]>([]);
  const [total, setTotal] = useState(0);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const reqId = useRef(0);

  const load = useCallback(async (reset: boolean, mode: 'load' | 'refresh' = 'load') => {
    const my = ++reqId.current;
    if (mode === 'refresh') setRefreshing(true); else setLoading(true);
    try {
      const page = await api<ActusPage>('/veille/actus', {
        query: {
          limit: user ? PAGE : GUEST_SIZE,
          offset: reset ? 0 : items.length,
          category: category === 'all' ? undefined : category,
          q: query || undefined,
          kind: filtre === 'actu' || filtre === 'article' ? filtre : undefined,
          status: filtre === 'unread' || filtre === 'saved' ? filtre : undefined,
        },
      });
      if (my !== reqId.current) return;
      setItems((prev) => (reset ? page.items : [...prev, ...page.items]));
      setTotal(page.total);
      setHasMore(user ? page.has_more : false);
      setError(null);
    } catch (e: any) {
      if (my === reqId.current) setError(e?.message);
    } finally {
      if (my === reqId.current) { setLoading(false); setRefreshing(false); }
    }
  }, [category, filtre, query, items.length, user]);

  useEffect(() => { load(true); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [category, filtre, query, user?.id]);

  const rubriques = [
    { key: 'all', label: 'Toutes', count: rub.data?.total },
    ...(rub.data?.rubriques ?? []).map((r) => ({ key: r.key, label: r.label, count: r.count })),
  ];
  const filtres: { key: Filtre; label: string }[] = [
    { key: 'all', label: 'Tout' },
    { key: 'actu', label: 'Actus' },
    { key: 'article', label: 'Articles' },
    ...(user ? [{ key: 'unread' as Filtre, label: 'Non lues' }, { key: 'saved' as Filtre, label: 'À relire' }] : []),
  ];

  return (
    <Screen>
      <FlatList
        data={items}
        keyExtractor={(it) => String(it.id)}
        renderItem={({ item }) => <ActuRow item={item} />}
        onEndReachedThreshold={0.5}
        onEndReached={() => { if (hasMore && !loading && items.length) load(false); }}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { rub.refresh(); load(true, 'refresh'); }} tintColor={colors.blue} />}
        contentContainerStyle={{ paddingBottom: TAB_BAR_SPACE }}
        keyboardDismissMode="on-drag"
        showsVerticalScrollIndicator={false}
        ListHeaderComponent={
          <View style={{ paddingBottom: 6, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.line2 }}>
            <View style={{ paddingHorizontal: 20, paddingTop: 14 }}>
              <T v="label" style={{ color: colors.orange }}>Actus</T>
              <T v="title" style={{ marginTop: 4 }}>Veille juridique</T>
              <T v="small" style={{ marginTop: 4 }}>L'essentiel de l'actualité du droit, et les articles des doctorants NAVIRE.</T>
              <View style={s.search}>
                <Icon name="search" size={17} color={colors.text4} />
                <TextInput
                  value={q}
                  onChangeText={setQ}
                  onSubmitEditing={() => setQuery(q.trim())}
                  onBlur={() => setQuery(q.trim())}
                  placeholder="Arrêt, article, notion…"
                  placeholderTextColor={colors.text4}
                  selectionColor={colors.blue}
                  returnKeyType="search"
                  clearButtonMode="while-editing"
                  style={s.searchInput}
                />
              </View>
            </View>
            <Chips items={rubriques} value={category} onChange={setCategory} style={{ marginTop: 14 }} />
            <Chips items={filtres} value={filtre} onChange={setFiltre} style={{ marginTop: 8, marginBottom: 10 }} />
          </View>
        }
        ListEmptyComponent={
          loading ? (
            <View style={{ padding: 20, gap: 28 }}>{[0, 1, 2, 3].map((i) => <View key={i} style={{ gap: 10 }}><Skeleton h={14} w="50%" /><Skeleton h={18} /><Skeleton h={12} w="80%" /></View>)}</View>
          ) : error ? (
            <View style={{ height: 280 }}><ErrorState message={error} onRetry={() => load(true)} /></View>
          ) : (
            <Empty icon="news" title={filtre === 'saved' ? 'Rien à relire' : 'Aucune actu'} text={query ? "Aucun résultat pour cette recherche." : filtre === 'saved' ? 'Enregistre une actu pour la retrouver ici.' : undefined} />
          )
        }
        ListFooterComponent={
          !user && items.length > 0 && total > items.length ? (
            <View style={{ padding: 20 }}>
              <Card>
                <T v="h3">Encore {total - items.length} actus à découvrir</T>
                <T v="small" style={{ marginTop: 4 }}>Crée ton compte gratuit pour lire toute la veille, garder des actus à relire et gagner de l'elo en lisant.</T>
                <View style={{ flexDirection: 'row', gap: 10, marginTop: 14 }}>
                  <Button small title="Créer mon compte" onPress={() => WebBrowser.openBrowserAsync(LINKS.register)} />
                </View>
              </Card>
            </View>
          ) : items.length && loading ? <View style={{ padding: 20 }}><Skeleton h={70} r={14} /></View> : undefined
        }
      />
    </Screen>
  );
}

const s = StyleSheet.create({
  search: { flexDirection: 'row', alignItems: 'center', gap: 10, height: 46, borderRadius: 14, paddingHorizontal: 14, marginTop: 16, backgroundColor: colors.panel2 },
  searchInput: { flex: 1, height: '100%', color: colors.text, fontFamily: fonts.regular, fontSize: 14.5 },
});
