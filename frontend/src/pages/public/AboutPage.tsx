import { PublicNavbar } from './PublicNavbar';

export function AboutPage() {
  return (
    <div className="min-vh-100 d-flex flex-column bg-app-light">
      <PublicNavbar />
      <main className="container py-5 flex-grow-1" style={{ maxWidth: '820px' }}>
        <div className="card border-0 shadow-sm p-4">
          <h2 className="fw-bold mb-3">About ClaimSure</h2>
          <p className="text-secondary">
            ClaimSure is a full-stack insurance claims processing and management platform built
            with React, TypeScript, FastAPI, SQLAlchemy, Alembic, and SQLite. It models an
            end-to-end claims lifecycle with strict role separation, configurable eligibility
            checks, secure document handling, and operational analytics.
          </p>
          <hr />
          <h6 className="fw-bold">Core Capabilities</h6>
          <ul className="small text-secondary mb-0">
            <li>Policy product catalog &amp; customer policy enrollment tracking.</li>
            <li>Automated baseline eligibility evaluation without auto-approving claims.</li>
            <li>Reviewer assignment queues with mandatory rejection reasons and audit logs.</li>
            <li>Real-time claim history timelines and Pandas-powered CSV analytics exports.</li>
          </ul>
        </div>
      </main>
    </div>
  );
}
