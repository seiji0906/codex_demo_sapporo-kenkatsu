import { Suspense } from 'react';
import { Route, Routes } from 'react-router-dom';
import LoadingScreen from '../components/LoadingScreen';
import ProtectedRoute from '../components/ProtectedRoute';
import AppLayout from '../layouts/AppLayout';
import AdminDashboardPage from '../pages/AdminDashboardPage';
import AdminUserImportPage from '../pages/AdminUserImportPage';
import AdminUserListPage from '../pages/AdminUserListPage';
import DashboardPage from '../pages/DashboardPage';
import EventDetailPage from '../pages/EventDetailPage';
import EventsPage from '../pages/EventsPage';
import LoginPage from '../pages/LoginPage';
import NotFoundPage from '../pages/NotFoundPage';
import NotificationsPage from '../pages/NotificationsPage';
import PointsPage from '../pages/PointsPage';
import QrScanPage from '../pages/QrScanPage';
import UnauthorizedPage from '../pages/UnauthorizedPage';

const AppRoutes = () => (
  <Suspense fallback={<LoadingScreen />}>
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="events" element={<EventsPage />} />
          <Route path="events/:eventId" element={<EventDetailPage />} />
          <Route path="points" element={<PointsPage />} />
          <Route path="qr-scan" element={<QrScanPage />} />
          <Route path="notifications" element={<NotificationsPage />} />
          <Route element={<ProtectedRoute allowedRoles={['admin', 'office']} />}>
            <Route path="admin" element={<AdminDashboardPage />} />
            <Route path="admin/users" element={<AdminUserListPage />} />
            <Route path="admin/users/import" element={<AdminUserImportPage />} />
          </Route>
        </Route>
      </Route>
      <Route path="/unauthorized" element={<UnauthorizedPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  </Suspense>
);

export default AppRoutes;
