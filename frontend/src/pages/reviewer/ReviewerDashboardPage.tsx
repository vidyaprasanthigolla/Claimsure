import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardList,
  Clock,
  XCircle,
} from 'lucide-react';
import { ClaimStatusBadge } from '../../components/claims/ClaimStatusBadge';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { StatCard } from '../../components/common/StatCard';
import { claimService } from '../../services/claimService';
import type { Claim } from '../../types';
import { extractApiErrorMessage, formatCurrency, formatDate } from '../../utils/formatters';

export function ReviewerDashboardPage() {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [totalAssigned, setTotalAssigned] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await claimService.listMyAssignedClaims({ page: 1, page_size: 100 });
      setClaims(res.items);
      setTotalAssigned(res.meta.total_items);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to load reviewer dashboard.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  if (loading) return <LoadingSpinner label="Loading reviewer dashboard..." />;
  if (error) return <ErrorAlert message={error} onRetry={loadQueue} />;

  const pendingReviews = claims.filter((c) =>
    ['SUBMITTED', 'UNDER_REVIEW', 'RESUBMITTED'].includes(c.status)
  ).length;
  const infoRequired = claims.filter((c) => c.status === 'ADDITIONAL_INFO_REQUIRED').length;
  const approved = claims.filter((c) => c.status === 'APPROVED').length;
  const rejected = claims.filter((c) => c.status === 'REJECTED').length;

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Reviewer Dashboard</h4>
          <p className="text-muted small mb-0">Claims assigned to you for evaluation</p>
        </div>
        <Link to="/reviewer/claims" className="btn btn-primary btn-sm">
          Open Review Queue
        </Link>
      </div>

      <div className="row g-3 mb-4">
        <div className="col-sm-6 col-xl">
          <StatCard
            title="Assigned Claims"
            value={totalAssigned}
            icon={<ClipboardList size={20} />}
            accentClass="text-primary bg-primary-subtle"
          />
        </div>
        <div className="col-sm-6 col-xl">
          <StatCard
            title="Pending Reviews"
            value={pendingReviews}
            icon={<Clock size={20} />}
            accentClass="text-warning bg-warning-subtle"
          />
        </div>
        <div className="col-sm-6 col-xl">
          <StatCard
            title="Info Requested"
            value={infoRequired}
            icon={<AlertTriangle size={20} />}
            accentClass="text-info bg-info-subtle"
          />
        </div>
        <div className="col-sm-6 col-xl">
          <StatCard
            title="Approved"
            value={approved}
            icon={<CheckCircle2 size={20} />}
            accentClass="text-success bg-success-subtle"
          />
        </div>
        <div className="col-sm-6 col-xl">
          <StatCard
            title="Rejected"
            value={rejected}
            icon={<XCircle size={20} />}
            accentClass="text-danger bg-danger-subtle"
          />
        </div>
      </div>

      <div className="card border-0 shadow-sm">
        <div className="card-header bg-white border-bottom py-3 d-flex justify-content-between align-items-center">
          <h6 className="fw-semibold mb-0">Priority Review Queue</h6>
          <Link to="/reviewer/claims" className="small text-decoration-none">
            View all
          </Link>
        </div>
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light small">
              <tr>
                <th>Claim #</th>
                <th>Customer</th>
                <th>Type</th>
                <th>Claimed Amount</th>
                <th>Submitted</th>
                <th>Status</th>
                <th className="text-end">Action</th>
              </tr>
            </thead>
            <tbody className="small">
              {claims.length === 0 ? (
                <tr>
                  <td colSpan={7} className="text-center py-4 text-muted">
                    No claims currently assigned to you.
                  </td>
                </tr>
              ) : (
                claims.slice(0, 8).map((c) => (
                  <tr key={c.id}>
                    <td className="fw-semibold">{c.claim_number}</td>
                    <td>Customer #{c.customer_id}</td>
                    <td>{c.claim_type}</td>
                    <td>{formatCurrency(c.claimed_amount)}</td>
                    <td>{formatDate(c.submitted_at || c.created_at)}</td>
                    <td>
                      <ClaimStatusBadge status={c.status} />
                    </td>
                    <td className="text-end">
                      <Link
                        to={`/reviewer/claims/${c.id}`}
                        className="btn btn-outline-primary btn-sm"
                      >
                        Review
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
