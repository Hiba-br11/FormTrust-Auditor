import { useEffect, useState } from 'react';
import { Grid, Paper, Typography, Alert, CircularProgress, Stack } from '@mui/material';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, Legend,
  ResponsiveContainer, CartesianGrid, LabelList
} from 'recharts';
import { getStats } from '../services/api';
import type { Stats } from '../types';

function Kpi({ titre, valeur }: { titre: string; valeur: string }) {
  return (
    <Paper sx={{ p: 2, textAlign: 'center' }}>
      <Typography color="text.secondary">{titre}</Typography>
      <Typography variant="h4" sx={{ fontWeight: 600 }}>{valeur}</Typography>
    </Paper>
  );
}

const pourcent = (x: number) => `${Math.round(x * 100)} %`;
const tauxPourcent = (x: number) => `${x <= 1 ? Math.round(x * 100) : x} %`;

export default function Dashboard() {
  const [st, setSt] = useState<Stats | null>(null);
  const [erreur, setErreur] = useState('');

  useEffect(() => {
    getStats()
      .then(setSt)
      .catch(() => setErreur('Serveur indisponible, réessayez plus tard.'));
  }, []);

  if (erreur) return <Alert severity="error">{erreur}</Alert>;
  if (!st) return <CircularProgress />;

  const comparaison = [
    ...(st.precision20_regles === undefined ? [] : [{ systeme: 'Règles', precision: st.precision20_regles }]),
    ...(st.precision20_modele === undefined ? [] : [{ systeme: 'Modèle IA', precision: st.precision20_modele }]),
  ];
  const gain = st.precision20_regles !== undefined && st.precision20_modele !== undefined
    ? Math.round((st.precision20_modele - st.precision20_regles) * 100)
    : null;

  return (
    <Stack spacing={2}>
      <Typography variant="h5">Tableau de bord</Typography>

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, md: 4 }}><Kpi titre="Saisies analysées" valeur={String(st.total)} /></Grid>
        <Grid size={{ xs: 12, md: 4 }}><Kpi titre="Taux de doublons" valeur={tauxPourcent(st.taux_doublons)} /></Grid>
        <Grid size={{ xs: 12, md: 4 }}><Kpi titre="Taux de suspects" valeur={tauxPourcent(st.taux_suspects)} /></Grid>

        <Grid size={{ xs: 12, md: 6 }}>
          <Paper sx={{ p: 2, height: 340 }}>
            <Typography sx={{ fontWeight: 600 }}>Precision@20 : règles vs modèle IA</Typography>
            <Typography color="text.secondary" variant="body2">
              {gain === null
                ? 'Les métriques Precision@20 ne sont pas disponibles.'
                : `Le modèle trouve ${gain} points de plus que les règles parmi les 20 premières alertes`}
            </Typography>
            {comparaison.length > 0 ? (
              <ResponsiveContainer width="100%" height="80%">
                <BarChart data={comparaison} margin={{ top: 24 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="systeme" />
                  <YAxis domain={[0, 1]} tickFormatter={pourcent} />
                  <Tooltip formatter={(v) => typeof v === 'number' ? `${Math.round(v * 100)}%` : ''}/>
                  <Bar dataKey="precision" name="Precision@20" fill="#1976d2" radius={[6, 6, 0, 0]}>
                    <LabelList dataKey="precision" position="top"
                      formatter={(v) => typeof v === 'number' ? `${Math.round(v * 100)}%` : ''} />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <Typography sx={{ mt: 4 }} color="text.secondary">
                Aucune métrique Precision@20 disponible.
              </Typography>
            )}
          </Paper>
        </Grid>

        <Grid size={{ xs: 12, md: 6 }}>
          <Paper sx={{ p: 2, height: 340 }}>
            <Typography sx={{ fontWeight: 600 }}>Évolution par semaine</Typography>
            <Typography color="text.secondary" variant="body2">Nombre de saisies détectées</Typography>
            <ResponsiveContainer width="100%" height="80%">
              <LineChart data={st.par_semaine} margin={{ top: 24 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="semaine" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Legend />
                <Line dataKey="doublons" name="Doublons" stroke="#ed6c02" strokeWidth={2} />
                <Line dataKey="suspects" name="Suspects" stroke="#d32f2f" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
      </Grid>
    </Stack>
  );
}