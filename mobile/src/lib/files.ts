import * as DocumentPicker from 'expo-document-picker';
import { Platform } from 'react-native';
import { api } from './api';

/** Choisit un PDF sur le téléphone et l'envoie dans « Mes fichiers » (POST /files/upload). */
export async function pickAndUploadPdf(): Promise<boolean> {
  const res = await DocumentPicker.getDocumentAsync({ type: 'application/pdf', copyToCacheDirectory: true, multiple: false });
  if (res.canceled || !res.assets?.length) return false;
  const a = res.assets[0];
  const form = new FormData();
  if (Platform.OS === 'web' && a.file) form.append('file', a.file);
  else form.append('file', { uri: a.uri, name: a.name || 'document.pdf', type: a.mimeType || 'application/pdf' } as any);
  await api('/files/upload', { method: 'POST', body: form, timeoutMs: 120000 });
  return true;
}

export const fmtSize = (b?: number) => (!b ? '' : b > 1e6 ? `${(b / 1e6).toFixed(1)} Mo` : `${Math.max(1, Math.round(b / 1e3))} Ko`);
