import React from 'react';
import { StyleProp, StyleSheet, View, ViewStyle } from 'react-native';
import { Edge, SafeAreaView } from 'react-native-safe-area-context';
import { LinearGradient } from 'expo-linear-gradient';
import { colors } from '@/theme';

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
