import { useEffect, useState } from 'react';
import {
  Card, CardContent, Typography, Button, Stack,
  LinearProgress, Alert, CircularProgress
} from '@mui/material';
import { getTop20, envoyerRevue } from '../services/api';
import type { Saisie } from '../types';
import ScoreBadge from '../components/ScoreBadge';

export default function Revue() {
  const [liste, setListe] = useState<Saisie[]>([]);
  const [index, setIndex] = useState(0);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState('');
  const [compteur, setCompteur] = useState({ doublon: 0, suspect: 0, legitime: 0 });

  useEffect(() => {
    getTop20()
      .then(d => setListe(d.filter(s => s.statut === 'a_revoir')))
      .catch(() => setErreur('Serveur indisponible, réessayez plus tard.'))
      .finally(() => setChargement(false));
  }, []);

  const decider = async (statut: 'doublon' | 'suspect' | 'legitime') => {
    try {
      await envoyerRevue(liste[index].id, statut);
      setCompteur(previous => ({
        ...previous,
        [statut]: previous[statut] + 1,
      }));
      setIndex(previous => previous + 1);
    } catch {
      setErreur("La décision n'a pas pu être enregistrée.");
    }
  };

  if (chargement) return <CircularProgress />;
  if (erreur) return <Alert severity="error">{erreur}</Alert>;
  if (liste.length === 0) return <Alert severity="info">Aucune saisie à revoir.</Alert>;

  const s = liste[index];
  if (!s) {
    return (
      <Stack spacing={2} sx={{ maxWidth: 600 }}>
        <Alert severity="success">Revue terminée : {liste.length} saisies traitées.</Alert>
        <Typography>
          Doublons : {compteur.doublon} · Suspects : {compteur.suspect} · Légitimes : {compteur.legitime}
        </Typography>
        <Button variant="outlined" onClick={() => { setIndex(0); setCompteur({ doublon: 0, suspect: 0, legitime: 0 }); }}>
          Recommencer
        </Button>
      </Stack>
    );
  }

  return (
    <Stack spacing={2} sx={{ maxWidth: 600 }}>
      <Typography variant="h5">File de revue</Typography>
      <LinearProgress variant="determinate" value={(index / liste.length) * 100} />
      <Typography color="text.secondary">Saisie {index + 1} sur {liste.length}</Typography>

      <Card>
        <CardContent>
          <Stack direction="row" sx={{ alignItems: 'center', gap: 1 }}>
            <Typography variant="h6">{s.nom}</Typography>
            <ScoreBadge score={s.score} />
          </Stack>
          <Typography color="text.secondary">{s.email} · {s.telephone}</Typography>
          <Typography sx={{ mt: 2 }}><b>Pourquoi cette alerte :</b></Typography>
          <ul>{s.raisons.map(r => <li key={r}>{r}</li>)}</ul>
        </CardContent>
      </Card>

      <Stack direction="row" sx={{ gap: 2, flexWrap: 'wrap' }}>
        <Button variant="contained" color="warning" onClick={() => decider('doublon')}>Doublon</Button>
        <Button variant="contained" color="error" onClick={() => decider('suspect')}>Suspect</Button>
        <Button variant="contained" color="success" onClick={() => decider('legitime')}>Légitime</Button>
      </Stack>
    </Stack>
  );
}