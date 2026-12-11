import React, { useEffect, useState } from 'react';
import { ScrollView, Share, StyleSheet, Text, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import * as WebBrowser from 'expo-web-browser';
import * as Haptics from 'expo-haptics';
import { Screen } from '@/components/Screen';
import { ActuRow } from '@/components/cards';
import { BlockHtml } from '@/components/RichText';
import { Icon } from '@/components/Icon';
import { Avatar, Button, Card, ErrorState, IconButton, Loader, Tag, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { LINKS, SITE_URL } from '@/lib/config';
import { longDate } from '@/lib/format';
import { useApi } from '@/lib/useApi';
import type { Actu } from '@/lib/types';
import { colors, fonts, rubriqueColor } from '@/theme';

/** Une actu ou un article NAVIRE : GET /veille/actus/{id}, « À lire aussi », À relire, +2 elo après 30 s. */
export default function ActuDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user } = useAuth();
  const insets = useSafeAreaInsets();
  const res = useApi(() => api<{ item: Actu; related: Actu[] }>(`/veille/actus/${id}`), [id, user?.id]);
  const [saved, setSaved] = useState(false);
  const [gain, setGain] = useState<number | null>(null);
  const it = res.data?.item;

  useEffect(() => { if (it) setSaved(it.is_saved); }, [it]);

  // Elo de lecture : le serveur vérifie que l'actu est ouverte depuis 30 s.
  useEffect(() => {
    if (!user || !it) return;
    const t = setTimeout(async () => {
      try {
        const r = await api<{ elo_gagne: number }>(`/veille/actus/${it.id}/lecture`, { method: 'POST' });
        if (r.elo_gagne > 0) { setGain(r.elo_gagne); Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {}); }
      } catch {}
    }, 31000);
    return () => clearTimeout(t);
  }, [user, it]);

  const toggleSave = async () => {
    if (!it) return;
    if (!user) { router.push('/connexion'); return; }
    const next = !saved;
    setSaved(next);
    Haptics.selectionAsync().catch(() => {});
    try { await api(`/veille/actus/${it.id}/save`, { method: next ? 'PUT' : 'DELETE' }); } catch { setSaved(!next); }
  };

  const share = () => {
    if (!it) return;
    const url = it.page_url || `${SITE_URL}/actus?actu=${it.id}`;
    Share.share({ message: `${it.title}\n${url}`, url }).catch(() => {});
  };

  const isArticle = it?.kind === 'article';
  const tint = isArticle ? colors.violet : rubriqueColor[it?.category ?? ''] ?? colors.blue;

  return (
    <Screen>
      <View style={st.bar}>
        <IconButton name="back" onPress={() => router.back()} />
        <View style={{ flexDirection: 'row', gap: 8 }}>
          <IconButton name="bookmark" active={saved} onPress={toggleSave} />
          <IconButton name="share" onPress={share} />
        </View>
      </View>
      {res.loading ? <Loader /> : res.error || !it ? <ErrorState message={res.error ?? 'Actu introuvable.'} onRetry={res.reload} /> : (
        <ScrollView contentContainerStyle={{ paddingBottom: insets.bottom + 40 }}>
          <View style={{ paddingHorizontal: 20 }}>
            <View style={{ flexDirection: 'row', gap: 6, marginTop: 6 }}>
              <Tag label={isArticle ? 'Article' : 'Actu'} tone={isArticle ? colors.violet : colors.orange} />
              {!!it.category_label && <Tag label={it.category_label} tone={tint} />}
            </View>
            <Text selectable style={st.title}>{it.title}</Text>
            <View style={st.author}>
              <Avatar uri={it.author?.avatar_url} name={it.author?.name ?? it.source_name} size={36} />
              <View style={{ flex: 1 }}>
                <Text style={st.authorName}>{it.author?.name ?? it.source_name ?? 'NAVIRE'}</Text>
                <T v="caption">{[it.author?.role, longDate(it.published_at), it.reading_minutes ? `${it.reading_minutes} min` : null].filter(Boolean).join(' · ')}</T>
              </View>
            </View>
            {gain ? (
              <View style={st.gain}><Icon name="sparkle" size={14} color={colors.ink} fill={colors.ink} /><Text style={st.gainText}>+{gain} elo de lecture</Text></View>
            ) : null}
          </View>

          {isArticle && it.body_html ? (
            <View style={{ paddingHorizontal: 20, marginTop: 22 }}>
              {user ? (
                <BlockHtml html={it.body_html} theme={{ base: { fontFamily: fonts.serif, fontSize: 17, lineHeight: 28, color: 'rgba(255,255,255,0.86)' } }} />
              ) : (
                <>
                  <View style={{ maxHeight: 320, overflow: 'hidden' }}>
                    <BlockHtml html={it.body_html.slice(0, 2400)} theme={{ base: { fontFamily: fonts.serif, fontSize: 17, lineHeight: 28, color: 'rgba(255,255,255,0.86)' } }} />
                  </View>
                  <GuestCard />
                </>
              )}
            </View>
          ) : (
            <View style={{ paddingHorizontal: 20, marginTop: 22, gap: 14 }}>
              <Card>
                <T v="label" style={{ color: colors.blue }}>L'essentiel</T>
                <Text selectable style={st.body}>{it.essentiel}</Text>
              </Card>
              {user ? (
                <>
                  {!!it.impact && (
                    <Card glow={false}>
                      <T v="label" style={{ color: colors.yellow }}>Impact pour tes révisions</T>
                      <Text selectable style={st.body}>{it.impact}</Text>
                    </Card>
                  )}
                  {!!it.source_url && (
                    <Button title={`Lire la source · ${it.source_name ?? 'site officiel'}`} icon="external" variant="ghost" onPress={() => WebBrowser.openBrowserAsync(it.source_url!)} />
                  )}
                </>
              ) : <GuestCard />}
            </View>
          )}

          {!!res.data?.related.length && (
            <View style={{ marginTop: 30 }}>
              <T v="label" style={{ paddingHorizontal: 20, marginBottom: 4 }}>À lire aussi</T>
              {res.data.related.map((r) => <ActuRow key={r.id} item={r} onPress={() => router.push(`/actus/${r.id}`)} />)}
            </View>
          )}
        </ScrollView>
      )}
    </Screen>
  );
}

