import { useState } from 'react';
import { Box, TextField, Button, Typography, Paper, Alert } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { connexion } from '../services/api';

export default function Login() {
  const [email, setEmail] = useState('');
  const [mdp, setMdp] = useState('');
  const [erreur, setErreur] = useState('');
  const navigate = useNavigate();

  // lorsque user soumet form
 const valider = async (e: React.FormEvent) => {
  e.preventDefault();
  if (!email || !mdp) {
    setErreur('Veuillez saisir votre email et votre mot de passe.');
    return;
  }
  try {
    await connexion(email, mdp);
    navigate('/top20');
  } catch {
    setErreur('Email ou mot de passe incorrect.');
  }
};

  return (
    <Box sx={{ display: 'grid', placeItems: 'center', minHeight: '100vh', p: 2, bgcolor: '#f5f7fa' }}>
      <Paper component="form" onSubmit={valider} sx={{ p: 4, width: '100%', maxWidth: 380 }}>
        <Typography variant="h5" gutterBottom>FormTrust Auditor</Typography>
        <Typography color="text.secondary" sx={{ mb: 2 }}>Connectez-vous pour continuer</Typography>
        {erreur && <Alert severity="error" sx={{ mb: 1 }}>{erreur}</Alert>}
        <TextField label="Email" type="email" fullWidth margin="normal"
          value={email} onChange={e => setEmail(e.target.value)} />
        <TextField label="Mot de passe" type="password" fullWidth margin="normal"
          value={mdp} onChange={e => setMdp(e.target.value)} />
        <Button type="submit" variant="contained" fullWidth sx={{ mt: 2 }}>Se connecter</Button>
      </Paper>
    </Box>
  );
}