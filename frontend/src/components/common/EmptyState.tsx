import type { ReactNode } from 'react';
import { Inbox } from 'lucide-react';

interface EmptyStateProps {
  title: string;
  description: string;
  action?: ReactNode;
}

export function EmptyState({ title, description, action }: EmptyStateProps) {
  return (
    <div className="text-center py-5 px-3 bg-white rounded-3 border">
      <Inbox size={36} className="text-muted mb-2" />
      <h6 className="fw-semibold text-dark mb-1">{title}</h6>
      <p className="text-muted small mb-3">{description}</p>
      {action}
    </div>
  );
}
