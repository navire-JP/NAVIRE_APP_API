import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { Image } from 'expo-image';
import { router } from 'expo-router';
import * as WebBrowser from 'expo-web-browser';
import { Screen } from '@/components/Screen';
import { Avatar, Button, Glow, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { LINKS } from '@/lib/config';
import { useApi } from '@/lib/useApi';
import { colors, fonts } from '@/theme';

const FEATURES = [
  { icon: require('../../assets/NAVIRE_Articles_icon.png'), label: 'Articles de doctorants' },
  { icon: require('../../assets/home-cours.png'), label: 'Librairie complète de cours' },
  { icon: require('../../assets/home-fichiers.png'), label: 'IA liée à tes fichiers' },
];

/** Écran d'accueil sans compte : repris du hero de navire-ai.com (landing_hero.html). */
export default function Bienvenue() {
  const { continueAsGuest } = useAuth();
  const hero = useApi(() => api<{ top: { username: string; avatar_url: string }[]; membres: number }>('/landing/hero', { auth: false }));
  const top = hero.data?.top ?? [];

  return (
    <Screen edges={['top', 'bottom']}>
      <Glow size={520} opacity={0.28} style={{ top: -200, right: -180 }} />
      <View style={s.wrap}>
        <View style={s.brand}>
          <Image source={require('../../assets/logo.png')} style={{ width: 30, height: 30 }} />
          <Text style={s.brandName}>NAVIRE</Text>
        </View>

        <View style={{ flex: 1, justifyContent: 'center' }}>
          <View style={s.pill}>
            <View style={{ flexDirection: 'row' }}>
              {top.slice(0, 4).map((u, i) => (
                <View key={u.username} style={{ marginLeft: i ? -8 : 0, borderRadius: 14, borderWidth: 2, borderColor: colors.bg }}>
                  <Avatar uri={u.avatar_url} name={u.username} size={24} />
                </View>
              ))}
            </View>
            <Text style={s.pillText}>
              Une communauté de + {hero.data?.membres ? Math.max(250, hero.data.membres) : 250} membres
            </Text>
          </View>

          <Text style={s.title}>
            Réussis ton année avec les cours particuliers de nos <Text style={{ color: colors.blueHi }}>chargés de TD et juristes</Text>.
          </Text>

          <View style={s.features}>
            {FEATURES.map((f) => (
              <View key={f.label} style={s.feature}>
                <Image source={f.icon} style={{ width: 34, height: 34 }} contentFit="contain" />
                <T v="caption" style={{ textAlign: 'center', color: colors.text2 }}>{f.label}</T>
              </View>
            ))}
          </View>
        </View>

        <View style={{ gap: 10 }}>
          <Button title="Commencer" onPress={() => WebBrowser.openBrowserAsync(LINKS.register)} />
          <Button title="Se connecter" variant="ghost" onPress={() => router.push('/connexion')} />
          <Button
            title="Découvrir sans compte"
            variant="outline"
            onPress={async () => { await continueAsGuest(); router.replace('/accueil'); }}
          />
          <T v="caption" style={{ textAlign: 'center', marginTop: 6, color: colors.text4 }}>
            Lib, Actus et Classement restent accessibles sans compte.
          </T>
        </View>
      </View>
    </Screen>
  );
}

const s = StyleSheet.create({
  wrap: { flex: 1, paddingHorizontal: 22, paddingTop: 8, paddingBottom: 12 },
  brand: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  brandName: { fontFamily: fonts.bold, fontSize: 20, color: colors.text, letterSpacing: -0.4 },
  pill: { alignSelf: 'flex-start', flexDirection: 'row', alignItems: 'center', gap: 10, paddingVertical: 6, paddingLeft: 6, paddingRight: 14, borderRadius: 99, backgroundColor: colors.panel2, borderWidth: 1, borderColor: colors.line, marginBottom: 22 },
  pillText: { fontFamily: fonts.medium, fontSize: 12.5, color: colors.text2 },
  title: { fontFamily: fonts.black, fontSize: 32, lineHeight: 39, letterSpacing: -1, color: colors.text },
  features: { flexDirection: 'row', gap: 10, marginTop: 28 },
  feature: { flex: 1, alignItems: 'center', gap: 8, paddingVertical: 14, paddingHorizontal: 6, borderRadius: 16, backgroundColor: colors.panel, borderWidth: 1, borderColor: colors.line },
});
