import React, { useEffect, useState } from 'react';
import { ActivityIndicator, Alert, KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { Image } from 'expo-image';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Icon } from '@/components/Icon';
import { Button, Skeleton } from '@/components/ui';
import { api } from '@/lib/api';
import { pickAndUploadPdf } from '@/lib/files';
import type { Deck, FilesPage, FlashCard } from '@/lib/types';
import { colors, fonts } from '@/theme';

function Sheet({ visible, title, onClose, children }: { visible: boolean; title: string; onClose: () => void; children: React.ReactNode }) {
  const insets = useSafeAreaInsets();
  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <Pressable style={st.scrim} onPress={onClose} />
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={st.kav} pointerEvents="box-none">
        <View style={[st.sheet, { paddingBottom: insets.bottom + 16 }]}>
          <View style={st.grab} />
          <View style={st.head}>
            <Text style={st.title}>{title}</Text>
            <Pressable onPress={onClose} style={st.x} hitSlop={8}><Icon name="close" size={12} color={colors.text2} strokeWidth={2.4} /></Pressable>
          </View>
          <ScrollView keyboardShouldPersistTaps="handled" style={{ maxHeight: 560 }}>{children}</ScrollView>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const Label = ({ children }: { children: React.ReactNode }) => <Text style={st.lbl}>{children}</Text>;

export function DeckForm({ visible, deck, onClose, onSaved }: { visible: boolean; deck: Deck | null; onClose: () => void; onSaved: (d: Deck | null) => void }) {
  const [title, setTitle] = useState('');
  const [desc, setDesc] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (visible) { setTitle(deck?.title ?? ''); setDesc(deck?.description ?? ''); } }, [visible, deck]);
  const save = async () => {
    if (title.trim().length < 2) return Alert.alert('Titre trop court', 'Deux caractères au moins.');
    setBusy(true);
    try {
      if (deck) { await api(`/flash/decks/${deck.id}`, { method: 'PATCH', body: { title: title.trim(), description: desc.trim() } }); onSaved(null); }
      else onSaved(await api<Deck>('/flash/decks', { method: 'POST', body: { title: title.trim(), description: desc.trim() } }));
    } catch (e: any) {
      Alert.alert('Erreur', e?.message);
    } finally { setBusy(false); }
  };
  return (
    <Sheet visible={visible} title={deck ? 'Modifier le deck' : 'Nouveau deck'} onClose={onClose}>
      <Label>Titre</Label>
      <TextInput value={title} onChangeText={setTitle} placeholder="Droit des obligations" placeholderTextColor={colors.text4} style={st.input} maxLength={120} autoFocus />
      <Label>Description</Label>
      <TextInput value={desc} onChangeText={setDesc} placeholder="Description…" placeholderTextColor={colors.text4} style={[st.input, st.multi]} multiline maxLength={2000} />
      <Button title={deck ? 'Enregistrer' : 'Créer'} loading={busy} onPress={save} style={{ marginTop: 20 }} />
    </Sheet>
  );
}

export function CardForm({ visible, deckId, card, onClose, onSaved }: { visible: boolean; deckId: number; card: FlashCard | null; onClose: () => void; onSaved: () => void }) {
  const [front, setFront] = useState('');
  const [back, setBack] = useState('');
  const [tags, setTags] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (visible) { setFront(card?.front ?? ''); setBack(card?.back ?? ''); setTags(card?.tags ?? ''); } }, [visible, card]);
  const save = async (more = false) => {
    if (!front.trim() || !back.trim()) return Alert.alert('Carte incomplète', 'Écris la question et la réponse.');
    setBusy(true);
    try {
      const body = { front: front.trim(), back: back.trim(), tags: tags.trim() };
      if (card) await api(`/flash/decks/${deckId}/cards/${card.id}`, { method: 'PATCH', body });
      else await api(`/flash/decks/${deckId}/cards`, { method: 'POST', body });
      if (more) { setFront(''); setBack(''); onSaved(); } else onSaved();
      if (!more) onClose();
    } catch (e: any) {
      Alert.alert('Erreur', e?.message);
    } finally { setBusy(false); }
  };
  const remove = () => card && Alert.alert('Supprimer cette carte ?', undefined, [
    { text: 'Annuler', style: 'cancel' },
    { text: 'Supprimer', style: 'destructive', onPress: () => api(`/flash/decks/${deckId}/cards/${card.id}`, { method: 'DELETE' }).then(() => { onSaved(); onClose(); }).catch((e) => Alert.alert('Erreur', e.message)) },
  ]);
  return (
    <Sheet visible={visible} title={card ? 'Modifier la carte' : 'Nouvelle carte'} onClose={onClose}>
      <Label>Question</Label>
      <TextInput value={front} onChangeText={setFront} placeholder="Question…" placeholderTextColor={colors.text4} style={[st.input, st.multi]} multiline autoFocus={!card} />
      <Label>Réponse</Label>
      <TextInput value={back} onChangeText={setBack} placeholder="Réponse…" placeholderTextColor={colors.text4} style={[st.input, st.multi, { minHeight: 110 }]} multiline />
      <Label>Mots-clés</Label>
      <TextInput value={tags} onChangeText={setTags} placeholder="contrat, 1103" placeholderTextColor={colors.text4} style={st.input} maxLength={255} />
      <View style={{ flexDirection: 'row', gap: 10, marginTop: 20 }}>
        {card ? <Button title="Supprimer" variant="ghost" icon="trash" onPress={remove} style={{ flex: 1 }} />
          : <Button title="Ajouter et continuer" variant="ghost" onPress={() => save(true)} style={{ flex: 1 }} />}
        <Button title={card ? 'Enregistrer' : 'Créer'} loading={busy} onPress={() => save(false)} style={{ flex: 1 }} />
      </View>
    </Sheet>
  );
}

