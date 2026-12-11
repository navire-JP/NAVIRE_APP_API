import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Image } from 'expo-image';
import { router } from 'expo-router';
import { colors, fonts, libKindLabel, rubriqueColor } from '@/theme';
import { timeAgo } from '@/lib/format';
import type { Actu, FeedItem, LibItem } from '@/lib/types';
import { Avatar, Card, ProgressBar, Tag, T } from './ui';
import { Icon } from './Icon';

/* -------------------------------------------------------------- Auteur */

function AuthorLine({ name, avatar, sub, date }: { name: string; avatar?: string | null; sub?: string | null; date?: string | null }) {
  return (
    <View style={s.author}>
      <Avatar uri={avatar} name={name} size={34} />
      <View style={{ flex: 1, minWidth: 0 }}>
        <Text style={s.authorName} numberOfLines={1}>{name}</Text>
        <Text style={s.authorSub} numberOfLines={1}>{[sub, timeAgo(date)].filter(Boolean).join(' · ')}</Text>
      </View>
    </View>
  );
}

/* -------------------------------------------------------------- Actu / article */

/** Une actu dans un fil (sans fond, séparée par un filet, comme le fil de l'accueil). */
export function ActuRow({ item, onPress }: { item: Pick<Actu, 'id' | 'title' | 'essentiel' | 'category' | 'category_label' | 'published_at' | 'author' | 'kind' | 'source_name' | 'reading_minutes' | 'is_read'> & { is_saved?: boolean }; onPress?: () => void }) {
  const isArticle = item.kind === 'article';
  const tint = isArticle ? colors.violet : rubriqueColor[item.category] ?? colors.blue;
  return (
    <Pressable onPress={onPress ?? (() => router.push(`/actus/${item.id}`))} style={({ pressed }) => [s.row, pressed && { backgroundColor: colors.panel }]}>
      <AuthorLine
        name={item.author?.name ?? item.source_name ?? 'NAVIRE'}
        avatar={item.author?.avatar_url}
        sub={item.author?.role ?? (isArticle ? 'Article' : 'Veille')}
        date={item.published_at}
      />
      <View style={{ flexDirection: 'row', gap: 6, marginTop: 12, marginBottom: 8 }}>
        <Tag label={isArticle ? 'Article' : 'Actu'} tone={isArticle ? colors.violet : colors.orange} />
        {!!item.category_label && <Tag label={item.category_label} tone={tint} />}
      </View>
      <Text style={s.rowTitle}>{item.title}</Text>
      {!!item.essentiel && <T v="small" numberOfLines={3} style={{ marginTop: 6, color: colors.text3 }}>{item.essentiel}</T>}
      <View style={s.meta}>
        {item.reading_minutes ? <Meta icon="clock" label={`${item.reading_minutes} min`} /> : null}
        {item.source_name && !isArticle ? <Meta icon="external" label={item.source_name} /> : null}
        {item.is_saved ? <Meta icon="bookmark" label="Enregistrée" color={colors.blue} /> : null}
      </View>
    </Pressable>
  );
}

function Meta({ icon, label, color = colors.text4 }: { icon: 'clock' | 'external' | 'bookmark'; label: string; color?: string }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 5, flexShrink: 1 }}>
      <Icon name={icon} size={13} color={color} />
      <Text style={{ fontFamily: fonts.medium, fontSize: 11.5, color }} numberOfLines={1}>{label}</Text>
    </View>
  );
}

/* -------------------------------------------------------------- Post d'élève */

export function PostRow({ item }: { item: FeedItem }) {
  return (
    <View style={s.row}>
      <AuthorLine name={item.author?.name ?? 'Élève'} avatar={item.author?.avatar_url} sub={item.author?.university} date={item.date} />
      {!!item.text && <Text selectable style={[s.postText]}>{item.text}</Text>}
      {!!item.image_url && <Image source={{ uri: item.image_url }} style={s.postImg} contentFit="cover" transition={200} />}
      {!!item.document && (
        <View style={s.doc}>
          <Icon name="file" size={18} color={colors.blue} />
          <Text style={{ flex: 1, color: colors.text2, fontFamily: fonts.medium, fontSize: 13 }} numberOfLines={1}>{item.document.name}</Text>
        </View>
      )}
    </View>
  );
}

/* -------------------------------------------------------------- Cours Lib */

