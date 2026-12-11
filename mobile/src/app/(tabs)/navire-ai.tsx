import React, { useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator, Animated, FlatList, KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View,
} from 'react-native';
import { Image } from 'expo-image';
import { router, useLocalSearchParams } from 'expo-router';
import * as WebBrowser from 'expo-web-browser';
import * as Haptics from 'expo-haptics';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Screen } from '@/components/Screen';
import { BlockHtml } from '@/components/RichText';
import { Icon } from '@/components/Icon';
import { Button, Card, Glow, IconButton, T } from '@/components/ui';
import { api, ApiError } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { LINKS } from '@/lib/config';
import { timeAgo } from '@/lib/format';
import { mdToHtml } from '@/lib/markdown';
import { useKeyboardVisible } from '@/lib/useKeyboard';
import type { ChatMessage, ChatSource, Conversation, Quota, Tier } from '@/lib/types';
import { TAB_BAR_SPACE, colors, fonts } from '@/theme';

type Mode = 'chat' | 'cas_pratique' | 'note_synthese';
const MODES: { key: Mode; label: string; hint: string }[] = [
  { key: 'chat', label: 'Question', hint: 'Pose ta question à NAVIRE AI…' },
  { key: 'cas_pratique', label: 'Cas pratique', hint: 'Colle l\'énoncé du cas pratique…' },
  { key: 'note_synthese', label: 'Note de synthèse', hint: 'Décris le dossier à synthétiser…' },
];
const SUGGESTIONS = [
  'Quelles sont les conditions de la responsabilité du fait des choses ?',
  "Explique l'arrêt Blanco en trois points",
  'Différence entre nullité absolue et nullité relative',
  'Méthode du commentaire d\'arrêt en 5 étapes',
];

/** NAVIRE AI (navire_ai.html) : POST /navire/chat, modèles Rapide / Avancé / Expert, historique, sources. */
export default function NavireAI() {
  const { user } = useAuth();
  return user ? <Chat /> : <Locked />;
}

