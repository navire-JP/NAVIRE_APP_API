import React from 'react';
import { StyleProp, StyleSheet, Text, View, ViewStyle } from 'react-native';
import { router } from 'expo-router';
import { Edge, SafeAreaView } from 'react-native-safe-area-context';
import { LinearGradient } from 'expo-linear-gradient';
import { colors, fonts } from '@/theme';
import { IconButton } from './ui';

/** Fond NAVIRE : noir bleuté, léger halo bleu en haut de l'écran. */
export function Backdrop() {
  return (
    <LinearGradient
      pointerEvents="none"
      colors={['rgba(79,125,255,0.14)', 'rgba(79,125,255,0.03)', 'rgba(10,10,18,0)']}
      locations={[0, 0.35, 0.7]}
      start={{ x: 0.7, y: 0 }}
      end={{ x: 0.3, y: 1 }}
      style={StyleSheet.absoluteFill}
    />
  );
}

export function Screen({ children, edges = ['top'], style }: { children: React.ReactNode; edges?: Edge[]; style?: StyleProp<ViewStyle> }) {
  return (
    <View style={{ flex: 1, backgroundColor: colors.bg }}>
      <Backdrop />
      <SafeAreaView edges={edges} style={[{ flex: 1 }, style]}>{children}</SafeAreaView>
    </View>
  );
}

/** En-tête des écrans poussés : retour, titre (et sous-titre), action à droite. */
export function Header({ title, sub, right, onBack }: { title: string; sub?: string; right?: React.ReactNode; onBack?: () => void }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 14, paddingTop: 4, paddingBottom: 10 }}>
      <IconButton name="back" onPress={onBack ?? (() => (router.canGoBack() ? router.back() : router.replace('/accueil')))} />
      <View style={{ flex: 1 }}>
        <Text style={{ fontFamily: fonts.bold, fontSize: 18, letterSpacing: -0.3, color: colors.text }} numberOfLines={1}>{title}</Text>
        {!!sub && <Text style={{ fontFamily: fonts.regular, fontSize: 12, color: colors.text3, marginTop: 1 }} numberOfLines={1}>{sub}</Text>}
      </View>
      {right}
    </View>
  );
}