export function GenerateForm({ visible, deck, initialFile, onClose, onDone }: { visible: boolean; deck: Deck | null; initialFile?: number; onClose: () => void; onDone: (n: number) => void }) {
  const [files, setFiles] = useState<FilesPage | null>(null);
  const [file, setFile] = useState<number | undefined>(initialFile);
  const [pages, setPages] = useState('');
  const [count, setCount] = useState('15');
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const load = () => api<FilesPage>('/files').then((f) => { setFiles(f); setFile((x) => x ?? f.items[0]?.id); }).catch(() => setFiles({ items: [], quota: { used: 0, limit: null } }));
  useEffect(() => { if (visible) { setFile(initialFile); load(); } }, [visible, initialFile]);
  const go = async () => {
    if (!deck || !file) return;
    setBusy(true);
    try {
      const r = await api<{ cards_created: number }>(`/flash/decks/${deck.id}/generate-from-pdf`, {
        method: 'POST', body: { file_id: file, pages: pages.trim(), count: Math.max(5, Math.min(30, Number(count) || 15)) }, timeoutMs: 150000,
      });
      onDone(r.cards_created);
    } catch (e: any) {
      Alert.alert('Génération impossible', e?.status === 403 ? 'La génération par IA est réservée aux abonnés NAVIRE.' : e?.message);
    } finally { setBusy(false); }
  };
  const upload = async () => {
    setUploading(true);
    try { if (await pickAndUploadPdf()) load(); } catch (e: any) { Alert.alert('Envoi impossible', e?.message); } finally { setUploading(false); }
  };
  return (
    <Sheet visible={visible} title="Générer depuis un PDF" onClose={busy ? () => {} : onClose}>
      <Text style={st.sub}>NAVIRE AI lit les pages choisies et écrit les cartes dans « {deck?.title} ».</Text>
      <Label>PDF</Label>
      {!files ? <Skeleton h={48} r={12} /> : (
        <View style={{ gap: 6 }}>
          {files.items.map((f) => (
            <Pressable key={f.id} onPress={() => setFile(f.id)} style={[st.file, f.id === file && st.fileOn]}>
              <Image source={require('../../../assets/files-cristal.png')} style={{ width: 22, height: 22 }} contentFit="contain" />
              <Text style={st.fileName} numberOfLines={1}>{f.filename_original}</Text>
              {f.id === file && <Icon name="check" size={14} color={colors.blue} strokeWidth={2.6} />}
            </Pressable>
          ))}
          <Pressable onPress={upload} style={st.file}>
            {uploading ? <ActivityIndicator size="small" color={colors.blue} /> : <Icon name="plus" size={16} color={colors.blue} />}
            <Text style={[st.fileName, { color: colors.blue }]}>Déposer un PDF</Text>
          </Pressable>
        </View>
      )}
      <View style={{ flexDirection: 'row', gap: 10 }}>
        <View style={{ flex: 1 }}>
          <Label>Pages</Label>
          <TextInput value={pages} onChangeText={setPages} placeholder="1-5, ou vide" placeholderTextColor={colors.text4} style={st.input} keyboardType="numbers-and-punctuation" />
        </View>
        <View style={{ width: 110 }}>
          <Label>Cartes</Label>
          <TextInput value={count} onChangeText={setCount} placeholder="15" placeholderTextColor={colors.text4} style={st.input} keyboardType="number-pad" maxLength={2} />
        </View>
      </View>
      <Button title={busy ? 'Génération en cours…' : 'Générer les cartes'} icon="sparkle" loading={busy} disabled={!file} onPress={go} style={{ marginTop: 20 }} />
      {busy && <Text style={[st.sub, { textAlign: 'center', marginTop: 10 }]}>Ça prend jusqu'à une minute.</Text>}
    </Sheet>
  );
}

const st = StyleSheet.create({
  scrim: { ...StyleSheet.absoluteFill, backgroundColor: 'rgba(5,7,13,0.6)' },
  kav: { flex: 1, justifyContent: 'flex-end' },
  sheet: { paddingHorizontal: 18, paddingTop: 8, borderTopLeftRadius: 26, borderTopRightRadius: 26, backgroundColor: '#0d1120', borderWidth: 1, borderColor: 'rgba(255,255,255,0.06)' },
  grab: { alignSelf: 'center', width: 38, height: 4, borderRadius: 2, backgroundColor: 'rgba(255,255,255,0.18)', marginBottom: 12 },
  head: { flexDirection: 'row', alignItems: 'center', marginBottom: 4 },
  title: { flex: 1, fontFamily: fonts.bold, fontSize: 16, color: '#fff' },
  x: { width: 28, height: 28, borderRadius: 9, backgroundColor: colors.panel2, alignItems: 'center', justifyContent: 'center' },
  sub: { fontFamily: fonts.regular, fontSize: 12.5, lineHeight: 18, color: colors.text3 },
  lbl: { marginTop: 14, marginBottom: 7, fontFamily: fonts.monoBold, fontSize: 9.5, letterSpacing: 1.2, textTransform: 'uppercase', color: colors.text4 },
  input: { minHeight: 46, paddingHorizontal: 14, paddingVertical: 12, borderRadius: 14, backgroundColor: colors.panel2, fontFamily: fonts.regular, fontSize: 14.5, color: colors.text },
  multi: { minHeight: 76, textAlignVertical: 'top' },
  file: { flexDirection: 'row', alignItems: 'center', gap: 10, height: 46, paddingHorizontal: 12, borderRadius: 12, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.panel },
  fileOn: { borderColor: colors.blueLine, backgroundColor: colors.blueSoft },
  fileName: { flex: 1, fontFamily: fonts.medium, fontSize: 13, color: colors.text },
});
