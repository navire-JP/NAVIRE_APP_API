import React, { useMemo, useState } from 'react';
import { FlatList, RefreshControl, StyleSheet, TextInput, View } from 'react-native';
import { Screen } from '@/components/Screen';
import { LibCard } from '@/components/cards';
import { Icon } from '@/components/Icon';
import { Chips, Empty, ErrorState, Skeleton, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useApi } from '@/lib/useApi';
import type { LibItem } from '@/lib/types';
import { TAB_BAR_SPACE, colors, fonts, libKindLabel } from '@/theme';

type Vue = 'tout' | 'favoris' | 'perso' | string;
const NIVEAUX = ['L1', 'L2', 'L3', 'M1', 'M2'];

/** NAVIRE Lib : bibliothèque (GET /lib/catalogue), filtres par format et niveau, recherche. */
export default function Lib() {
  const { user } = useAuth();
  const cat = useApi(() => api<{ items: LibItem[] }>('/lib/catalogue'), [user?.id]);
  const [vue, setVue] = useState<Vue>('tout');
  const [niveau, setNiveau] = useState<string>('tous');
  const [q, setQ] = useState('');

  const all = cat.data?.items ?? [];

  const vues = useMemo(() => {
    const kinds = Array.from(new Set(all.filter((i) => !i.perso).map((i) => i.kind)));
    const out: { key: Vue; label: string; count?: number }[] = [{ key: 'tout', label: 'Toute la bibliothèque' }];
    if (all.some((i) => i.favori)) out.push({ key: 'favoris', label: 'Favoris', count: all.filter((i) => i.favori).length });
    for (const k of kinds) out.push({ key: k, label: libKindLabel[k] ?? k, count: all.filter((i) => i.kind === k && !i.perso).length });
    if (all.some((i) => i.perso)) out.push({ key: 'perso', label: 'Mes fichiers', count: all.filter((i) => i.perso).length });
    return out;
  }, [all]);

  const items = useMemo(() => {
    const words = q.trim().toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').split(/\s+/).filter(Boolean);
    return all.filter((i) => {
      if (vue === 'favoris' && !i.favori) return false;
      if (vue === 'perso' && !i.perso) return false;
      if (vue !== 'tout' && vue !== 'favoris' && vue !== 'perso' && (i.kind !== vue || i.perso)) return false;
      if (niveau !== 'tous' && i.niveau !== niveau) return false;
      if (words.length) {
        const hay = `${i.titre} ${i.sous_titre} ${i.matiere} ${i.description}`.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
        if (!words.every((w) => hay.includes(w))) return false;
      }
      return true;
    });
  }, [all, vue, niveau, q]);

  const niveaux = [{ key: 'tous', label: 'Tous niveaux' }, ...NIVEAUX.filter((n) => all.some((i) => i.niveau === n)).map((n) => ({ key: n, label: n }))];

  return (
    <Screen>
      <FlatList
        data={cat.loading ? [] : items}
        keyExtractor={(it) => String(it.id)}
        renderItem={({ item }) => <View style={{ paddingHorizontal: 20, marginBottom: 12 }}><LibCard item={item} /></View>}
        refreshControl={<RefreshControl refreshing={cat.refreshing} onRefresh={cat.refresh} tintColor={colors.blue} />}
        contentContainerStyle={{ paddingBottom: TAB_BAR_SPACE }}
        showsVerticalScrollIndicator={false}
        keyboardDismissMode="on-drag"
        ListHeaderComponent={
          <View style={{ paddingBottom: 14 }}>
            <View style={{ paddingHorizontal: 20, paddingTop: 14 }}>
              <T v="label" style={{ color: colors.blue }}>NAVIRE Lib</T>
              <T v="title" style={{ marginTop: 4 }}>Bibliothèque</T>
              <T v="small" style={{ marginTop: 4 }}>Cours, fiches d'arrêt et méthodes, à jour et pensés pour réviser.</T>
              <View style={s.search}>
                <Icon name="search" size={17} color={colors.text4} />
                <TextInput
                  value={q}
                  onChangeText={setQ}
                  placeholder="Rechercher un cours, une notion…"
                  placeholderTextColor={colors.text4}
                  selectionColor={colors.blue}
                  style={s.searchInput}
                  returnKeyType="search"
                  clearButtonMode="while-editing"
                />
              </View>
            </View>
            <Chips items={vues} value={vue} onChange={setVue} style={{ marginTop: 14 }} />
            {niveaux.length > 2 && <Chips items={niveaux} value={niveau} onChange={setNiveau} style={{ marginTop: 8 }} />}
          </View>
        }
        ListEmptyComponent={
          cat.loading ? (
            <View style={{ paddingHorizontal: 20, gap: 12 }}>{[0, 1, 2].map((i) => <Skeleton key={i} h={172} r={16} />)}</View>
          ) : cat.error ? (
            <View style={{ height: 300 }}><ErrorState message={cat.error} onRetry={cat.reload} /></View>
          ) : (
            <Empty icon="book" title="Aucun document" text={q ? 'Essaie avec d\'autres mots.' : 'Rien dans cette catégorie pour l\'instant.'} />
          )
        }
      />
    </Screen>
  );
}

const s = StyleSheet.create({
  search: { flexDirection: 'row', alignItems: 'center', gap: 10, height: 46, borderRadius: 14, paddingHorizontal: 14, marginTop: 16, backgroundColor: colors.panel2 },
  searchInput: { flex: 1, height: '100%', color: colors.text, fontFamily: fonts.regular, fontSize: 14.5 },
});
