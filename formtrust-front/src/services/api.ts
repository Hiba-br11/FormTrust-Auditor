import type { LoginResponse, Saisie, Stats } from '../types';

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true';
const API_URL = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '');

if (!USE_MOCK && !API_URL) {
  throw new Error('VITE_API_URL doit être configurée quand le mode mock est désactivé.');
}

// Ajoute le jeton de connexion à chaque appel.
function entetes(): Record<string, string> {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function erreurReponse(res: Response): Promise<Error> {
  let detail = '';
  try {
    const body = await res.json();
    detail = typeof body.detail === 'string' ? `: ${body.detail}` : '';
  } catch {
    // Certaines réponses d'erreur ne contiennent pas de JSON.
  }

  if (res.status === 401) {
    localStorage.removeItem('token');
    return new Error('Session expirée, veuillez vous reconnecter.');
  }
  if (res.status === 403) return new Error('Vous n\'avez pas les droits pour cette action.');
  return new Error(`Erreur ${res.status}${detail}`);
}

async function get<T>(route: string, mock: string): Promise<T> {
  const url = USE_MOCK ? `/mock/${mock}` : `${API_URL}${route}`;
  const res = await fetch(url, { headers: entetes() });
  if (!res.ok) throw await erreurReponse(res);
  return res.json();
}

export const getTop20 = () => get<Saisie[]>('/top20', 'top20.json');
export const getStats = () => get<Stats>('/stats', 'stats.json');

export async function connexion(email: string, mdp: string): Promise<LoginResponse> {
  if (USE_MOCK) {
    const data: LoginResponse = {
      token: 'factice',
      access_token: 'factice',
      token_type: 'bearer',
      role: 'Lecteur',
      email,
    };
    localStorage.setItem('token', data.token ?? data.access_token ?? 'factice');
    if (data.role) localStorage.setItem('role', data.role);
    if (data.email) localStorage.setItem('email', data.email);
    return data;
  }

  const res = await fetch(`${API_URL}/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, mot_de_passe: mdp }),
  });
  if (!res.ok) throw await erreurReponse(res);

  const data = await res.json() as LoginResponse;
  const token = data.token ?? data.access_token;
  if (!token) throw new Error('Le serveur n\'a pas renvoyé de token.');

  localStorage.setItem('token', token);
  if (data.role) localStorage.setItem('role', data.role);
  if (data.email) localStorage.setItem('email', data.email);
  return data;
}

export function deconnexion() {
  localStorage.removeItem('token');
  localStorage.removeItem('role');
  localStorage.removeItem('email');
}

export async function envoyerRevue(id: number, statut: string) {
  if (USE_MOCK) return { ok: true };
  const res = await fetch(`${API_URL}/revue/${id}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...entetes() },
    body: JSON.stringify({ statut }),
  });
  if (!res.ok) throw await erreurReponse(res);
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
  if (!res.ok) throw await erreurReponse(res);
  return res.json();
}

export async function exporterSaisies(): Promise<void> {
  const res = await fetch(`${API_URL}/export`, { headers: entetes() });
  if (!res.ok) throw await erreurReponse(res);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const lien = document.createElement('a');
  lien.href = url;
  lien.download = 'formtrust-export.csv';
  lien.click();
  URL.revokeObjectURL(url);
}