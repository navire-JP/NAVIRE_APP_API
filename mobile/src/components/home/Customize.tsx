import React, { useEffect, useMemo, useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import * as Haptics from 'expo-haptics';
import { Icon } from '@/components/Icon';
import { Skeleton } from '@/components/ui';
import { api } from '@/lib/api';
import type { LibItem } from '@/lib/types';
import { colors, fonts, libKindLabel } from '@/theme';
import {
  FAV_MAX, W_DEFAULT, W_MAX, WIDGETS, cellsOf, cellsUsed, cleanSlots, slotKeys, slotLabel, type Fav, type Slot, type WidgetKey,
} from './catalog';
import { WIcon } from './HomeGrid';

const ORDER: WidgetKey[] = [
  'profil', 'classement', 'agenda', 'agenda_min', 'prepa', 'actu', 'article', 'cours', 'favori', 'fichiers', 'series', 'qcm',
  'flashcards', 'ai', 'posts', 'discord', 'notes', 'parrainage', 'ambassadeur', 'linkedin', 'fichiers_xl', 'fil_xl', 'classement_xl',
];

/** Fenêtre « Personnaliser » : l'ordre, retirer, ajouter, fusionner deux encarts, rétablir. */
export function CustomizeSheet({ visible, value, onClose, onSave }: {
  visible: boolean; value: Slot[]; onClose: () => void; onSave: (v: Slot[]) => void;
}) {
  const insets = useSafeAreaInsets();
  const [draft, setDraft] = useState<Slot[]>(value);
  useEffect(() => { if (visible) setDraft(value); }, [visible, value]);
  const used = cellsUsed(draft);
  const present = new Set(draft.flatMap(slotKeys));

  const move = (i: number, dir: -1 | 1) => {
    const j = i + dir;
    if (j < 0 || j >= draft.length) return;
    const n = draft.slice();
    [n[i], n[j]] = [n[j], n[i]];
    Haptics.selectionAsync().catch(() => {});
    setDraft(n);
  };
  const remove = (i: number) => setDraft(draft.filter((_, x) => x !== i));
  const split = (i: number) => {
    const s = draft[i];
    if (!Array.isArray(s)) return;
    const n = draft.slice();
    n.splice(i, 1, s[0], s[1]);
    setDraft(cleanSlots(n));
  };
  // Fusionne une case simple avec la suivante (carrousel)
  const merge = (i: number) => {
    const a = draft[i], b = draft[i + 1];
    if (!b || Array.isArray(a) || Array.isArray(b) || WIDGETS[a].tall || WIDGETS[b].tall) return;
    const n = draft.slice();
    n.splice(i, 2, [a, b]);
    setDraft(n);
  };
  const add = (k: WidgetKey) => {
    if (used + cellsOf(k) > W_MAX) return;
    Haptics.selectionAsync().catch(() => {});
    setDraft(cleanSlots([...draft, k]));
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <Pressable style={st.scrim} onPress={onClose} />
      <View style={[st.sheet, { paddingBottom: insets.bottom + 14 }]}>
        <View style={st.grab} />
        <View style={st.head}>
          <Text style={st.title}>Personnaliser l'accueil</Text>
          <Pressable onPress={onClose} style={st.x} hitSlop={8}><Icon name="close" size={12} color={colors.text2} strokeWidth={2.4} /></Pressable>
        </View>
        <Text style={st.sub}>Choisis tes encarts : six cases au plus, un encart haut en compte deux. Fusionne deux encarts pour qu'ils défilent dans une case.</Text>

        <ScrollView style={{ maxHeight: 520 }} contentContainerStyle={{ paddingBottom: 6 }} showsVerticalScrollIndicator={false}>
          <Text style={st.mlbl}>Tes encarts · {used}/{W_MAX} cases</Text>
          <View style={{ gap: 6 }}>
            {draft.map((s, i) => {
              const k = slotKeys(s)[0];
              const canMerge = !Array.isArray(s) && i + 1 < draft.length && !Array.isArray(draft[i + 1]) && !WIDGETS[s].tall && !WIDGETS[draft[i + 1] as WidgetKey].tall;
              return (
                <View key={slotKeys(s).join('+')} style={st.orow}>
                  <WIcon k={k} size={22} />
                  <View style={{ flex: 1 }}>
                    <Text style={st.oname} numberOfLines={1}>{slotLabel(s)}</Text>
                    {(Array.isArray(s) || WIDGETS[k].tall) && <Text style={st.ometa}>{Array.isArray(s) ? 'Carrousel' : 'Encart haut · 2 cases'}</Text>}
                  </View>
                  {Array.isArray(s)
                    ? <Pressable onPress={() => split(i)} style={st.mx} hitSlop={4}><Icon name="shuffle" size={12} color={colors.text2} /></Pressable>
                    : canMerge ? <Pressable onPress={() => merge(i)} style={st.mx} hitSlop={4}><Icon name="layers" size={12} color={colors.text2} /></Pressable> : null}
                  <Pressable onPress={() => move(i, -1)} disabled={i === 0} style={[st.mx, i === 0 && { opacity: 0.3 }]} hitSlop={4}><Icon name="up" size={13} color={colors.text2} strokeWidth={2.4} /></Pressable>
                  <Pressable onPress={() => move(i, 1)} disabled={i === draft.length - 1} style={[st.mx, i === draft.length - 1 && { opacity: 0.3 }]} hitSlop={4}><Icon name="down" size={13} color={colors.text2} strokeWidth={2.4} /></Pressable>
                  <Pressable onPress={() => remove(i)} style={st.mx} hitSlop={4}><Icon name="close" size={11} color={colors.text2} strokeWidth={2.4} /></Pressable>
                </View>
              );
            })}
            {!draft.length && <Text style={st.sub}>Aucun encart : ajoute-en ci-dessous.</Text>}
          </View>

          <Text style={st.mlbl}>Ajouter</Text>
          {used >= W_MAX && <Text style={[st.sub, { marginBottom: 8 }]}>Les six cases sont prises : retire un encart pour en ajouter un autre.</Text>}
          <View style={st.ogrid}>
            {ORDER.filter((k) => !present.has(k)).map((k) => {
              const full = used + cellsOf(k) > W_MAX;
              return (
                <Pressable key={k} onPress={() => add(k)} disabled={full} style={[st.oadd, full && { opacity: 0.35 }]}>
                  <WIcon k={k} size={20} />
                  <Text style={st.oaddTxt} numberOfLines={1}>{WIDGETS[k].label}{WIDGETS[k].tall ? ' (haut)' : ''}</Text>
                  <Icon name="plus" size={12} color={colors.blue} strokeWidth={2.4} />
                </Pressable>
              );
            })}
          </View>
        </ScrollView>

        <View style={st.foot}>
          <Pressable onPress={() => setDraft(cleanSlots(W_DEFAULT))} style={[st.btn, st.ghost, { marginRight: 'auto' }]}>
            <Icon name="refresh" size={12} color="#fff" strokeWidth={2.2} /><Text style={[st.btnTxt, { color: '#fff' }]}>Rétablir</Text>
          </Pressable>
          <Pressable onPress={onClose} style={[st.btn, st.ghost]}><Text style={[st.btnTxt, { color: '#fff' }]}>Annuler</Text></Pressable>
          <Pressable onPress={() => onSave(draft)} style={st.btn}><Text style={st.btnTxt}>Enregistrer</Text></Pressable>
        </View>
      </View>
    </Modal>
  );
}

/** Choisir jusqu'à trois cours favoris de la Lib (encart « Cours favoris »). */
export function FavPicker({ visible, value, onClose, onSave }: {
  visible: boolean; value: Fav[]; onClose: () => void; onSave: (v: Fav[]) => void;
}) {
  const insets = useSafeAreaInsets();
  const [items, setItems] = useState<LibItem[] | null>(null);
  const [q, setQ] = useState('');
  const [sel, setSel] = useState<Fav[]>(value);
  useEffect(() => {
    if (!visible) return;
    setSel(value);
    api<{ items: LibItem[] }>('/lib/catalogue').then((d) => setItems(d.items)).catch(() => setItems([]));
  }, [visible, value]);
  const list = useMemo(() => {
    const n = q.trim().toLowerCase();
    return (items ?? []).filter((x) => !n || `${x.titre} ${x.matiere} ${x.niveau}`.toLowerCase().includes(n)).slice(0, 60);
  }, [items, q]);
  const toggle = (x: LibItem) => {
    const has = sel.some((f) => f.id === x.id);
    if (has) setSel(sel.filter((f) => f.id !== x.id));
    else if (sel.length < FAV_MAX) setSel([...sel, { id: x.id, titre: x.titre, kind: x.kind, matiere: x.matiere, niveau: x.niveau, minutes: x.minutes }]);
  };
  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <Pressable style={st.scrim} onPress={onClose} />
      <View style={[st.sheet, { paddingBottom: insets.bottom + 14 }]}>
        <View style={st.grab} />
        <View style={st.head}>
          <Text style={st.title}>Cours favoris · {sel.length}/{FAV_MAX}</Text>
          <Pressable onPress={onClose} style={st.x} hitSlop={8}><Icon name="close" size={12} color={colors.text2} strokeWidth={2.4} /></Pressable>
        </View>
        <View style={st.search}>
          <Icon name="search" size={15} color={colors.text3} />
          <TextInput value={q} onChangeText={setQ} placeholder="Chercher un cours" placeholderTextColor={colors.text4} style={st.searchInput} />
        </View>
        <ScrollView style={{ maxHeight: 440 }} contentContainerStyle={{ gap: 6, paddingBottom: 6 }}>
          {!items ? [0, 1, 2, 3].map((i) => <Skeleton key={i} h={46} r={12} />) : list.map((x) => {
            const on = sel.some((f) => f.id === x.id);
            return (
              <Pressable key={x.id} onPress={() => toggle(x)} style={[st.orow, on && { backgroundColor: colors.blueSoft }]}>
                <View style={{ flex: 1, paddingLeft: 8 }}>
                  <Text style={st.oname} numberOfLines={1}>{x.titre}</Text>
                  <Text style={st.ometa} numberOfLines={1}>{[libKindLabel[x.kind] || 'Cours', x.matiere, x.niveau].filter(Boolean).join(' · ')}</Text>
                </View>
                <View style={[st.check, on && { backgroundColor: colors.blue, borderColor: colors.blue }]}>{on && <Icon name="check" size={12} color={colors.ink} strokeWidth={3} />}</View>
              </Pressable>
            );
          })}
        </ScrollView>
        <View style={st.foot}>
          <Pressable onPress={onClose} style={[st.btn, st.ghost]}><Text style={[st.btnTxt, { color: '#fff' }]}>Annuler</Text></Pressable>
          <Pressable onPress={() => onSave(sel)} style={st.btn}><Text style={st.btnTxt}>Enregistrer</Text></Pressable>
        </View>
      </View>
    </Modal>
  );
}