function Chat() {
  const insets = useSafeAreaInsets();
  const keyboard = useKeyboardVisible();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [input, setInput] = useState('');
  const [mode, setMode] = useState<Mode>('chat');
  const [tier, setTier] = useState('rapide');
  const [quota, setQuota] = useState<Quota | null>(null);
  const [sending, setSending] = useState(false);
  const [tierOpen, setTierOpen] = useState(false);
  const [histOpen, setHistOpen] = useState(false);
  const list = useRef<FlatList<ChatMessage>>(null);

  const loadQuota = () => api<Quota>('/navire/quota').then(setQuota).catch(() => {});
  useEffect(() => { loadQuota(); }, []);

  const scrollEnd = () => setTimeout(() => list.current?.scrollToEnd({ animated: true }), 80);

  const send = async (text?: string) => {
    const msg = (text ?? input).trim();
    if (!msg || sending) return;
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => {});
    setInput('');
    setSending(true);
    setMessages((m) => [...m, { role: 'user', content: msg }, { role: 'assistant', content: '', pending: true }]);
    scrollEnd();
    try {
      const res = await api<{ conversation_id: number; reply: string; sources: ChatSource[]; credits?: Quota['credits'] }>('/navire/chat', {
        method: 'POST',
        body: { message: msg, conversation_id: conversationId, mode, tier },
        timeoutMs: 120000,
      });
      setConversationId(res.conversation_id);
      setMessages((m) => [...m.slice(0, -1), { role: 'assistant', content: res.reply, sources: res.sources, tier }]);
      loadQuota();
    } catch (e: any) {
      const text = e instanceof ApiError ? e.message : 'NAVIRE a rencontré une erreur.';
      setMessages((m) => [...m.slice(0, -1), { role: 'assistant', content: text, error: true }]);
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error).catch(() => {});
    } finally {
      setSending(false);
      scrollEnd();
    }
  };

  const openConversation = async (id: number) => {
    setHistOpen(false);
    try {
      const c = await api<{ id: number; mode: Mode; messages: ChatMessage[] }>(`/navire/conversations/${id}`);
      setConversationId(c.id);
      setMode((c.mode as Mode) || 'chat');
      setMessages((c.messages || []).filter((m) => m.role === 'user' || m.role === 'assistant'));
      scrollEnd();
    } catch {}
  };

  const newChat = () => { setMessages([]); setConversationId(null); setInput(''); };

  // Question posée depuis l'encart « NAVIRE AI » de l'accueil (?q=…)
  const { q } = useLocalSearchParams<{ q?: string }>();
  const lastQ = useRef<string | null>(null);
  useEffect(() => {
    if (q && q !== lastQ.current && !sending) {
      lastQ.current = q;
      router.setParams({ q: undefined });
      setMessages([]);
      setConversationId(null);
      send(q);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  const currentTier = quota?.tiers.find((t) => t.id === tier);
  const quotaLabel = tier === 'rapide'
    ? quota?.limit == null ? 'illimité' : `${quota.remaining ?? 0}/${quota.limit} aujourd'hui`
    : `${quota?.credits.balance ?? 0} crédits`;

  return (
    <Screen>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={{ flex: 1 }}>
        <View style={st.head}>
          <IconButton name="history" onPress={() => setHistOpen(true)} />
          <Pressable onPress={() => setTierOpen(true)} style={st.tierPill}>
            <Text style={{ fontSize: 13 }}>{currentTier?.emoji ?? '⚡'}</Text>
            <Text style={st.tierText}>{currentTier?.label ?? 'Rapide'}</Text>
            <Text style={st.tierQuota}>{quotaLabel}</Text>
            <Icon name="down" size={14} color={colors.text3} />
          </Pressable>
          <IconButton name="plus" onPress={newChat} />
        </View>

        {messages.length === 0 ? (
          <ScrollView contentContainerStyle={{ flexGrow: 1, justifyContent: 'center', padding: 20 }} keyboardShouldPersistTaps="handled">
            <Glow size={360} opacity={0.25} style={{ top: -60, right: -120 }} />
            <View style={{ alignItems: 'center' }}>
              <Image source={require('../../../assets/logo.png')} style={{ width: 48, height: 48 }} />
              <T v="title" style={{ marginTop: 16 }}>NAVIRE AI</T>
              <T v="small" style={{ textAlign: 'center', marginTop: 6, maxWidth: 300 }}>
                Une IA juridique qui cherche dans les cours NAVIRE Lib, la veille, les articles et tes PDF.
              </T>
            </View>
            <View style={st.modes}>
              {MODES.map((m) => (
                <Pressable key={m.key} onPress={() => setMode(m.key)} style={[st.mode, mode === m.key && st.modeOn]}>
                  <Text style={[st.modeText, mode === m.key && { color: colors.ink }]}>{m.label}</Text>
                </Pressable>
              ))}
            </View>
            {mode === 'chat' && (
              <View style={{ gap: 8, marginTop: 18 }}>
                {SUGGESTIONS.map((sg) => (
                  <Pressable key={sg} onPress={() => send(sg)} style={({ pressed }) => [st.sugg, pressed && { backgroundColor: colors.panel2 }]}>
                    <Icon name="sparkle" size={14} color={colors.blue} />
                    <Text style={st.suggText}>{sg}</Text>
                  </Pressable>
                ))}
              </View>
            )}
          </ScrollView>
        ) : (
          <FlatList
            ref={list}
            data={messages}
            keyExtractor={(_, i) => String(i)}
            renderItem={({ item }) => <Bubble m={item} />}
            contentContainerStyle={{ padding: 16, paddingBottom: 24, gap: 14 }}
            keyboardDismissMode="interactive"
            onContentSizeChange={() => list.current?.scrollToEnd({ animated: false })}
          />
        )}

        <View style={[st.composerWrap, { paddingBottom: keyboard ? 8 : TAB_BAR_SPACE - 18 + Math.max(0, insets.bottom - 20) }]}>
          <View style={st.composer}>
            <TextInput
              value={input}
              onChangeText={setInput}
              placeholder={MODES.find((m) => m.key === mode)?.hint}
              placeholderTextColor={colors.text4}
              selectionColor={colors.blue}
              multiline
              maxLength={4000}
              style={st.input}
            />
            <Pressable onPress={() => send()} disabled={!input.trim() || sending} style={[st.send, (!input.trim() || sending) && { opacity: 0.35 }]}>
              {sending ? <ActivityIndicator color={colors.ink} size="small" /> : <Icon name="send" size={18} color={colors.ink} strokeWidth={2.2} />}
            </Pressable>
          </View>
        </View>
      </KeyboardAvoidingView>

      <TierSheet open={tierOpen} onClose={() => setTierOpen(false)} quota={quota} tier={tier} onPick={(t) => { setTier(t); setTierOpen(false); }} />
      <HistorySheet open={histOpen} onClose={() => setHistOpen(false)} onPick={openConversation} />
    </Screen>
  );
}

/* -------------------------------------------------------------- Bulles */

function Bubble({ m }: { m: ChatMessage }) {
  if (m.role === 'user') {
    return (
      <View style={st.me}>
        <Text selectable style={st.meText}>{m.content}</Text>
      </View>
    );
  }
  return (
    <View style={{ flexDirection: 'row', gap: 10, alignItems: 'flex-start' }}>
      <View style={st.botAv}><Image source={require('../../../assets/logo.png')} style={{ width: 18, height: 18 }} /></View>
      <View style={{ flex: 1 }}>
        {m.pending ? <Thinking /> : m.error ? (
          <View style={st.err}><Text style={{ color: colors.red, fontFamily: fonts.medium, fontSize: 14, lineHeight: 20 }}>{m.content}</Text></View>
        ) : (
          <>
            <BlockHtml html={mdToHtml(m.content)} theme={{ base: { fontFamily: fonts.regular, fontSize: 15, lineHeight: 23, color: colors.text2 } }} />
            {!!m.sources?.length && <Sources sources={m.sources} />}
          </>
        )}
      </View>
    </View>
  );
}

function Sources({ sources }: { sources: ChatSource[] }) {
  const open = (s: ChatSource) => {
    const [kind, id] = (s.doc || '').split(':');
    if ((kind === 'lib' || kind === 'lib_plus') && id) return router.push(`/lib/${id}`);
    if ((kind === 'actu' || kind === 'article') && id) return router.push(`/actus/${id}`);
    if (s.url) WebBrowser.openBrowserAsync(s.url);
  };
  return (
    <View style={{ marginTop: 4, gap: 6 }}>
      <T v="label">Sources</T>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
        {sources.slice(0, 6).map((s, i) => (
          <Pressable key={i} onPress={() => open(s)} style={st.source}>
            <Icon name={s.kind === 'pdf_user' ? 'file' : s.kind === 'actu' || s.kind === 'article' ? 'news' : 'book'} size={12} color={colors.blue} />
            <Text style={st.sourceText} numberOfLines={1}>{s.label}</Text>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

function Thinking() {
  const a = useRef(new Animated.Value(0.3)).current;
  useEffect(() => {
    const loop = Animated.loop(Animated.sequence([
      Animated.timing(a, { toValue: 1, duration: 600, useNativeDriver: true }),
      Animated.timing(a, { toValue: 0.3, duration: 600, useNativeDriver: true }),
    ]));
    loop.start();
    return () => loop.stop();
  }, [a]);
  return (
    <Animated.View style={{ opacity: a, flexDirection: 'row', alignItems: 'center', gap: 8, paddingVertical: 6 }}>
      <Icon name="search" size={14} color={colors.blue} />
      <Text style={{ fontFamily: fonts.medium, fontSize: 13.5, color: colors.text3 }}>NAVIRE cherche dans tes sources…</Text>
    </Animated.View>
  );
}

/* -------------------------------------------------------------- Feuilles */

function Sheet({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: React.ReactNode }) {
  const insets = useSafeAreaInsets();
  return (
    <Modal visible={open} transparent animationType="slide" onRequestClose={onClose}>
      <Pressable style={{ flex: 1, backgroundColor: 'rgba(0,0,0,0.5)' }} onPress={onClose} />
      <View style={[st.sheet, { paddingBottom: insets.bottom + 16 }]}>
        <View style={st.grabber} />
        <T v="h2" style={{ paddingHorizontal: 20, marginBottom: 12 }}>{title}</T>
        {children}
      </View>
    </Modal>
  );
}

function TierSheet({ open, onClose, quota, tier, onPick }: { open: boolean; onClose: () => void; quota: Quota | null; tier: string; onPick: (t: string) => void }) {
  const tiers: Tier[] = quota?.tiers?.length ? quota.tiers : [{ id: 'rapide', label: 'Rapide', emoji: '⚡', description: 'Gratuit, quota du jour', cost: 0 }];
  return (
    <Sheet open={open} onClose={onClose} title="Modèle">
      <View style={{ paddingHorizontal: 16, gap: 8 }}>
        {tiers.map((t) => {
          const on = t.id === tier;
          const lacking = t.cost > 0 && (quota?.credits.balance ?? 0) < t.cost;
          return (
            <Pressable key={t.id} onPress={() => onPick(t.id)} style={[st.tierRow, on && { borderColor: colors.blueLine, backgroundColor: colors.blueSoft }]}>
              <Text style={{ fontSize: 20 }}>{t.emoji}</Text>
              <View style={{ flex: 1 }}>
                <Text style={{ fontFamily: fonts.semibold, fontSize: 15, color: colors.text }}>{t.label}</Text>
                <T v="caption" style={{ marginTop: 2 }}>{t.description}</T>
              </View>
              <Text style={[st.cost, lacking && { color: colors.red }]}>{t.cost ? `${t.cost} crédit${t.cost > 1 ? 's' : ''}` : 'Gratuit'}</Text>
            </Pressable>
          );
        })}
        {quota && (
          <T v="caption" style={{ textAlign: 'center', marginTop: 8 }}>
            {quota.credits.balance} crédits ce mois-ci · rechargés le {new Date(quota.credits.resets_at).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' })}
          </T>
        )}
      </View>
    </Sheet>
  );
}

function HistorySheet({ open, onClose, onPick }: { open: boolean; onClose: () => void; onPick: (id: number) => void }) {
  const [items, setItems] = useState<Conversation[] | null>(null);
  useEffect(() => {
    if (open) api<Conversation[]>('/navire/conversations').then(setItems).catch(() => setItems([]));
  }, [open]);
  return (
    <Sheet open={open} onClose={onClose} title="Historique">
      <ScrollView style={{ maxHeight: 420 }}>
        {items === null ? <ActivityIndicator color={colors.blue} style={{ margin: 30 }} /> : items.length === 0 ? (
          <T v="small" style={{ paddingHorizontal: 20, paddingVertical: 20 }}>Pas encore de conversation.</T>
        ) : items.map((c) => (
          <Pressable key={c.id} onPress={() => onPick(c.id)} style={({ pressed }) => [st.histRow, pressed && { backgroundColor: colors.panel2 }]}>
            <Icon name="sparkle" size={15} color={colors.text4} />
            <View style={{ flex: 1 }}>
              <Text style={{ fontFamily: fonts.medium, fontSize: 14, color: colors.text }} numberOfLines={1}>{c.title || 'Conversation'}</Text>
              <T v="caption">{timeAgo(c.updated_at)} · {Math.ceil(c.message_count / 2)} question{c.message_count > 2 ? 's' : ''}</T>
            </View>
            <Icon name="chevron" size={16} color={colors.text4} />
          </Pressable>
        ))}
      </ScrollView>
    </Sheet>
  );
}

/* -------------------------------------------------------------- Visiteur */

function Locked() {
  return (
    <Screen>
      <View style={{ flex: 1, justifyContent: 'center', padding: 22, paddingBottom: TAB_BAR_SPACE }}>
        <Glow size={420} opacity={0.3} style={{ top: 40, right: -160 }} />
        <Image source={require('../../../assets/logo.png')} style={{ width: 52, height: 52, alignSelf: 'center' }} />
        <T v="title" style={{ textAlign: 'center', marginTop: 18 }}>NAVIRE AI</T>
        <T v="body" style={{ textAlign: 'center', marginTop: 8 }}>L'IA juridique qui répond à partir des cours NAVIRE, de la veille et de tes propres PDF, avec ses sources.</T>
        <Card style={{ marginTop: 26 }}>
          {['Réponses sourcées et cliquables', 'Cas pratiques et notes de synthèse', 'Modèle Rapide gratuit chaque jour'].map((t) => (
            <View key={t} style={{ flexDirection: 'row', gap: 10, alignItems: 'center', paddingVertical: 6 }}>
              <Icon name="check" size={16} color={colors.blue} />
              <Text style={{ fontFamily: fonts.medium, color: colors.text, fontSize: 14 }}>{t}</Text>
            </View>
          ))}
        </Card>
        <Button title="Créer mon compte gratuit" style={{ marginTop: 22 }} onPress={() => WebBrowser.openBrowserAsync(LINKS.register)} />
        <Button title="Se connecter" variant="ghost" style={{ marginTop: 10 }} onPress={() => router.push('/connexion')} />
      </View>
    </Screen>
  );
}

const st = StyleSheet.create({
  head: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: 16, paddingVertical: 8 },
  tierPill: { flexDirection: 'row', alignItems: 'center', gap: 6, height: 36, paddingHorizontal: 14, borderRadius: 99, backgroundColor: colors.panel2 },
  tierText: { fontFamily: fonts.semibold, fontSize: 13.5, color: colors.text },
  tierQuota: { fontFamily: fonts.mono, fontSize: 11, color: colors.text3 },
  modes: { flexDirection: 'row', justifyContent: 'center', gap: 8, marginTop: 24 },
  mode: { height: 34, paddingHorizontal: 14, borderRadius: 99, backgroundColor: colors.panel2, justifyContent: 'center' },
  modeOn: { backgroundColor: '#fff' },
  modeText: { fontFamily: fonts.medium, fontSize: 13, color: colors.text2 },
  sugg: { flexDirection: 'row', alignItems: 'center', gap: 10, padding: 14, borderRadius: 14, backgroundColor: colors.panel, borderWidth: 1, borderColor: colors.line },
  suggText: { flex: 1, fontFamily: fonts.regular, fontSize: 13.5, color: colors.text2 },
  me: { alignSelf: 'flex-end', maxWidth: '86%', backgroundColor: colors.blue, paddingHorizontal: 14, paddingVertical: 10, borderRadius: 18, borderBottomRightRadius: 5 },
  meText: { fontFamily: fonts.medium, fontSize: 14.5, lineHeight: 21, color: colors.ink },
  botAv: { width: 30, height: 30, borderRadius: 15, backgroundColor: '#0c0c18', borderWidth: 1, borderColor: colors.blueLine, alignItems: 'center', justifyContent: 'center', marginTop: 2 },
  err: { padding: 12, borderRadius: 12, backgroundColor: 'rgba(255,107,107,0.1)' },
  source: { flexDirection: 'row', alignItems: 'center', gap: 6, maxWidth: '100%', paddingHorizontal: 10, paddingVertical: 6, borderRadius: 99, backgroundColor: colors.blueSoft },
  sourceText: { fontFamily: fonts.medium, fontSize: 12, color: colors.blueHi, flexShrink: 1 },
  composerWrap: { paddingHorizontal: 14, paddingTop: 8 },
  composer: { flexDirection: 'row', alignItems: 'flex-end', gap: 8, padding: 6, paddingLeft: 16, borderRadius: 24, backgroundColor: colors.bgRaised, borderWidth: 1, borderColor: colors.line2 },
  input: { flex: 1, minHeight: 40, maxHeight: 140, paddingTop: 10, paddingBottom: 10, color: colors.text, fontFamily: fonts.regular, fontSize: 15 },
  send: { width: 40, height: 40, borderRadius: 20, backgroundColor: colors.blue, alignItems: 'center', justifyContent: 'center' },
  sheet: { backgroundColor: colors.sheet, borderTopLeftRadius: 24, borderTopRightRadius: 24, paddingTop: 8 },
  grabber: { alignSelf: 'center', width: 38, height: 4, borderRadius: 2, backgroundColor: colors.line2, marginBottom: 14 },
  tierRow: { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 14, borderRadius: 16, borderWidth: 1, borderColor: colors.line, backgroundColor: colors.panel },
  cost: { fontFamily: fonts.monoBold, fontSize: 11, color: colors.text3 },
  histRow: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 20, paddingVertical: 12 },
});
