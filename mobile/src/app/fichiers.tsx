import React, { useState } from 'react';
import { Alert, FlatList, Pressable, RefreshControl, StyleSheet, Text, View } from 'react-native';
import { Image } from 'expo-image';
import { router } from 'expo-router';
import { Header, Screen } from '@/components/Screen';
import { Icon } from '@/components/Icon';
import { Button, Empty, ErrorState, Skeleton } from '@/components/ui';
import { api } from '@/lib/api';
import { fmtSize, pickAndUploadPdf } from '@/lib/files';
import { timeAgo } from '@/lib/format';
import { useApi } from '@/lib/useApi';
import type { FilesPage, UserFile } from '@/lib/types';
import { colors, fonts } from '@/theme';

/** Mes fichiers : les PDF déposés (GET /files), point de départ des QCM et des flashcards. */
export default function Fichiers() {
  const files = useApi(() => api<FilesPage>('/files'));
  const [uploading, setUploading] = useState(false);
  const q = files.data?.quota;
  const full = !!q?.limit && q.used >= q.limit;

  const upload = async () => {
    setUploading(true);
    try {
      if (await pickAndUploadPdf()) files.refresh();
    } catch (e: any) {
      Alert.alert('Envoi impossible', e?.message || 'Réessaie.');
    } finally {
      setUploading(false);
    }
  };

  const actions = (f: UserFile) => {
    Alert.alert(f.filename_original, undefined, [
      { text: 'Lancer un QCM', onPress: () => router.push({ pathname: '/qcm', params: { file: String(f.id) } }) },
      { text: 'Créer des flashcards', onPress: () => router.push({ pathname: '/flashcards', params: { file: String(f.id) } }) },
      {
        text: 'Supprimer', style: 'destructive', onPress: () => Alert.alert('Supprimer ce fichier ?', f.filename_original, [
          { text: 'Annuler', style: 'cancel' },
          { text: 'Supprimer', style: 'destructive', onPress: () => api(`/files/${f.id}`, { method: 'DELETE' }).then(files.refresh).catch((e) => Alert.alert('Erreur', e.message)) },
        ]),
      },
      { text: 'Annuler', style: 'cancel' },
    ]);
  };

  return (
    <Screen>
      <Header title="Mes fichiers" sub={q ? `${q.used}${q.limit ? ` / ${q.limit}` : ''} fichier${q.used > 1 ? 's' : ''}` : undefined} />
      <FlatList
        data={files.data?.items ?? []}
        keyExtractor={(f) => String(f.id)}
        contentContainerStyle={{ paddingHorizontal: 20, paddingBottom: 40, gap: 8 }}
        refreshControl={<RefreshControl refreshing={files.refreshing} onRefresh={files.refresh} tintColor={colors.blue} />}
        ListHeaderComponent={
          <View style={st.hero}>
            <Image source={require('../../assets/files-cristal.png')} style={{ width: 52, height: 52 }} contentFit="contain" />
            <View style={{ flex: 1 }}>
              <Text style={st.heroT}>Tes PDF te suivent partout</Text>
              <Text style={st.heroS}>Dépose un cours, puis lance un QCM ou génère des flashcards dessus.</Text>
            </View>
          </View>
        }
        ListHeaderComponentStyle={{ marginBottom: 6 }}
        renderItem={({ item: f }) => (
          <Pressable onPress={() => actions(f)} style={({ pressed }) => [st.row, pressed && { backgroundColor: colors.panel2 }]}>
            <Image source={require('../../assets/files-cristal.png')} style={{ width: 30, height: 30 }} contentFit="contain" />
            <View style={{ flex: 1 }}>
              <Text style={st.name} numberOfLines={1}>{f.filename_original}</Text>
              <Text style={st.meta} numberOfLines={1}>
                {[fmtSize(f.size_bytes), timeAgo(f.created_at), f.expires_at ? `expire ${new Date(f.expires_at).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })}` : ''].filter(Boolean).join(' · ')}
              </Text>
            </View>
            <Icon name="list" size={16} color={colors.text3} />
          </Pressable>
        )}
        ListEmptyComponent={files.loading ? (
          <View style={{ gap: 8 }}>{[0, 1, 2].map((i) => <Skeleton key={i} h={62} r={14} />)}</View>
        ) : files.error ? (
          <View style={{ height: 220 }}><ErrorState message={files.error} onRetry={files.reload} /></View>
        ) : <Empty icon="file" title="Aucun fichier" text="Dépose ton premier PDF pour t'entraîner dessus." />}
        ListFooterComponent={
          <View style={{ marginTop: 14 }}>
            <Button title={full ? 'Quota de fichiers atteint' : 'Déposer un PDF'} icon="plus" loading={uploading} disabled={full} onPress={upload} />
          </View>
        }
      />
    </Screen>
  );
}

const st = StyleSheet.create({
  hero: { flexDirection: 'row', alignItems: 'center', gap: 14, padding: 16, borderRadius: 20, backgroundColor: colors.panel },
  heroT: { fontFamily: fonts.semibold, fontSize: 15, color: colors.text },
  heroS: { fontFamily: fonts.regular, fontSize: 12.5, lineHeight: 18, color: colors.text3, marginTop: 3 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 14, borderRadius: 14, backgroundColor: colors.panel },
  name: { fontFamily: fonts.semibold, fontSize: 14, color: colors.text },
  meta: { fontFamily: fonts.regular, fontSize: 11.5, color: colors.text3, marginTop: 2 },
});
