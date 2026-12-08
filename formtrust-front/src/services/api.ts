import type { Saisie, Stats } from '../types';

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true';
const API_URL = import.meta.env.VITE_API_URL;

// Ajoute le jeton de connexion à chaque appel
function entetes(): Record<string, string> {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function get<T>(route: string, mock: string): Promise<T> {
  const url = USE_MOCK ? `/mock/${mock}` : `${API_URL}${route}`;
  const res = await fetch(url, { headers: entetes() });
  if (!res.ok) throw new Error('Erreur ' + res.status);
  return res.json();
}

export const getTop20 = () => get<Saisie[]>('/top20', 'top20.json');
export const getStats = () => get<Stats>('/stats', 'stats.json');

export async function connexion(email: string, mdp: string) {
  if (USE_MOCK) {
    localStorage.setItem('token', 'factice');
    return;
  }
  const res = await fetch(`${API_URL}/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, mot_de_passe: mdp }),
  });
  if (!res.ok) throw new Error('Identifiants incorrects');
  const data = await res.json();
  localStorage.setItem('token', data.token);
}

export function deconnexion() {
  localStorage.removeItem('token');
}

export async function envoyerRevue(id: number, statut: string) {
  if (USE_MOCK) return { ok: true };
  const res = await fetch(`${API_URL}/revue/${id}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...entetes() },
    body: JSON.stringify({ statut }),
  });
  if (!res.ok) throw new Error('Erreur ' + res.status);
  return res.json();
}

export async function importerCsv(fichier: File) {
  if (USE_MOCK) return (await fetch('/mock/import.json')).json();
  const form = new FormData();
  form.append('fichier', fichier);
  const res = await fetch(`${API_URL}/import`, {
    method: 'POST',
    headers: entetes(),
    body: form,
  });
  if (!res.ok) throw new Error('Erreur ' + res.status);
  return res.json();
}