import { Link } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import { getRoleHomePath, useAuth } from '../../context/AuthContext';

export function PublicNavbar() {
  const { isAuthenticated, user } = useAuth();

  return (
    <nav className="navbar navbar-expand-lg bg-navy navbar-dark py-3">
      <div className="container">
        <Link to="/" className="navbar-brand d-flex align-items-center gap-2 fw-bold">
          <ShieldCheck size={22} className="text-info" />
          <span>ClaimSure</span>
        </Link>
        <div className="d-flex align-items-center gap-3">
          <Link to="/about" className="nav-link text-white-50 small">
            About
          </Link>
          <Link to="/contact" className="nav-link text-white-50 small">
            Contact
          </Link>
          {isAuthenticated && user ? (
            <Link to={getRoleHomePath(user.role)} className="btn btn-primary btn-sm">
              Go to Dashboard
            </Link>
          ) : (
            <>
              <Link to="/login" className="btn btn-outline-light btn-sm">
                Sign In
              </Link>
              <Link to="/register" className="btn btn-primary btn-sm">
                Register
              </Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}
