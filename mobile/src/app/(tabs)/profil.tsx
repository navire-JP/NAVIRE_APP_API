import React from 'react';
import { Alert, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { Image } from 'expo-image';
import { LinearGradient } from 'expo-linear-gradient';
import { router } from 'expo-router';
import * as WebBrowser from 'expo-web-browser';
import Constants from 'expo-constants';
import { Screen } from '@/components/Screen';
import { Icon, IconName } from '@/components/Icon';
import { Avatar, Button, Card, Glow, ProgressBar, SectionTitle, Skeleton, T, Tag } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { LINKS } from '@/lib/config';
import { planLabel, tierColor, tierLabel } from '@/lib/format';
import { useApi } from '@/lib/useApi';
import type { Dashboard } from '@/lib/types';
import { TAB_BAR_SPACE, colors, fonts } from '@/theme';

export default function Profil() {
  const { user } = useAuth();
  return user ? <ProfilMembre /> : <ProfilVisiteur />;
}

function ProfilMembre() {
  const { user, signOut, refresh } = useAuth();
  const dash = useApi(() => api<Dashboard>('/home/dashboard'));
  const u = dash.data?.user;
  const me = user!;

  const roles = [
    me.is_admin && 'Admin',
    me.is_charge_td && 'Chargé de TD',
    me.is_ambassador && 'Ambassadeur',
    me.is_parrain && 'Parrain',
    ...(me.badges ?? []),
  ].filter(Boolean) as string[];

  const logout = () => {
    Alert.alert('Se déconnecter ?', 'Tu pourras te reconnecter à tout moment.', [
      { text: 'Annuler', style: 'cancel' },
      { text: 'Se déconnecter', style: 'destructive', onPress: async () => { await signOut(); router.replace('/bienvenue'); } },
    ]);
  };

  return (
    <Screen edges={[]}>
      <ScrollView
        contentContainerStyle={{ paddingBottom: TAB_BAR_SPACE }}
        refreshControl={<RefreshControl refreshing={dash.refreshing} onRefresh={() => { dash.refresh(); refresh(); }} tintColor={colors.blue} />}
        showsVerticalScrollIndicator={false}
      >
        {/* Bannière + photo qui la chevauche, comme les cartes du classement */}
        <View style={st.banner}>
          {u?.banner_url ? <Image source={{ uri: u.banner_url }} style={StyleSheet.absoluteFill} contentFit="cover" /> : (
            <LinearGradient colors={['#1B2A55', '#0F1430', colors.bg]} style={StyleSheet.absoluteFill} />
          )}
          <LinearGradient colors={['rgba(10,10,18,0)', colors.bg]} style={[StyleSheet.absoluteFill, { top: '40%' }]} />
        </View>
        <View style={{ paddingHorizontal: 20, marginTop: -46 }}>
          <View style={st.avatarRing}><Avatar uri={me.avatar_url} name={me.username} size={88} /></View>
          <T v="title" style={{ marginTop: 12 }}>{me.username}</T>
          <T v="small" style={{ marginTop: 2 }}>{[me.study_level, me.university].filter(Boolean).join(' · ') || me.email}</T>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 12 }}>
            <Tag label={u?.plan_label ?? planLabel(me.plan)} tone="white" />
            {roles.map((r) => <Tag key={r} label={r} tone="blue" />)}
            {me.discord_linked && <Tag label="Discord lié" tone={colors.violet} />}
          </View>
        </View>

        {/* Statistiques */}
        <View style={{ paddingHorizontal: 20, marginTop: 20 }}>
          {u ? (
            <Card onPress={() => router.push('/classement')}>
              <View style={{ flexDirection: 'row' }}>
                <Stat label="Elo" value={String(u.elo)} />
                <Stat label="Rang" value={`#${u.rank}`} />
                <Stat label="Série" value={u.streak ? `${u.streak} j` : '–'} />
              </View>
              <View style={st.tierRow}>
                <Text style={[st.tier, { color: tierColor(u.tier) }]}>{tierLabel(u.tier)}</Text>
                {u.next_tier && <T v="caption">{tierLabel(u.next_tier)} à {u.next_tier_min} elo</T>}
              </View>
              <ProgressBar value={u.progress} style={{ marginTop: 8 }} />
            </Card>
          ) : <Skeleton h={140} r={16} />}
        </View>

        <SectionTitle title="Progresser" />
        <View style={st.group}>
          <Row icon="trophy" label="Classement" onPress={() => router.push('/classement')} />
          <Row icon="target" label="QCM" sub={me.qcm_per_day ? `${me.qcm_per_day} par jour` : undefined} external onPress={() => WebBrowser.openBrowserAsync(LINKS.qcm)} />
          <Row icon="layers" label="Flashcards" external onPress={() => WebBrowser.openBrowserAsync(LINKS.flashcards)} />
          <Row icon="file" label="Mes fichiers" sub={dash.data ? `${dash.data.fichiers.total}${me.files_limit ? ` / ${me.files_limit}` : ''} PDF` : undefined} external onPress={() => WebBrowser.openBrowserAsync(LINKS.fichiers)} last />
        </View>

        <SectionTitle title="Prép'AdJuris" />
        <View style={st.group}>
          {dash.data?.prepa.inscrit ? (
            <Row icon="calendar" label="Espace Prépa" sub={dash.data.prepa.matieres.join(', ')} external onPress={() => WebBrowser.openBrowserAsync(LINKS.prepa)} last />
          ) : (
            <Row icon="sparkle" label="Découvrir Prép'AdJuris" sub="Cours hebdo, copies corrigées, Lib+" external onPress={() => WebBrowser.openBrowserAsync(LINKS.subscribe)} last />
          )}
        </View>

        <SectionTitle title="Compte" />
        <View style={st.group}>
          <Row icon="settings" label="Paramètres et abonnement" external onPress={() => WebBrowser.openBrowserAsync(LINKS.profilWeb)} />
          <Row icon="mail" label={me.email} />
          <Row icon="logout" label="Se déconnecter" danger onPress={logout} last />
        </View>

        <T v="caption" style={{ textAlign: 'center', marginTop: 24, color: colors.text4 }}>
          NAVIRE · version {Constants.expoConfig?.version ?? '0.1.0'}
        </T>
      </ScrollView>
    </Screen>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <View style={{ flex: 1 }}>
      <Text style={{ fontFamily: fonts.black, fontSize: 22, color: colors.text, letterSpacing: -0.5 }}>{value}</Text>
      <T v="label" style={{ marginTop: 2 }}>{label}</T>
    </View>
  );
}

