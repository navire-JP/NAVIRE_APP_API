import React, { useState } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { Screen } from '@/components/Screen';
import { Field } from '@/components/Field';
import { Button, IconButton, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { colors, fonts } from '@/theme';

/** Mot de passe oublié : code à 6 chiffres par email, puis nouveau mot de passe (connecté dans la foulée). */
export default function MotDePasse() {
  const params = useLocalSearchParams<{ email?: string }>();
  const { signInWithToken } = useAuth();
  const [step, setStep] = useState<'email' | 'code'>('email');
  const [email, setEmail] = useState(params.email ?? '');
  const [code, setCode] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const sendCode = async () => {
    setLoading(true); setError(null);
    try {
      await api('/auth/password/forgot', { method: 'POST', body: { email: email.trim().toLowerCase() }, auth: false });
      setInfo(`Si un compte existe pour ${email.trim()}, un code vient de partir par email.`);
      setStep('code');
    } catch (e: any) { setError(e?.message); } finally { setLoading(false); }
  };

  const reset = async () => {
    setLoading(true); setError(null);
    try {
      const res = await api<{ access_token: string }>('/auth/password/reset', {
        method: 'POST', auth: false,
        body: { email: email.trim().toLowerCase(), code: code.trim(), new_password: password },
      });
      await signInWithToken(res.access_token);
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {});
      if (router.canDismiss()) router.dismissAll();
      router.replace('/accueil');
    } catch (e: any) { setError(e?.message); } finally { setLoading(false); }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={{ flex: 1 }}>
        <View style={{ paddingHorizontal: 16, paddingTop: 8, alignItems: 'flex-start' }}>
          <IconButton name="back" onPress={() => router.back()} />
        </View>
        <ScrollView contentContainerStyle={{ padding: 22 }} keyboardShouldPersistTaps="handled">
          <T v="title">Mot de passe oublié</T>
          <T v="small" style={{ marginTop: 6, marginBottom: 26 }}>
            {step === 'email' ? 'On t\'envoie un code à 6 chiffres pour choisir un nouveau mot de passe.' : info}
          </T>
          {step === 'email' ? (
            <View style={{ gap: 18 }}>
              <Field label="Email" value={email} onChangeText={setEmail} keyboardType="email-address" autoCapitalize="none" autoComplete="email" placeholder="prenom@exemple.fr" />
              <Button title="Recevoir le code" onPress={sendCode} loading={loading} disabled={!email.includes('@')} />
            </View>
          ) : (
            <View style={{ gap: 16 }}>
              <Field label="Code reçu" value={code} onChangeText={setCode} keyboardType="number-pad" maxLength={10} placeholder="123456" autoComplete="one-time-code" textContentType="oneTimeCode" />
              <Field label="Nouveau mot de passe" secure value={password} onChangeText={setPassword} placeholder="8 caractères minimum" autoComplete="new-password" textContentType="newPassword" />
              <Button title="Changer et me connecter" onPress={reset} loading={loading} disabled={code.length < 4 || password.length < 8} style={{ marginTop: 6 }} />
              <Button title="Renvoyer un code" variant="ghost" small onPress={sendCode} />
            </View>
          )}
          {error && <View style={s.error}><Text style={s.errorText}>{error}</Text></View>}
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}

const s = StyleSheet.create({
  error: { marginTop: 18, padding: 12, borderRadius: 12, backgroundColor: 'rgba(255,107,107,0.1)' },
  errorText: { color: colors.red, fontFamily: fonts.medium, fontSize: 13 },
});
