// Structure Générale de l'app(partie commune de toutes les pages)

import { AppBar, Toolbar, Typography, Button, Container } from '@mui/material';
import { Link, Outlet } from 'react-router-dom';

export default function Layout() {
  return (
    <>
      <AppBar position="static">
        <Toolbar sx={{ flexWrap: 'wrap', gap: 1 }}>
          <Typography variant="h6" sx={{ flexGrow: 1, width: { xs: '100%', sm: 'auto' } }}>FormTrust Auditor</Typography>
          <Button color="inherit" component={Link} to="/import">Import</Button>
          <Button color="inherit" component={Link} to="/top20">Top 20</Button>
          <Button color="inherit" component={Link} to="/revue">Revue</Button>
          <Button color="inherit" component={Link} to="/dashboard">Tableau de bord</Button>
        </Toolbar>
      </AppBar>
      <Container sx={{ py: 3 }}>
        <Outlet />
      </Container>
    </>
  );
}