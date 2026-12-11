import { ClipboardCheck, LayoutDashboard, UserCircle } from 'lucide-react';
import { DashboardShell, type NavItem } from './DashboardShell';

const NAV_ITEMS: NavItem[] = [
  { to: '/reviewer/dashboard', label: 'Dashboard', icon: <LayoutDashboard size={17} /> },
  { to: '/reviewer/claims', label: 'Assigned Claims', icon: <ClipboardCheck size={17} /> },
  { to: '/reviewer/profile', label: 'Profile', icon: <UserCircle size={17} /> },
];

export function ReviewerLayout() {
  return <DashboardShell roleLabel="Reviewer Portal" navItems={NAV_ITEMS} />;
}
