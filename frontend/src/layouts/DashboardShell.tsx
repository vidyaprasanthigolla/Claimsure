import { useState, type ReactNode } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { LogOut, Menu, ShieldCheck, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export interface NavItem {
  to: string;
  label: string;
  icon: ReactNode;
}

interface DashboardShellProps {
  roleLabel: string;
  navItems: NavItem[];
}

export function DashboardShell({ roleLabel, navItems }: DashboardShellProps) {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="d-flex min-vh-100 bg-app-light">
      {/* Sidebar */}
      <aside
        className={`sidebar-navy text-white d-flex flex-column p-3 ${
          mobileOpen ? 'sidebar-open' : ''
        }`}
      >
        <div className="d-flex align-items-center justify-content-between mb-4 pb-2 border-bottom border-secondary border-opacity-25">
          <div className="d-flex align-items-center gap-2">
            <ShieldCheck size={22} className="text-info" />
            <div>
              <div className="fw-bold lh-1">ClaimSure</div>
              <small className="text-white-50" style={{ fontSize: '0.72rem' }}>
                {roleLabel}
              </small>
            </div>
          </div>
          <button
            type="button"
            className="btn btn-link text-white d-lg-none p-0"
            aria-label="Close menu"
            onClick={() => setMobileOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        <nav className="nav nav-pills flex-column gap-1 flex-grow-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `nav-link d-flex align-items-center gap-2 px-3 py-2 rounded-2 ${
                  isActive ? 'active bg-primary text-white fw-semibold' : 'text-white-50 sidebar-link'
                }`
              }
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="pt-3 border-top border-secondary border-opacity-25 mt-3">
          <div className="small text-white-50 mb-2 text-truncate">{user?.email}</div>
          <button
            type="button"
            className="btn btn-outline-light btn-sm w-100 d-flex align-items-center justify-content-center gap-2"
            onClick={() => logout()}
          >
            <LogOut size={15} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Mobile backdrop */}
      {mobileOpen && (
        <div
          className="sidebar-backdrop d-lg-none"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Main Content */}
      <div className="flex-grow-1 d-flex flex-column min-w-0">
        <header className="bg-white border-bottom px-3 px-md-4 py-3 d-flex align-items-center justify-content-between">
          <div className="d-flex align-items-center gap-2">
            <button
              type="button"
              className="btn btn-outline-secondary btn-sm d-lg-none"
              aria-label="Toggle navigation"
              onClick={() => setMobileOpen(true)}
            >
              <Menu size={18} />
            </button>
            <span className="fw-semibold text-dark">{roleLabel} Workspace</span>
          </div>
          <div className="d-flex align-items-center gap-2">
            <span className="badge bg-light text-dark border">{user?.role}</span>
            <span className="small fw-medium text-secondary d-none sm-inline d-sm-inline">
              {user?.full_name}
            </span>
          </div>
        </header>

        <main className="flex-grow-1 p-3 p-md-4">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