function GuestCard() {
  return (
    <Card style={{ marginTop: 14 }}>
      <T v="h3">La suite avec un compte gratuit</T>
      <T v="small" style={{ marginTop: 4 }}>L'impact pour tes révisions, les textes cités, la source et les cours Lib liés.</T>
      <View style={{ flexDirection: 'row', gap: 10, marginTop: 14 }}>
        <Button small title="Créer mon compte" onPress={() => WebBrowser.openBrowserAsync(LINKS.register)} />
        <Button small title="Se connecter" variant="ghost" onPress={() => router.push('/connexion')} />
      </View>
    </Card>
  );
}

const st = StyleSheet.create({
  bar: { flexDirection: 'row', justifyContent: 'space-between', paddingHorizontal: 16, paddingVertical: 8 },
  title: { fontFamily: fonts.black, fontSize: 26, lineHeight: 32, letterSpacing: -0.7, color: colors.text, marginTop: 14 },
  author: { flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: 18 },
  authorName: { fontFamily: fonts.semibold, fontSize: 14, color: colors.text },
  body: { fontFamily: fonts.serif, fontSize: 16.5, lineHeight: 26, color: colors.text, marginTop: 8 },
  gain: { flexDirection: 'row', alignItems: 'center', gap: 6, alignSelf: 'flex-start', marginTop: 14, backgroundColor: colors.blue, paddingHorizontal: 10, paddingVertical: 4, borderRadius: 99 },
  gainText: { fontFamily: fonts.bold, fontSize: 12, color: colors.ink },
});
