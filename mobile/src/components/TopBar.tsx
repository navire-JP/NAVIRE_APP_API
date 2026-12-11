import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Image } from 'expo-image';
import { router } from 'expo-router';
import { useAuth } from '@/lib/auth';
import { planLabel } from '@/lib/format';
import { colors, fonts } from '@/theme';
import { Avatar } from './ui';

/** Header du site en version téléphone : logo NAVIRE à gauche, badge profil à droite (photo, Elo, offre). */
export function TopBar({ elo, rank }: { elo?: number; rank?: number }) {
  const { user, guest } = useAuth();
  return (
    <View style={s.bar}>
      <View style={s.brand}>
        <Image source={require('../../assets/logo.png')} style={{ width: 26, height: 26 }} />
        <Text style={s.name}>NAVIRE</Text>
      </View>
      {user ? (
        <Pressable onPress={() => router.navigate('/profil')} style={s.badge} hitSlop={6}>
          <View style={{ alignItems: 'flex-end', gap: 3 }}>
            <View style={{ flexDirection: 'row', gap: 4 }}>
              <View style={s.pill}><Text style={s.pillText}>{elo ?? user.score ?? 0} elo</Text></View>
              <View style={s.pill}><Text style={s.pillText}>{planLabel(user.plan)}</Text></View>
            </View>
            {rank ? <Text style={s.rank}>#{rank} rang</Text> : null}
          </View>
          <Avatar uri={user.avatar_url} name={user.username} size={36} />
        </Pressable>
      ) : guest ? (
        <Pressable onPress={() => router.push('/connexion')} style={s.login} hitSlop={6}>
          <Text style={s.loginText}>Se connecter</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  bar: { height: 56, paddingHorizontal: 20, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  brand: { flexDirection: 'row', alignItems: 'center', gap: 9 },
  name: { fontFamily: fonts.bold, fontSize: 19, color: colors.text, letterSpacing: -0.4 },
  badge: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  pill: { backgroundColor: '#fff', borderRadius: 99, paddingHorizontal: 7, paddingVertical: 1.5 },
  pillText: { fontFamily: fonts.monoBold, fontSize: 10, color: colors.ink },
  rank: { fontFamily: fonts.mono, fontSize: 9.5, letterSpacing: 0.8, color: colors.text4, textTransform: 'uppercase' },
  login: { height: 34, paddingHorizontal: 14, borderRadius: 99, backgroundColor: '#fff', justifyContent: 'center' },
  loginText: { fontFamily: fonts.semibold, fontSize: 13, color: colors.ink },
});
