import {
  Bell,
  FilePlus2,
  FileText,
  LayoutDashboard,
  Shield,
  UserCircle,
} from 'lucide-react';
import { DashboardShell, type NavItem } from './DashboardShell';

const NAV_ITEMS: NavItem[] = [
  { to: '/customer/dashboard', label: 'Dashboard', icon: <LayoutDashboard size={17} /> },
  { to: '/customer/policies', label: 'My Policies', icon: <Shield size={17} /> },
  { to: '/customer/claims/new', label: 'Submit Claim', icon: <FilePlus2 size={17} /> },
  { to: '/customer/claims', label: 'My Claims', icon: <FileText size={17} /> },
  { to: '/customer/notifications', label: 'Notifications', icon: <Bell size={17} /> },
  { to: '/customer/profile', label: 'Profile', icon: <UserCircle size={17} /> },
];

export function CustomerLayout() {
  return <DashboardShell roleLabel="Customer Portal" navItems={NAV_ITEMS} />;
}
