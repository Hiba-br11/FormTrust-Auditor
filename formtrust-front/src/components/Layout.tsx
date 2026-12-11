import { AppBar, Toolbar, Typography, Button, Container } from '@mui/material';
import { Link, Outlet, Navigate, useNavigate } from 'react-router-dom';
import { deconnexion, exporterSaisies } from '../services/api';

export default function Layout() {
  const navigate = useNavigate();

  // Pas connecté : retour à la page de connexion
  if (!localStorage.getItem('token')) return <Navigate to="/login" />;

  const role = localStorage.getItem('role');

  const quitter = () => {
    deconnexion();
    navigate('/login');
  };

  const telechargerExport = async () => {
    try {
      await exporterSaisies();
    } catch {
      window.alert('L’export n’a pas pu être téléchargé.');
    }
  };

  return (
    <>
      <AppBar position="static">
        <Toolbar sx={{ flexWrap: 'wrap', gap: 1 }}>
          <Typography variant="h6" sx={{ flexGrow: 1, width: { xs: '100%', sm: 'auto' } }}>
            FormTrust Auditor
          </Typography>
          <Button color="inherit" component={Link} to="/import">Import</Button>
          <Button color="inherit" component={Link} to="/top20">Top 20</Button>
          {role !== 'Lecteur' && (
            <Button color="inherit" component={Link} to="/revue">Revue</Button>
          )}
          <Button color="inherit" component={Link} to="/dashboard">Tableau de bord</Button>
          <Button color="inherit" onClick={telechargerExport}>Exporter</Button>
          <Button color="inherit" variant="outlined" onClick={quitter}>Déconnexion</Button>
        </Toolbar>
      </AppBar>
      <Container sx={{ py: 3 }}>
        <Outlet />
      </Container>
    </>
  );
}