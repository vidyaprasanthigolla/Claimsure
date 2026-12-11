import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ClaimStatusBadge } from '../../components/claims/ClaimStatusBadge';
import { EmptyState } from '../../components/common/EmptyState';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationBar } from '../../components/common/PaginationBar';
import { claimService } from '../../services/claimService';
import type { Claim, ClaimStatus, PaginationMeta } from '../../types';
import { extractApiErrorMessage, formatCurrency, formatDate } from '../../utils/formatters';

const REVIEWER_STATUS_OPTIONS: ClaimStatus[] = [
  'SUBMITTED',
  'UNDER_REVIEW',
  'ADDITIONAL_INFO_REQUIRED',
  'RESUBMITTED',
  'APPROVED',
  'REJECTED',
];

export function AssignedClaimsPage() {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [statusFilter, setStatusFilter] = useState<ClaimStatus | ''>('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAssigned = useCallback(
    async (page = 1) => {
      setLoading(true);
      setError(null);
      try {
        const res = await claimService.listMyAssignedClaims({
          status: statusFilter || undefined,
          page,
          page_size: 10,
        });
        setClaims(res.items);
        setMeta(res.meta);
      } catch (err) {
        setError(extractApiErrorMessage(err, 'Failed to load assigned claims.'));
      } finally {
        setLoading(false);
      }
    },
    [statusFilter]
  );

  useEffect(() => {
    void loadAssigned(1);
  }, [loadAssigned]);

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Assigned Claims</h4>
          <p className="text-muted small mb-0">Filter and review claims in your queue</p>
        </div>
        <select
          className="form-select form-select-sm w-auto"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as ClaimStatus | '')}
        >
          <option value="">All Statuses</option>
          {REVIEWER_STATUS_OPTIONS.map((st) => (
            <option key={st} value={st}>
              {st.replace(/_/g, ' ')}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading assigned claims..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={() => loadAssigned(meta.page)} />
      ) : claims.length === 0 ? (
        <EmptyState
          title="No Assigned Claims"
          description="No claims match the selected status filter."
        />
      ) : (
        <div className="card border-0 shadow-sm">
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0">
              <thead className="table-light small">
                <tr>
                  <th>Claim #</th>
                  <th>Customer</th>
                  <th>Policy</th>
                  <th>Claimed Amount</th>
                  <th>Submission Date</th>
                  <th>Status</th>
                  <th className="text-end">Action</th>
                </tr>
              </thead>
              <tbody className="small">
                {claims.map((c) => (
                  <tr key={c.id}>
                    <td className="fw-semibold">{c.claim_number}</td>
                    <td>Customer #{c.customer_id}</td>
                    <td>Policy #{c.customer_policy_id}</td>
                    <td>{formatCurrency(c.claimed_amount)}</td>
                    <td>{formatDate(c.submitted_at || c.created_at)}</td>
                    <td>
                      <ClaimStatusBadge status={c.status} />
                    </td>
                    <td className="text-end">
                      <Link
                        to={`/reviewer/claims/${c.id}`}
                        className="btn btn-primary btn-sm"
                      >
                        Inspect &amp; Decide
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card-footer bg-white border-top">
            <PaginationBar meta={meta} onPageChange={(p) => loadAssigned(p)} />
          </div>
        </div>
      )}
    </div>
  );
}
