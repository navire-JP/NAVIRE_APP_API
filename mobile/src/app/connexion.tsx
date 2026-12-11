import React, { useRef, useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInputInstance, View } from 'react-native';
import { router } from 'expo-router';
import * as WebBrowser from 'expo-web-browser';
import * as Haptics from 'expo-haptics';
import { Image } from 'expo-image';
import { Screen } from '@/components/Screen';
import { Field } from '@/components/Field';
import { Button, Glow, IconButton, T } from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { LINKS } from '@/lib/config';
import { colors, fonts } from '@/theme';

/** Connexion, une colonne, comme connexion.html (email et mot de passe). */
export default function Connexion() {
  const { signIn } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pwd = useRef<TextInputInstance>(null);

  const submit = async () => {
    if (!email.trim() || !password) { setError('Renseigne ton email et ton mot de passe.'); return; }
    setLoading(true); setError(null);
    try {
      await signIn(email, password);
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {});
      if (router.canDismiss()) router.dismissAll();
      router.replace('/accueil');
    } catch (e: any) {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error).catch(() => {});
      setError(e?.message || 'Connexion impossible.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <Glow size={420} opacity={0.22} style={{ top: -180, right: -160 }} />
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={{ flex: 1 }}>
        <View style={s.top}>
          <IconButton name="close" onPress={() => router.back()} />
        </View>
        <ScrollView contentContainerStyle={s.wrap} keyboardShouldPersistTaps="handled">
          <Image source={require('../../assets/logo.png')} style={{ width: 44, height: 44, marginBottom: 20 }} />
          <T v="title">Content de te revoir</T>
          <T v="small" style={{ marginTop: 6, marginBottom: 28 }}>Connecte-toi pour retrouver tes cours, ta veille et NAVIRE AI.</T>

          <View style={{ gap: 16 }}>
            <Field
              label="Email"
              value={email}
              onChangeText={setEmail}
              placeholder="prenom@exemple.fr"
              keyboardType="email-address"
              autoCapitalize="none"
              autoComplete="email"
              textContentType="emailAddress"
              returnKeyType="next"
              onSubmitEditing={() => pwd.current?.focus()}
            />
            <Field
              ref={pwd}
              label="Mot de passe"
              secure
              value={password}
              onChangeText={setPassword}
              placeholder="••••••••"
              autoComplete="current-password"
              textContentType="password"
              returnKeyType="go"
              onSubmitEditing={submit}
            />
          </View>

          <Pressable onPress={() => router.push({ pathname: '/mot-de-passe', params: { email } })} hitSlop={8} style={{ alignSelf: 'flex-end', marginTop: 12 }}>
            <Text style={s.link}>Mot de passe oublié ?</Text>
          </Pressable>

          {error && <View style={s.error}><Text style={s.errorText}>{error}</Text></View>}

          <Button title="Se connecter" onPress={submit} loading={loading} style={{ marginTop: 22 }} />

          <View style={s.signup}>
            <T v="small">Pas encore de compte ?</T>
            <Pressable onPress={() => WebBrowser.openBrowserAsync(LINKS.register)} hitSlop={8}>
              <Text style={s.link}>Créer mon compte gratuit</Text>
            </Pressable>
          </View>
          <T v="caption" style={{ textAlign: 'center', color: colors.text4, marginTop: 18 }}>
            En te connectant, tu acceptes les conditions générales d'utilisation de NAVIRE.
          </T>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}

const s = StyleSheet.create({
  top: { paddingHorizontal: 16, paddingTop: 8, alignItems: 'flex-end' },
  wrap: { paddingHorizontal: 22, paddingTop: 12, paddingBottom: 40 },
  link: { color: colors.blue, fontFamily: fonts.medium, fontSize: 13 },
  error: { marginTop: 16, padding: 12, borderRadius: 12, backgroundColor: 'rgba(255,107,107,0.1)' },
  errorText: { color: colors.red, fontFamily: fonts.medium, fontSize: 13 },
  signup: { flexDirection: 'row', justifyContent: 'center', gap: 6, marginTop: 26, flexWrap: 'wrap' },
});
