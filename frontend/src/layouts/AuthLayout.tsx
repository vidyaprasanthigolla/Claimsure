import type { ReactNode } from 'react';
import { ShieldCheck } from 'lucide-react';

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-vh-100 d-flex align-items-center justify-content-center bg-app-light py-5 px-3">
      <div className="w-100" style={{ maxWidth: '440px' }}>
        <div className="text-center mb-4">
          <div className="d-inline-flex align-items-center gap-2 px-3 py-2 rounded-3 bg-navy text-white mb-2">
            <ShieldCheck size={22} />
            <span className="fw-bold fs-5">ClaimSure</span>
          </div>
          <p className="text-muted small mb-0">
            Insurance Claims Processing &amp; Management Platform
          </p>
        </div>
        <div className="card border-0 shadow-sm">
          <div className="card-body p-4">{children}</div>
        </div>
      </div>
    </div>
  );
}