function Row({ icon, label, sub, onPress, external, danger, last }: {
  icon: IconName; label: string; sub?: string; onPress?: () => void; external?: boolean; danger?: boolean; last?: boolean;
}) {
  return (
    <Pressable disabled={!onPress} onPress={onPress} style={({ pressed }) => [st.row, !last && st.rowLine, pressed && { backgroundColor: colors.panel2 }]}>
      <View style={st.rowIco}><Icon name={icon} size={17} color={danger ? colors.red : colors.text2} /></View>
      <View style={{ flex: 1 }}>
        <Text style={[st.rowLabel, danger && { color: colors.red }]} numberOfLines={1}>{label}</Text>
        {sub ? <T v="caption" numberOfLines={1}>{sub}</T> : null}
      </View>
      {onPress && !danger && <Icon name={external ? 'external' : 'chevron'} size={16} color={colors.text4} />}
    </Pressable>
  );
}

function ProfilVisiteur() {
  return (
    <Screen>
      <ScrollView contentContainerStyle={{ padding: 20, paddingBottom: TAB_BAR_SPACE }}>
        <Glow size={420} opacity={0.25} style={{ top: -120, right: -150 }} />
        <T v="label" style={{ color: colors.blue, marginTop: 10 }}>Profil NAVIRE</T>
        <T v="title" style={{ marginTop: 4 }}>Ton espace étudiant</T>
        <T v="body" style={{ marginTop: 8 }}>Un profil, un classement entre étudiants en droit, ta veille enregistrée et ta progression dans la Lib.</T>
        <Card style={{ marginTop: 22 }}>
          {([
            ['trophy', 'Gagne de l\'elo en lisant, en répondant aux QCM et aux points de passage'],
            ['bookmark', 'Garde les actus à relire et tes cours favoris'],
            ['sparkle', 'Pose tes questions à NAVIRE AI, sources à l\'appui'],
          ] as [IconName, string][]).map(([i, t]) => (
            <View key={t} style={{ flexDirection: 'row', gap: 12, alignItems: 'center', paddingVertical: 8 }}>
              <Icon name={i} size={18} color={colors.blue} />
              <Text style={{ flex: 1, fontFamily: fonts.medium, color: colors.text, fontSize: 14, lineHeight: 20 }}>{t}</Text>
            </View>
          ))}
        </Card>
        <Button title="Créer mon compte gratuit" style={{ marginTop: 22 }} onPress={() => WebBrowser.openBrowserAsync(LINKS.register)} />
        <Button title="Se connecter" variant="ghost" style={{ marginTop: 10 }} onPress={() => router.push('/connexion')} />
        <Button title="Voir le classement" variant="outline" icon="trophy" style={{ marginTop: 10 }} onPress={() => router.push('/classement')} />
      </ScrollView>
    </Screen>
  );
}

const st = StyleSheet.create({
  banner: { height: 190, backgroundColor: colors.bgRaised },
  avatarRing: { alignSelf: 'flex-start', padding: 4, borderRadius: 50, backgroundColor: colors.bg },
  tierRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: 18 },
  tier: { fontFamily: fonts.monoBold, fontSize: 11, letterSpacing: 0.8, textTransform: 'uppercase' },
  group: { marginHorizontal: 20, borderRadius: 16, backgroundColor: colors.panel, borderWidth: 1, borderColor: colors.line, overflow: 'hidden' },
  row: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 14, paddingVertical: 12 },
  rowLine: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.line2 },
  rowIco: { width: 32, height: 32, borderRadius: 10, backgroundColor: colors.panel2, alignItems: 'center', justifyContent: 'center' },
  rowLabel: { fontFamily: fonts.medium, fontSize: 14.5, color: colors.text },
});
