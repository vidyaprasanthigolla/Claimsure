import {
  BarChart3,
  FileText,
  History,
  LayoutDashboard,
  Shield,
  UserCheck,
  UserCircle,
  Users,
} from 'lucide-react';
import { DashboardShell, type NavItem } from './DashboardShell';

const NAV_ITEMS: NavItem[] = [
  { to: '/admin/dashboard', label: 'Dashboard', icon: <LayoutDashboard size={17} /> },
  { to: '/admin/users', label: 'Users', icon: <Users size={17} /> },
  { to: '/admin/policies', label: 'Policies', icon: <Shield size={17} /> },
  { to: '/admin/claims', label: 'Claims', icon: <FileText size={17} /> },
  { to: '/admin/reviewers', label: 'Reviewers', icon: <UserCheck size={17} /> },
  { to: '/admin/reports', label: 'Reports', icon: <BarChart3 size={17} /> },
  { to: '/admin/audit-logs', label: 'Audit Logs', icon: <History size={17} /> },
  { to: '/admin/profile', label: 'Profile', icon: <UserCircle size={17} /> },
];

export function AdminLayout() {
  return <DashboardShell roleLabel="Admin Console" navItems={NAV_ITEMS} />;
}
