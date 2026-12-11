import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import Login from './pages/Login';
import Import from './pages/Import';
import Top20 from './pages/Top20';
import Revue from './pages/Revue';
import Dashboard from './pages/Dashboard';

function RevueAutorisee() {
  return localStorage.getItem('role') === 'Lecteur'
    ? <Navigate to="/top20" replace />
    : <Revue />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<Layout />}>
          <Route path="/import" element={<Import />} />
          <Route path="/top20" element={<Top20 />} />
          <Route path="/revue" element={<RevueAutorisee />} />
          <Route path="/dashboard" element={<Dashboard />} />
        </Route>
        <Route path="*" element={<Navigate to="/login" />} />
      </Routes>
    </BrowserRouter>
  );
}