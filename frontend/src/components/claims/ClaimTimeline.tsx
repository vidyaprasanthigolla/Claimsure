import { Clock } from 'lucide-react';
import type { ClaimHistory, ClaimStatus } from '../../types';
import { formatDateTime } from '../../utils/formatters';
import { ClaimStatusBadge } from './ClaimStatusBadge';

export function ClaimTimeline({ history }: { history: ClaimHistory[] }) {
  if (history.length === 0) {
    return <p className="text-muted small mb-0">No status transitions recorded yet.</p>;
  }

  return (
    <div className="claim-timeline">
      {history.map((entry) => (
        <div key={entry.id} className="timeline-item pb-3 mb-3 border-start ps-3 position-relative">
          <span className="timeline-dot bg-primary" />
          <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-1">
            <div className="d-flex align-items-center gap-2 flex-wrap">
              <strong className="text-dark small">{entry.action.replace(/_/g, ' ')}</strong>
              <ClaimStatusBadge status={entry.to_status as ClaimStatus} />
            </div>
            <span className="text-muted small d-inline-flex align-items-center gap-1">
              <Clock size={13} />
              {formatDateTime(entry.created_at)}
            </span>
          </div>
          {entry.from_status && (
            <div className="text-muted small mb-1">
              Transition: <code>{entry.from_status}</code> &rarr; <code>{entry.to_status}</code>
            </div>
          )}
          {entry.comment && <p className="mb-0 small text-secondary">{entry.comment}</p>}
        </div>
      ))}
    </div>
  );
}
