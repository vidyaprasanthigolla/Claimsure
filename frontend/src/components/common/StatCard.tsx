import type { ReactNode } from 'react';

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: ReactNode;
  accentClass?: string;
}

export function StatCard({
  title,
  value,
  subtitle,
  icon,
  accentClass = 'text-primary bg-primary-subtle',
}: StatCardProps) {
  return (
    <div className="card border-0 shadow-sm h-100">
      <div className="card-body d-flex align-items-start justify-content-between gap-3">
        <div>
          <div className="text-muted small fw-semibold text-uppercase mb-1">{title}</div>
          <div className="fs-4 fw-bold text-dark">{value}</div>
          {subtitle && <div className="text-muted small mt-1">{subtitle}</div>}
        </div>
        <div className={`p-2 rounded-3 ${accentClass}`}>{icon}</div>
      </div>
    </div>
  );
}
