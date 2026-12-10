import { useEffect, useState } from 'react';
import {
  Table, TableHead, TableRow, TableCell, TableBody, TableContainer,
  Paper, Chip, Stack, Typography, Alert, CircularProgress
} from '@mui/material';
import { getTop20 } from '../services/api';
import type { Saisie } from '../types';
import ScoreBadge from '../components/ScoreBadge';
const cacherMobile = { display: { xs: 'none', md: 'table-cell' } };

export default function Top20() {
  const [data, setData] = useState<Saisie[]>([]);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState('');

  useEffect(() => {
    getTop20()
      .then(d => setData([...d].sort((a, b) => b.score - a.score)))
      .catch(() => setErreur('Serveur indisponible, réessayez plus tard.'))
      .finally(() => setChargement(false));
  }, []);

  if (chargement) return <CircularProgress />;
  if (erreur) return <Alert severity="error">{erreur}</Alert>;

  return (
    <Stack spacing={2}>
      <Typography variant="h5">Les 20 saisies les plus suspectes</Typography>
      <Typography color="text.secondary">
        Score de 0 à 100 : rouge = à vérifier en priorité, orange = douteux, vert = faible risque.
      </Typography>
      <TableContainer component={Paper}>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell><b>#</b></TableCell>
              <TableCell><b>Nom</b></TableCell>
              <TableCell sx={cacherMobile}><b>Email</b></TableCell>
              <TableCell sx={cacherMobile}><b>Téléphone</b></TableCell>
              <TableCell><b>Score</b></TableCell>
              <TableCell><b>Raisons</b></TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {data.map((s, i) => (
              <TableRow key={s.id} hover>
                <TableCell>{i + 1}</TableCell>
                <TableCell>{s.nom}</TableCell>
                <TableCell sx={cacherMobile}>{s.email}</TableCell>
                <TableCell sx={cacherMobile}>{s.telephone}</TableCell>
                <TableCell><ScoreBadge score={s.score} /></TableCell>
                <TableCell>
                  <Stack direction="row" sx={{ gap: 1, flexWrap: 'wrap' }}>
                    {s.raisons.map(r => <Chip key={r} label={r} variant="outlined" size="small" />)}
                  </Stack>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
    </Stack>
  );
}