const st = StyleSheet.create({
  scrim: { ...StyleSheet.absoluteFill, backgroundColor: 'rgba(5,7,13,0.6)' },
  sheet: { position: 'absolute', left: 0, right: 0, bottom: 0, paddingHorizontal: 18, paddingTop: 8, borderTopLeftRadius: 26, borderTopRightRadius: 26, backgroundColor: '#0d1120', borderWidth: 1, borderColor: 'rgba(255,255,255,0.06)' },
  grab: { alignSelf: 'center', width: 38, height: 4, borderRadius: 2, backgroundColor: 'rgba(255,255,255,0.18)', marginBottom: 12 },
  head: { flexDirection: 'row', alignItems: 'center', marginBottom: 6 },
  title: { flex: 1, fontFamily: fonts.bold, fontSize: 16, color: '#fff', letterSpacing: -0.2 },
  x: { width: 28, height: 28, borderRadius: 9, backgroundColor: colors.panel2, alignItems: 'center', justifyContent: 'center' },
  sub: { fontFamily: fonts.regular, fontSize: 12, lineHeight: 18, color: colors.text3, marginBottom: 4 },
  mlbl: { marginTop: 14, marginBottom: 8, fontFamily: fonts.monoBold, fontSize: 9.5, letterSpacing: 1.2, textTransform: 'uppercase', color: colors.text4 },
  orow: { flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 46, paddingHorizontal: 8, paddingVertical: 6, borderRadius: 12, backgroundColor: 'rgba(255,255,255,0.05)' },
  oname: { fontFamily: fonts.semibold, fontSize: 13, color: '#fff' },
  ometa: { fontFamily: fonts.regular, fontSize: 10.5, color: colors.text4, marginTop: 1 },
  mx: { width: 28, height: 28, borderRadius: 9, backgroundColor: colors.panel2, alignItems: 'center', justifyContent: 'center' },
  ogrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  oadd: { width: '48.8%', flexDirection: 'row', alignItems: 'center', gap: 8, height: 42, paddingHorizontal: 10, borderRadius: 12, borderWidth: 1, borderColor: 'rgba(255,255,255,0.08)' },
  oaddTxt: { flex: 1, fontFamily: fonts.medium, fontSize: 12, color: colors.text2 },
  foot: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 14 },
  btn: { flexDirection: 'row', alignItems: 'center', gap: 6, height: 36, paddingHorizontal: 16, borderRadius: 99, backgroundColor: '#fff' },
  ghost: { backgroundColor: colors.panel2 },
  btnTxt: { fontFamily: fonts.bold, fontSize: 12.5, color: colors.ink },
  search: { flexDirection: 'row', alignItems: 'center', gap: 8, height: 40, paddingHorizontal: 12, borderRadius: 12, backgroundColor: colors.panel2, marginVertical: 10 },
  searchInput: { flex: 1, fontFamily: fonts.regular, fontSize: 14, color: '#fff', paddingVertical: 0 },
  check: { width: 22, height: 22, borderRadius: 11, borderWidth: 1.5, borderColor: colors.line2, alignItems: 'center', justifyContent: 'center' },
});
