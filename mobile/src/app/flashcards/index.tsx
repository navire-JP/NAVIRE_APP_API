import React, { useState } from 'react';
import { Alert, FlatList, Pressable, RefreshControl, StyleSheet, Text, View } from 'react-native';
import { Image } from 'expo-image';
import { router, useLocalSearchParams } from 'expo-router';
import { Header, Screen } from '@/components/Screen';
import { Icon } from '@/components/Icon';
import { Button, Empty, ErrorState, IconButton, Skeleton } from '@/components/ui';
import { DeckForm } from '@/components/flash/Forms';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useApi } from '@/lib/useApi';
import type { Deck } from '@/lib/types';
import { colors, fonts } from '@/theme';

/** Flashcards : tes decks (GET /flash/decks), en créer, en supprimer. */
export default function Decks() {
  const { user } = useAuth();
  const { file } = useLocalSearchParams<{ file?: string }>();
  const decks = useApi(() => (user ? api<{ items: Deck[] }>('/flash/decks') : Promise.resolve({ items: [] as Deck[] })), [user?.id]);
  const [form, setForm] = useState<Deck | 'new' | null>(null);

  if (!user) {
    return (
      <Screen>
        <Header title="Flashcards" />
        <Empty icon="layers" title="Connecte-toi" text="Tes decks sont liés à ton compte NAVIRE."
          action={<Button title="Se connecter" small onPress={() => router.push('/connexion')} />} />
      </Screen>
    );
  }

  const open = (d: Deck) => router.push({ pathname: '/flashcards/[id]', params: { id: String(d.id), ...(file ? { file } : {}) } });
  const menu = (d: Deck) => Alert.alert(d.title, undefined, [
    { text: 'Modifier', onPress: () => setForm(d) },
    {
      text: 'Supprimer', style: 'destructive', onPress: () => Alert.alert('Supprimer ce deck ?', `${d.cards_count} carte${d.cards_count > 1 ? 's' : ''} seront supprimées.`, [
        { text: 'Annuler', style: 'cancel' },
        { text: 'Supprimer', style: 'destructive', onPress: () => api(`/flash/decks/${d.id}`, { method: 'DELETE' }).then(decks.refresh).catch((e) => Alert.alert('Erreur', e.message)) },
      ]),
    },
    { text: 'Annuler', style: 'cancel' },
  ]);

  return (
    <Screen>
      <Header title="Flashcards" sub={file ? 'Choisis le deck où ranger les cartes' : 'Tes notions en cinq minutes'}
        right={<IconButton name="plus" onPress={() => setForm('new')} />} />
      <FlatList
        data={decks.data?.items ?? []}
        keyExtractor={(d) => String(d.id)}
        contentContainerStyle={{ paddingHorizontal: 20, paddingBottom: 40, gap: 10 }}
        refreshControl={<RefreshControl refreshing={decks.refreshing} onRefresh={decks.refresh} tintColor={colors.blue} />}
        ListHeaderComponent={
          <View style={st.hero}>
            <Image source={require('../../../assets/files-diamant.png')} style={{ width: 58, height: 58 }} contentFit="contain" />
            <View style={{ flex: 1 }}>
              <Text style={st.heroT}>Réviser</Text>
              <Text style={st.heroS}>Une question, tu retournes, tu dis si tu savais. Crée tes cartes ou génère-les depuis un PDF.</Text>
            </View>
          </View>
        }
        renderItem={({ item: d }) => (
          <Pressable onPress={() => open(d)} onLongPress={() => menu(d)} style={({ pressed }) => [st.deck, pressed && { transform: [{ scale: 0.985 }], backgroundColor: colors.panel2 }]}>
            <View style={st.stack}>
              <View style={[st.stackCard, { transform: [{ rotate: '-8deg' }], opacity: 0.4 }]} />
              <View style={[st.stackCard, { transform: [{ rotate: '4deg' }], opacity: 0.7 }]} />
              <View style={[st.stackCard, { alignItems: 'center', justifyContent: 'center' }]}><Text style={st.stackN}>{d.cards_count}</Text></View>
            </View>
            <View style={{ flex: 1 }}>
              <Text style={st.deckT} numberOfLines={1}>{d.title}</Text>
              <Text style={st.deckS} numberOfLines={1}>{d.cards_count} carte{d.cards_count > 1 ? 's' : ''}{d.description ? ` · ${d.description}` : ''}</Text>
            </View>
            <Pressable hitSlop={10} onPress={() => menu(d)}><Icon name="list" size={16} color={colors.text3} /></Pressable>
          </Pressable>
        )}
        ListEmptyComponent={decks.loading ? <View style={{ gap: 10 }}>{[0, 1, 2].map((i) => <Skeleton key={i} h={76} r={18} />)}</View>
          : decks.error ? <View style={{ height: 220 }}><ErrorState message={decks.error} onRetry={decks.reload} /></View>
          : <Empty icon="layers" title="Aucun deck" text="Crée ton premier deck pour commencer à réviser." action={<Button title="Nouveau deck" small icon="plus" onPress={() => setForm('new')} />} />}
      />
      <DeckForm visible={!!form} deck={form && form !== 'new' ? form : null} onClose={() => setForm(null)}
        onSaved={(d) => { setForm(null); decks.refresh(); if (d && form === 'new') open(d); }} />
    </Screen>
  );
}

const st = StyleSheet.create({
  hero: { flexDirection: 'row', alignItems: 'center', gap: 14, padding: 16, borderRadius: 20, backgroundColor: colors.panel, marginBottom: 6 },
  heroT: { fontFamily: fonts.semibold, fontSize: 16, color: colors.text },
  heroS: { fontFamily: fonts.regular, fontSize: 12.5, lineHeight: 18, color: colors.text3, marginTop: 4 },
  deck: { flexDirection: 'row', alignItems: 'center', gap: 16, padding: 16, borderRadius: 18, backgroundColor: colors.panel },
  stack: { width: 40, height: 48 },
  stackCard: { position: 'absolute', inset: 0, borderRadius: 8, backgroundColor: '#1b2238', borderWidth: 1, borderColor: colors.line2 },
  stackN: { fontFamily: fonts.bold, fontSize: 14, color: colors.blueHi },
  deckT: { fontFamily: fonts.semibold, fontSize: 15, color: colors.text },
  deckS: { fontFamily: fonts.regular, fontSize: 12, color: colors.text3, marginTop: 2 },
});
