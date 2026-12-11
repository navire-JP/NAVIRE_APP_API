import React from 'react';
import { Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { Tabs, type BottomTabBarProps } from 'expo-router/js-tabs';
import { BlurTargetView, BlurView } from 'expo-blur';
import { LinearGradient } from 'expo-linear-gradient';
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

/**
 * Cibles du flou sur Android : expo-blur y floute une vue précise
 * (BlurTargetView). Chaque onglet est enveloppé dans la sienne, et le dock
 * floute celle de l'onglet affiché. Sur iOS et le web, le flou est natif.
 */
const targets = new Map<string, React.RefObject<React.ComponentRef<typeof View> | null>>();
function targetFor(key: string) {
  let r = targets.get(key);
  if (!r) { r = React.createRef<React.ComponentRef<typeof View> | null>(); targets.set(key, r); }
  return r;
}

/** Dock en verre transparent, flottant au-dessus du contenu qui défile dessous. */
function GlassTabBar({ state, emitter, navigateToTab }: BottomTabBarProps) {
  const insets = useSafeAreaInsets();
  const keyboard = useKeyboardVisible();
  if (keyboard) return null;
  const target = targetFor(state.routes[state.index].key);
  return (
    <View style={[s.wrap, { paddingBottom: Math.max(insets.bottom - 6, 10) }]} pointerEvents="box-none">
      <View style={s.shadow}>
      <View style={s.bar}>
        {Platform.OS === 'android'
          ? <BlurView key={state.routes[state.index].key} blurTarget={target} blurMethod="dimezisBlurViewSdk31Plus" intensity={42} tint="dark" style={StyleSheet.absoluteFill} />
          : <BlurView intensity={Platform.OS === 'ios' ? 30 : 24} tint="systemUltraThinMaterialDark" style={StyleSheet.absoluteFill} />}
        {/* reflet du verre : haut plus clair, fine arête lumineuse */}
        <LinearGradient pointerEvents="none" colors={['rgba(255,255,255,0.13)', 'rgba(255,255,255,0.03)', 'rgba(255,255,255,0.06)']} locations={[0, 0.55, 1]} style={StyleSheet.absoluteFill} />
        <View pointerEvents="none" style={s.edge} />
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
                <View style={[s.pill, focused && { backgroundColor: 'rgba(255,255,255,0.14)' }]}>
                  <Icon name={meta.icon} size={21} color={focused ? colors.text : 'rgba(255,255,255,0.62)'} />
                </View>
              )}
              <Text style={[s.label, { color: focused ? colors.text : 'rgba(255,255,255,0.5)' }]} numberOfLines={1}>{meta.label}</Text>
            </Pressable>
          );
        })}
      </View>
      </View>
    </View>
  );
}

export default function TabsLayout() {
  return (
    <Tabs
      tabBar={(props) => <GlassTabBar {...props} />}
      screenOptions={{ headerShown: false, sceneStyle: { backgroundColor: colors.bg } }}
      screenLayout={Platform.OS === 'android' ? ({ route, children }) => (
        <BlurTargetView ref={targetFor(route.key)} style={{ flex: 1, backgroundColor: colors.bg }}>{children}</BlurTargetView>
      ) : undefined}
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
  shadow: {
    borderRadius: 28,
    shadowColor: '#000', shadowOpacity: 0.35, shadowRadius: 22, shadowOffset: { width: 0, height: 10 },
  },
  bar: {
    flexDirection: 'row', height: 64, borderRadius: 28, overflow: 'hidden',
    borderWidth: StyleSheet.hairlineWidth * 2, borderColor: 'rgba(255,255,255,0.18)',
    backgroundColor: 'rgba(14,16,28,0.22)',
  },
  edge: { position: 'absolute', top: 0, left: 22, right: 22, height: 1, backgroundColor: 'rgba(255,255,255,0.28)' },
  item: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 3 },
  pill: { width: 44, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center' },
  center: { width: 44, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center', backgroundColor: '#fff' },
  label: { fontFamily: fonts.medium, fontSize: 10.5 },
});
