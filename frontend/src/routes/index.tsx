import { Suspense } from 'react';
import { Route, Routes } from 'react-router-dom';
import DashboardPage from '../pages/DashboardPage';

const AppRoutes = () => (
  <Suspense fallback={<div>Loading...</div>}>
    <Routes>
      <Route path="/" element={<DashboardPage />} />
    </Routes>
  </Suspense>
);

export default AppRoutes;
