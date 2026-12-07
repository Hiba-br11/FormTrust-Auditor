import type { Saisie, Stats } from '../types';

const USE_MOCK = true;                   
const API_URL = 'http://localhost:8000';  

async function get<T>(route: string, mock: string): Promise<T> {
  const url = USE_MOCK ? `/mock/${mock}` : `${API_URL}${route}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Erreur ' + res.status);
  return res.json();
}

export const getTop20 = () => get<Saisie[]>('/top20', 'top20.json');
export const getStats = () => get<Stats>('/stats', 'stats.json');

export async function envoyerRevue(id: number, statut: string) {
  if (USE_MOCK) return { ok: true };
  const res = await fetch(`${API_URL}/revue/${id}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ statut }),
  });
  return res.json();
}

export async function importerCsv(fichier: File) {
  if (USE_MOCK) return (await fetch('/mock/import.json')).json();
  const form = new FormData();
  form.append('fichier', fichier);
  const res = await fetch(`${API_URL}/import`, { method: 'POST', body: form });
  return res.json();
}