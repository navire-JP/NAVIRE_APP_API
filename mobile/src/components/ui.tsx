import React from 'react';
import {
  ActivityIndicator, Pressable, ScrollView, StyleProp, StyleSheet, Text, TextProps, TextStyle, View, ViewStyle,
} from 'react-native';
import { Image } from 'expo-image';
import Svg, { Defs, RadialGradient, Rect, Stop } from 'react-native-svg';
import * as Haptics from 'expo-haptics';
import { colors, fonts, radius } from '@/theme';
import { initials } from '@/lib/format';
import { Icon, IconName } from './Icon';

/* ------------------------------------------------------------------ Texte */

type Variant = 'display' | 'title' | 'h2' | 'h3' | 'body' | 'small' | 'caption' | 'mono' | 'label';

const variants: Record<Variant, TextStyle> = {
  display: { fontFamily: fonts.black, fontSize: 30, letterSpacing: -0.8, lineHeight: 36, color: colors.text },
  title: { fontFamily: fonts.bold, fontSize: 24, letterSpacing: -0.5, lineHeight: 30, color: colors.text },
  h2: { fontFamily: fonts.bold, fontSize: 18, letterSpacing: -0.3, lineHeight: 24, color: colors.text },
  h3: { fontFamily: fonts.semibold, fontSize: 15.5, letterSpacing: -0.2, lineHeight: 21, color: colors.text },
  body: { fontFamily: fonts.regular, fontSize: 14.5, lineHeight: 22, color: colors.text2 },
  small: { fontFamily: fonts.regular, fontSize: 13, lineHeight: 19, color: colors.text3 },
  caption: { fontFamily: fonts.medium, fontSize: 11.5, lineHeight: 16, color: colors.text3 },
  mono: { fontFamily: fonts.mono, fontSize: 11, letterSpacing: 0.4, color: colors.text3 },
  label: { fontFamily: fonts.semibold, fontSize: 10.5, letterSpacing: 1.1, textTransform: 'uppercase', color: colors.text4 },
};

export function T({ v = 'body', style, ...rest }: TextProps & { v?: Variant }) {
  return <Text {...rest} style={[variants[v], style]} />;
}

/* ------------------------------------------------------------------ Carte */

/** Halo bleu flou dans un coin, comme les encarts de Lib et Prépa. */
export function Glow({ size = 180, opacity = 0.22, style }: { size?: number; opacity?: number; style?: StyleProp<ViewStyle> }) {
  const id = React.useId().replace(/:/g, '');
  return (
    <View pointerEvents="none" style={[{ position: 'absolute', top: -size / 2.4, right: -size / 2.6, width: size, height: size }, style]}>
      <Svg width={size} height={size}>
        <Defs>
          <RadialGradient id={id} cx="50%" cy="50%" r="50%">
            <Stop offset="0%" stopColor={colors.blueDeep} stopOpacity={opacity} />
            <Stop offset="100%" stopColor={colors.blueDeep} stopOpacity={0} />
          </RadialGradient>
        </Defs>
        <Rect width={size} height={size} fill={`url(#${id})`} />
      </Svg>
    </View>
  );
}

export function Card({ children, style, onPress, glow = true, padded = true }: {
  children: React.ReactNode; style?: StyleProp<ViewStyle>; onPress?: () => void; glow?: boolean; padded?: boolean;
}) {
  const inner = (
    <>
      {glow && <Glow />}
      {children}
    </>
  );
  if (onPress) {
    return (
      <Pressable
        onPress={onPress}
        style={({ pressed }) => [s.card, padded && s.cardPad, pressed && { opacity: 0.82, transform: [{ scale: 0.99 }] }, style]}
      >
        {inner}
      </Pressable>
    );
  }
  return <View style={[s.card, padded && s.cardPad, style]}>{inner}</View>;
}

/* ------------------------------------------------------------------ Boutons */

