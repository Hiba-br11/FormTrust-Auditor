export type Saisie = {
  id: number;
  nom: string;
  email: string;
  telephone: string;
  score: number;
  raisons: string[];
  statut?: 'doublon' | 'suspect' | 'legitime' | 'a_revoir';
};

export type Stats = {
  total: number;
  taux_doublons: number;
  taux_suspects: number;
  precision20_regles: number;
  precision20_modele: number;
  par_semaine: { semaine: string; doublons: number; suspects: number }[];
};