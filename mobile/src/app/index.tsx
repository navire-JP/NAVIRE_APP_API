import { Redirect } from 'expo-router';
import { useAuth } from '@/lib/auth';

export default function Index() {
  const { user, guest } = useAuth();
  if (user || guest) return <Redirect href="/accueil" />;
  return <Redirect href="/bienvenue" />;
}