export function Button({ title, onPress, variant = 'primary', icon, loading, disabled, style, small, color }: {
  title: string; onPress?: () => void; variant?: 'primary' | 'ghost' | 'blue' | 'outline'; icon?: IconName;
  loading?: boolean; disabled?: boolean; style?: StyleProp<ViewStyle>; small?: boolean;
  /** Couleur du texte, quand le fond est changé par `style` (lecteur sur fond papier). */
  color?: string;
}) {
  const bg = variant === 'primary' ? '#fff' : variant === 'blue' ? colors.blue : variant === 'ghost' ? colors.panel2 : 'transparent';
  const fg = color ?? (variant === 'primary' || variant === 'blue' ? colors.ink : colors.text);
  return (
    <Pressable
      disabled={disabled || loading}
      onPress={() => { Haptics.selectionAsync().catch(() => {}); onPress?.(); }}
      style={({ pressed }) => [
        s.btn, small && s.btnSmall, { backgroundColor: bg },
        variant === 'outline' && { borderWidth: 1, borderColor: colors.line2 },
        (disabled || loading) && { opacity: 0.5 },
        pressed && { transform: [{ scale: 0.97 }], opacity: 0.9 },
        style,
      ]}
    >
      {loading ? <ActivityIndicator color={fg} size="small" /> : (
        <>
          {icon && <Icon name={icon} size={small ? 15 : 17} color={fg} />}
          <Text style={[s.btnText, small && { fontSize: 13 }, { color: fg }]}>{title}</Text>
        </>
      )}
    </Pressable>
  );
}

export function IconButton({ name, onPress, size = 38, color = colors.text, style, active }: {
  name: IconName; onPress?: () => void; size?: number; color?: string; style?: StyleProp<ViewStyle>; active?: boolean;
}) {
  return (
    <Pressable
      hitSlop={8}
      onPress={() => { Haptics.selectionAsync().catch(() => {}); onPress?.(); }}
      style={({ pressed }) => [
        { width: size, height: size, borderRadius: size / 2, alignItems: 'center', justifyContent: 'center', backgroundColor: active ? colors.blueSoft : colors.panel2 },
        pressed && { opacity: 0.6 },
        style,
      ]}
    >
      <Icon name={name} size={size * 0.47} color={active ? colors.blue : color} />
    </Pressable>
  );
}

/* ------------------------------------------------------------------ Pastilles */

export function Tag({ label, tone = 'blue', style }: { label: string; tone?: 'blue' | 'neutral' | 'solid' | 'white' | string; style?: StyleProp<ViewStyle> }) {
  const presets: Record<string, [string, string]> = {
    blue: [colors.blueSoft, colors.blue],
    neutral: [colors.panel2, colors.text2],
    solid: [colors.blue, colors.ink],
    white: ['#fff', colors.ink],
  };
  const [bg, fg] = presets[tone] ?? [hexA(tone, 0.13), tone];
  return (
    <View style={[s.tag, { backgroundColor: bg }, style]}>
      <Text style={[s.tagText, { color: fg }]} numberOfLines={1}>{label}</Text>
    </View>
  );
}

