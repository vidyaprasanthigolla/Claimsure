import { Link } from 'react-router-dom';
import { CheckCircle2, ClipboardCheck, FileText, Shield } from 'lucide-react';
import { PublicNavbar } from './PublicNavbar';

export function LandingPage() {
  return (
    <div className="min-vh-100 d-flex flex-column bg-app-light">
      <PublicNavbar />

      <section className="bg-navy text-white py-5">
        <div className="container py-4">
          <div className="row align-items-center g-4">
            <div className="col-lg-7">
              <span className="badge bg-primary mb-3">Enterprise Claims Management</span>
              <h1 className="display-5 fw-bold mb-3">
                Fast, Transparent Insurance Claims Processing
              </h1>
              <p className="lead text-white-50 mb-4">
                ClaimSure connects policyholders, claims reviewers, and administrators in one
                secure platform with automated eligibility checks, document verification, and
                real-time audit trails.
              </p>
              <div className="d-flex flex-wrap gap-2">
                <Link to="/register" className="btn btn-primary px-4">
                  Get Started as Customer
                </Link>
                <Link to="/login" className="btn btn-outline-light px-4">
                  Sign In
                </Link>
              </div>
            </div>
            <div className="col-lg-5">
              <div className="card bg-white text-dark border-0 shadow">
                <div className="card-body p-4">
                  <h6 className="fw-bold mb-3">Role-Based Portals</h6>
                  <ul className="list-unstyled small mb-0 d-grid gap-2">
                    <li className="d-flex align-items-center gap-2">
                      <CheckCircle2 size={16} className="text-success" />
                      <span><strong>Customer:</strong> File claims, upload documents, track status</span>
                    </li>
                    <li className="d-flex align-items-center gap-2">
                      <CheckCircle2 size={16} className="text-primary" />
                      <span><strong>Reviewer:</strong> Evaluate eligibility, request docs, approve/reject</span>
                    </li>
                    <li className="d-flex align-items-center gap-2">
                      <CheckCircle2 size={16} className="text-info" />
                      <span><strong>Admin:</strong> Manage users, policies, assignments, analytics</span>
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="py-5 flex-grow-1">
        <div className="container">
          <div className="row g-4">
            <div className="col-md-4">
              <div className="card border-0 shadow-sm h-100 p-3">
                <div className="card-body">
                  <FileText size={26} className="text-primary mb-3" />
                  <h6 className="fw-bold">Digital Claim Submission</h6>
                  <p className="text-muted small mb-0">
                    Submit claims against active policies with instant validation and secure PDF/image uploads.
                  </p>
                </div>
              </div>
            </div>
            <div className="col-md-4">
              <div className="card border-0 shadow-sm h-100 p-3">
                <div className="card-body">
                  <ClipboardCheck size={26} className="text-success mb-3" />
                  <h6 className="fw-bold">Structured Review Workflow</h6>
                  <p className="text-muted small mb-0">
                    Track every transition from submission through review, info requests, and final decision.
                  </p>
                </div>
              </div>
            </div>
            <div className="col-md-4">
              <div className="card border-0 shadow-sm h-100 p-3">
                <div className="card-body">
                  <Shield size={26} className="text-info mb-3" />
                  <h6 className="fw-bold">Audit-Ready Security</h6>
                  <p className="text-muted small mb-0">
                    JWT authentication, backend RBAC, checksum-verified documents, and full audit logging.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <footer className="bg-white border-top py-3 text-center small text-muted">
        ClaimSure Insurance Claims Management System &copy; {new Date().getFullYear()}
      </footer>
    </div>
  );
}
