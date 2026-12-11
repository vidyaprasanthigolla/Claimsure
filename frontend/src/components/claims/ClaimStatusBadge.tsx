import type { ClaimStatus } from '../../types';

const STATUS_STYLES: Record<ClaimStatus, { label: string; className: string }> = {
  DRAFT: { label: 'Draft', className: 'badge-status-grey' },
  SUBMITTED: { label: 'Submitted', className: 'badge-status-blue' },
  UNDER_REVIEW: { label: 'Under Review', className: 'badge-status-orange' },
  ADDITIONAL_INFO_REQUIRED: {
    label: 'Additional Info Required',
    className: 'badge-status-yellow',
  },
  RESUBMITTED: { label: 'Resubmitted', className: 'badge-status-purple' },
  APPROVED: { label: 'Approved', className: 'badge-status-green' },
  REJECTED: { label: 'Rejected', className: 'badge-status-red' },
  CANCELLED: { label: 'Cancelled', className: 'badge-status-grey' },
};

export function ClaimStatusBadge({ status }: { status: ClaimStatus }) {
  const cfg = STATUS_STYLES[status] || {
    label: status,
    className: 'badge-status-grey',
  };
  return <span className={`badge rounded-pill px-3 py-2 ${cfg.className}`}>{cfg.label}</span>;
}