function hexA(hex: string, a: number) {
  const h = hex.replace('#', '');
  if (h.length !== 6) return colors.panel2;
  const n = parseInt(h, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}

export function Chips<K extends string>({ items, value, onChange, style }: {
  items: { key: K; label: string; count?: number }[]; value: K; onChange: (k: K) => void; style?: StyleProp<ViewStyle>;
}) {
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={[{ gap: 8, paddingHorizontal: 20 }, style]}>
      {items.map((it) => {
        const on = it.key === value;
        return (
          <Pressable
            key={it.key}
            onPress={() => { Haptics.selectionAsync().catch(() => {}); onChange(it.key); }}
            style={[s.chip, on && s.chipOn]}
          >
            <Text style={[s.chipText, on && { color: colors.ink }]}>{it.label}</Text>
            {it.count != null && <Text style={[s.chipCount, on && { color: 'rgba(10,10,18,0.55)' }]}>{it.count}</Text>}
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

/** Onglets soulignés (fil de l'accueil : Pour toi / Posts / Veille…). */
export function Tabs<K extends string>({ items, value, onChange }: { items: { key: K; label: string }[]; value: K; onChange: (k: K) => void }) {
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingHorizontal: 20, gap: 22 }}>
      {items.map((it) => {
        const on = it.key === value;
        return (
          <Pressable key={it.key} onPress={() => { Haptics.selectionAsync().catch(() => {}); onChange(it.key); }} style={{ paddingVertical: 10 }}>
            <Text style={{ fontFamily: on ? fonts.semibold : fonts.medium, fontSize: 14, color: on ? colors.text : colors.text3 }}>{it.label}</Text>
            <View style={{ height: 2, borderRadius: 2, marginTop: 8, backgroundColor: on ? colors.blue : 'transparent' }} />
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

/* ------------------------------------------------------------------ Avatar */

export function Avatar({ uri, name, size = 40, ring }: { uri?: string | null; name?: string | null; size?: number; ring?: boolean }) {
  const st = { width: size, height: size, borderRadius: size / 2 };
  return (
    <View style={[st, { backgroundColor: colors.panel3, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
      ring && { borderWidth: 1.5, borderColor: colors.blueLine }]}
    >
      {uri ? <Image source={{ uri }} style={st} contentFit="cover" transition={200} /> : (
        <Text style={{ color: colors.text2, fontFamily: fonts.semibold, fontSize: size * 0.4 }}>{initials(name)}</Text>
      )}
    </View>
  );
}

/* ------------------------------------------------------------------ États */

export function Loader({ label }: { label?: string }) {
  return (
    <View style={s.center}>
      <ActivityIndicator color={colors.blue} />
      {label ? <T v="small" style={{ marginTop: 12 }}>{label}</T> : null}
    </View>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <View style={s.center}>
      <View style={s.stateIcon}><Icon name="close" color={colors.red} /></View>
      <T v="h3" style={{ textAlign: 'center' }}>Oups</T>
      <T v="small" style={{ textAlign: 'center', marginTop: 4, maxWidth: 280 }}>{message}</T>
      {onRetry && <Button title="Réessayer" variant="ghost" small onPress={onRetry} style={{ marginTop: 16 }} />}
    </View>
  );
}

export function Empty({ icon = 'sparkle', title, text, action }: { icon?: IconName; title: string; text?: string; action?: React.ReactNode }) {
  return (
    <View style={[s.center, { paddingVertical: 48 }]}>
      <View style={s.stateIcon}><Icon name={icon} color={colors.blue} /></View>
      <T v="h3" style={{ textAlign: 'center' }}>{title}</T>
      {text ? <T v="small" style={{ textAlign: 'center', marginTop: 4, maxWidth: 290 }}>{text}</T> : null}
      {action}
    </View>
  );
}

export function Skeleton({ h = 16, w = '100%', r = 8, style }: { h?: number; w?: number | `${number}%`; r?: number; style?: StyleProp<ViewStyle> }) {
  return <View style={[{ height: h, width: w, borderRadius: r, backgroundColor: colors.panel2 }, style]} />;
}

export function SectionTitle({ title, action, onAction }: { title: string; action?: string; onAction?: () => void }) {
  return (
    <View style={s.section}>
      <T v="label">{title}</T>
      {action && (
        <Pressable onPress={onAction} hitSlop={10} style={{ flexDirection: 'row', alignItems: 'center', gap: 2 }}>
          <Text style={{ color: colors.blue, fontFamily: fonts.medium, fontSize: 12.5 }}>{action}</Text>
          <Icon name="chevron" size={14} color={colors.blue} />
        </Pressable>
      )}
    </View>
  );
}

export function ProgressBar({ value, style }: { value: number; style?: StyleProp<ViewStyle> }) {
  const pct = Math.max(0, Math.min(1, value));
  return (
    <View style={[{ height: 4, borderRadius: 9, backgroundColor: colors.panel2, overflow: 'hidden' }, style]}>
      <View style={{ width: `${pct * 100}%`, height: '100%', borderRadius: 9, backgroundColor: colors.blue }} />
    </View>
  );
}

const s = StyleSheet.create({
  card: { borderRadius: radius.lg, backgroundColor: colors.panel, borderWidth: 1, borderColor: colors.line, overflow: 'hidden' },
  cardPad: { padding: 16 },
  btn: { height: 46, paddingHorizontal: 20, borderRadius: radius.pill, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8 },
  btnSmall: { height: 36, paddingHorizontal: 16 },
  btnText: { fontFamily: fonts.semibold, fontSize: 14.5 },
  tag: { alignSelf: 'flex-start', paddingHorizontal: 9, paddingVertical: 3, borderRadius: radius.pill },
  tagText: { fontFamily: fonts.monoBold, fontSize: 10.5, letterSpacing: 0.3 },
  chip: { flexDirection: 'row', alignItems: 'center', gap: 6, height: 34, paddingHorizontal: 14, borderRadius: radius.pill, backgroundColor: colors.panel2 },
  chipOn: { backgroundColor: '#fff' },
  chipText: { fontFamily: fonts.medium, fontSize: 13, color: colors.text2 },
  chipCount: { fontFamily: fonts.mono, fontSize: 10.5, color: colors.text4 },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24 },
  stateIcon: { width: 48, height: 48, borderRadius: 24, backgroundColor: colors.panel2, alignItems: 'center', justifyContent: 'center', marginBottom: 14 },
  section: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: 20, marginTop: 26, marginBottom: 10 },
});