/** Encart de la bibliothèque (capture « Bibliothèque » du site). */
export function LibCard({ item, compact }: { item: LibItem; compact?: boolean }) {
  const kind = libKindLabel[item.kind] ?? item.kind;
  const locked = item.verrouille || (item.plus && item.acces === 'membre');
  return (
    <Card onPress={() => router.push(`/lib/${item.id}`)} style={[{ minHeight: compact ? 150 : 172 }, compact && { width: 250 }]}>
      <View style={{ flexDirection: 'row', gap: 6, flexWrap: 'wrap' }}>
        <Tag label={item.perso ? 'Mes fichiers' : kind} tone={item.perso ? 'neutral' : 'blue'} />
        {!!item.niveau && <Tag label={item.niveau} tone="neutral" />}
        {item.plus && <Tag label="Lib+" tone="solid" />}
        {item.prepa && <Tag label="Prépa" tone="white" />}
      </View>
      <Text style={s.libTitle} numberOfLines={2}>{item.titre}</Text>
      {!!item.sous_titre && <T v="small" numberOfLines={compact ? 2 : 3} style={{ marginTop: 6 }}>{item.sous_titre}</T>}
      <View style={{ flex: 1 }} />
      {item.progression_pct > 0 && <ProgressBar value={item.progression_pct / 100} style={{ marginTop: 14 }} />}
      <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 12 }}>
        <T v="small" style={{ color: colors.text3 }}>
          {item.perso ? 'Ton PDF' : item.minutes ? `${item.minutes} min de lecture` : kind}
        </T>
        {locked ? <Icon name="lock" size={15} color={colors.text4} /> : item.progression_pct > 0 ? <Text style={s.pct}>{item.progression_pct}%</Text> : null}
      </View>
    </Card>
  );
}

/* -------------------------------------------------------------- Fil de l'accueil */

export function FeedRow({ item }: { item: FeedItem }) {
  if (item.type === 'post') return <PostRow item={item} />;
  if (item.type === 'cours') {
    return (
      <Pressable onPress={() => router.push(`/lib/${item.id}`)} style={({ pressed }) => [s.row, pressed && { backgroundColor: colors.panel }]}>
        <AuthorLine name="NAVIRE Lib" avatar={null} sub={libKindLabel[item.kind ?? ''] ?? 'Cours'} date={item.date} />
        <View style={{ flexDirection: 'row', gap: 6, marginTop: 12, marginBottom: 8 }}>
          <Tag label={libKindLabel[item.kind ?? ''] ?? 'Cours'} />
          {!!item.niveau && <Tag label={item.niveau} tone="neutral" />}
        </View>
        <Text style={s.rowTitle}>{item.title}</Text>
        {!!item.text && <T v="small" numberOfLines={2} style={{ marginTop: 6, color: colors.text3 }}>{item.text}</T>}
        {item.minutes ? <View style={s.meta}><Meta icon="clock" label={`${item.minutes} min de lecture`} /></View> : null}
      </Pressable>
    );
  }
  return (
    <ActuRow
      item={{
        id: item.id, title: item.title ?? '', essentiel: item.text, category: item.category ?? '', category_label: item.category_label ?? '',
        published_at: item.date, author: item.author, kind: item.type, source_name: item.source_name ?? null,
        reading_minutes: (item as any).reading_minutes ?? null, is_read: false, is_saved: item.is_saved,
      }}
    />
  );
}

const s = StyleSheet.create({
  author: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  authorName: { fontFamily: fonts.semibold, fontSize: 13.5, color: colors.text },
  authorSub: { fontFamily: fonts.regular, fontSize: 12, color: colors.text4, marginTop: 1 },
  row: { paddingHorizontal: 20, paddingVertical: 18, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.line2 },
  rowTitle: { fontFamily: fonts.bold, fontSize: 16.5, lineHeight: 22, color: colors.text, letterSpacing: -0.3 },
  meta: { flexDirection: 'row', gap: 14, marginTop: 12, alignItems: 'center' },
  postText: { fontFamily: fonts.regular, fontSize: 14.5, lineHeight: 21, color: colors.text, marginTop: 10 },
  postImg: { width: '100%', aspectRatio: 4 / 3, borderRadius: 14, marginTop: 12, backgroundColor: colors.panel2 },
  doc: { flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: 12, padding: 12, borderRadius: 12, backgroundColor: colors.panel2 },
  libTitle: { fontFamily: fonts.bold, fontSize: 18, lineHeight: 23, color: colors.text, letterSpacing: -0.4, marginTop: 12 },
  pct: { fontFamily: fonts.monoBold, fontSize: 11, color: colors.blue },
});
