import React from 'react';
import { Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { Tabs, type BottomTabBarProps } from 'expo-router/js-tabs';
import { BlurView } from 'expo-blur';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import * as Haptics from 'expo-haptics';
import { Icon, IconName } from '@/components/Icon';
import { colors, fonts } from '@/theme';
import { useKeyboardVisible } from '@/lib/useKeyboard';

const TABS: Record<string, { label: string; icon: IconName }> = {
  accueil: { label: 'Accueil', icon: 'home' },
  lib: { label: 'Lib', icon: 'book' },
  'navire-ai': { label: 'NAVIRE AI', icon: 'sparkle' },
  actus: { label: 'Actus', icon: 'news' },
  profil: { label: 'Profil', icon: 'user' },
};

/** Dock en verre en bas de l'écran (comme le dock de Lib sur grand écran). */
function GlassTabBar({ state, emitter, navigateToTab }: BottomTabBarProps) {
  const insets = useSafeAreaInsets();
  const keyboard = useKeyboardVisible();
  if (keyboard) return null;
  return (
    <View style={[s.wrap, { paddingBottom: Math.max(insets.bottom, 10) }]} pointerEvents="box-none">
      <View style={s.bar}>
        {Platform.OS === 'ios'
          ? <BlurView intensity={40} tint="dark" style={StyleSheet.absoluteFill} />
          : <View style={[StyleSheet.absoluteFill, { backgroundColor: 'rgba(20,21,31,0.96)' }]} />}
        {state.routes.map((route, index) => {
          const meta = TABS[route.name];
          if (!meta) return null;
          const focused = state.index === index;
          const center = route.name === 'navire-ai';
          const onPress = () => {
            const event = emitter.emit({ type: 'tabPress', target: route.key, canPreventDefault: true });
            if (!focused && !event.defaultPrevented) {
              Haptics.selectionAsync().catch(() => {});
              navigateToTab(route.key);
            }
          };
          return (
            <Pressable key={route.key} onPress={onPress} style={s.item} accessibilityRole="tab" accessibilityState={{ selected: focused }} accessibilityLabel={meta.label}>
              {center ? (
                <View style={[s.center, focused && { backgroundColor: colors.blue }]}>
                  <Icon name="sparkle" size={20} color={colors.ink} fill={colors.ink} strokeWidth={1.4} />
                </View>
              ) : (
                <View style={[s.pill, focused && { backgroundColor: colors.panel3 }]}>
                  <Icon name={meta.icon} size={21} color={focused ? colors.text : colors.text3} />
                </View>
              )}
              <Text style={[s.label, { color: focused ? colors.text : colors.text4 }]} numberOfLines={1}>{meta.label}</Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

export default function TabsLayout() {
  return (
    <Tabs
      tabBar={(props) => <GlassTabBar {...props} />}
      screenOptions={{ headerShown: false, sceneStyle: { backgroundColor: colors.bg } }}
    >
      <Tabs.Screen name="accueil" />
      <Tabs.Screen name="lib" />
      <Tabs.Screen name="navire-ai" />
      <Tabs.Screen name="actus" />
      <Tabs.Screen name="profil" />
    </Tabs>
  );
}

const s = StyleSheet.create({
  wrap: { position: 'absolute', left: 0, right: 0, bottom: 0, paddingHorizontal: 14 },
  bar: {
    flexDirection: 'row', height: 66, borderRadius: 24, overflow: 'hidden',
    borderWidth: 1, borderColor: colors.line2, backgroundColor: 'rgba(20,21,31,0.55)',
    shadowColor: '#000', shadowOpacity: 0.4, shadowRadius: 24, shadowOffset: { width: 0, height: 10 }, elevation: 12,
  },
  item: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 3 },
  pill: { width: 44, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center' },
  center: { width: 44, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center', backgroundColor: '#fff' },
  label: { fontFamily: fonts.medium, fontSize: 10.5 },
});
