import { useState } from 'react';
import Papa from 'papaparse';
import {
  Button, Table, TableHead, TableRow, TableCell, TableBody,
  TableContainer, Paper, Alert, Stack, Typography
} from '@mui/material';
import { importerCsv } from '../services/api';

const COLONNES_OBLIGATOIRES = ['id', 'nom', 'email', 'telephone'];

export default function Import() {
  const [fichier, setFichier] = useState<File | null>(null);
  const [lignes, setLignes] = useState<Record<string, string>[]>([]);
  const [message, setMessage] = useState('');
  const [erreur, setErreur] = useState('');

  const choisir = (f: File) => {
    setMessage(''); setErreur(''); setLignes([]); setFichier(null);
    Papa.parse<Record<string, string>>(f, {
      header: true,
      preview: 5,
      skipEmptyLines: true,
      complete: r => {
        const colonnes = r.meta.fields ?? [];
        const manquantes = COLONNES_OBLIGATOIRES.filter(c => !colonnes.includes(c));
        if (r.data.length === 0) return setErreur('Le fichier est vide.');
        if (manquantes.length) return setErreur('Colonnes manquantes : ' + manquantes.join(', '));
        setFichier(f);
        setLignes(r.data);
      },
      error: () => setErreur('Impossible de lire ce fichier.'),
    });
  };

  const envoyer = async () => {
    if (!fichier) return;
    try {
      const r = await importerCsv(fichier);
      setMessage(`${r.importees} saisies importées, ${r.erreurs} erreurs. L'analyse est lancée.`);
    } catch {
      setErreur('Serveur indisponible, réessayez plus tard.');
    }
  };

  const colonnes = lignes.length ? Object.keys(lignes[0]) : [];

  return (
    <Stack spacing={2}>
      <Typography variant="h5">Importer un fichier CSV</Typography>
      <Typography color="text.secondary">
        Colonnes obligatoires : {COLONNES_OBLIGATOIRES.join(', ')}
      </Typography>

      <Button variant="outlined" component="label" sx={{ alignSelf: 'flex-start' }}>
        Choisir un fichier
        <input hidden type="file" accept=".csv"
          onChange={e => e.target.files?.[0] && choisir(e.target.files[0])} />
      </Button>

      {fichier && <Typography>Fichier : {fichier.name} — aperçu des 5 premières lignes</Typography>}

      {colonnes.length > 0 && (
        <TableContainer component={Paper}>
          <Table size="small">
            <TableHead>
              <TableRow>{colonnes.map(c => <TableCell key={c}><b>{c}</b></TableCell>)}</TableRow>
            </TableHead>
            <TableBody>
              {lignes.map((l, i) => (
                <TableRow key={i}>{colonnes.map(c => <TableCell key={c}>{l[c]}</TableCell>)}</TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}

      <Button variant="contained" disabled={!fichier} onClick={envoyer} sx={{ alignSelf: 'flex-start' }}>
        Lancer l'analyse
      </Button>

      {erreur && <Alert severity="error">{erreur}</Alert>}
      {message && <Alert severity="success">{message}</Alert>}
    </Stack>
  );
}