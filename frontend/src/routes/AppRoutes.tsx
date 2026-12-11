import { Navigate, Route, Routes } from 'react-router-dom';
import { getRoleHomePath, useAuth } from '../context/AuthContext';
import { AdminLayout } from '../layouts/AdminLayout';
import { CustomerLayout } from '../layouts/CustomerLayout';
import { ReviewerLayout } from '../layouts/ReviewerLayout';
import { LoginPage } from '../pages/auth/LoginPage';
import { RegisterPage } from '../pages/auth/RegisterPage';
import { ProfilePage } from '../pages/common/ProfilePage';
import { AboutPage } from '../pages/public/AboutPage';
import { ContactPage } from '../pages/public/ContactPage';
import { LandingPage } from '../pages/public/LandingPage';
import { AdminDashboardPage } from '../pages/admin/AdminDashboardPage';
import { AuditLogsPage } from '../pages/admin/AuditLogsPage';
import { ClaimManagementPage } from '../pages/admin/ClaimManagementPage';
import { PolicyManagementPage } from '../pages/admin/PolicyManagementPage';
import { ReportsPage } from '../pages/admin/ReportsPage';
import { ReviewerManagementPage } from '../pages/admin/ReviewerManagementPage';
import { UserManagementPage } from '../pages/admin/UserManagementPage';
import { ClaimDetailsPage } from '../pages/customer/ClaimDetailsPage';
import { CustomerDashboardPage } from '../pages/customer/CustomerDashboardPage';
import { MyClaimsPage } from '../pages/customer/MyClaimsPage';
import { MyPoliciesPage } from '../pages/customer/MyPoliciesPage';
import { NotificationsPage } from '../pages/customer/NotificationsPage';
import { SubmitClaimPage } from '../pages/customer/SubmitClaimPage';
import { AssignedClaimsPage } from '../pages/reviewer/AssignedClaimsPage';
import { ClaimReviewDetailsPage } from '../pages/reviewer/ClaimReviewDetailsPage';
import { ReviewerDashboardPage } from '../pages/reviewer/ReviewerDashboardPage';
import { ProtectedRoute } from './ProtectedRoute';
import { RoleRoute } from './RoleRoute';

function RootRedirect() {
  const { isAuthenticated, user } = useAuth();
  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }
  return <Navigate to={getRoleHomePath(user.role)} replace />;
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/about" element={<AboutPage />} />
      <Route path="/contact" element={<ContactPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<RoleRoute allowedRoles={['CUSTOMER']} />}>
          <Route element={<CustomerLayout />}>
            <Route path="/customer/dashboard" element={<CustomerDashboardPage />} />
            <Route path="/customer/policies" element={<MyPoliciesPage />} />
            <Route path="/customer/claims" element={<MyClaimsPage />} />
            <Route path="/customer/claims/new" element={<SubmitClaimPage />} />
            <Route path="/customer/claims/:id" element={<ClaimDetailsPage />} />
            <Route path="/customer/notifications" element={<NotificationsPage />} />
            <Route path="/customer/profile" element={<ProfilePage />} />
          </Route>
        </Route>

        <Route element={<RoleRoute allowedRoles={['REVIEWER']} />}>
          <Route element={<ReviewerLayout />}>
            <Route path="/reviewer/dashboard" element={<ReviewerDashboardPage />} />
            <Route path="/reviewer/claims" element={<AssignedClaimsPage />} />
            <Route path="/reviewer/claims/:id" element={<ClaimReviewDetailsPage />} />
            <Route path="/reviewer/profile" element={<ProfilePage />} />
          </Route>
        </Route>

        <Route element={<RoleRoute allowedRoles={['ADMIN']} />}>
          <Route element={<AdminLayout />}>
            <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
            <Route path="/admin/users" element={<UserManagementPage />} />
            <Route path="/admin/policies" element={<PolicyManagementPage />} />
            <Route path="/admin/claims" element={<ClaimManagementPage />} />
            <Route path="/admin/reviewers" element={<ReviewerManagementPage />} />
            <Route path="/admin/reports" element={<ReportsPage />} />
            <Route path="/admin/audit-logs" element={<AuditLogsPage />} />
            <Route path="/admin/profile" element={<ProfilePage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<RootRedirect />} />
    </Routes>
  );
}
