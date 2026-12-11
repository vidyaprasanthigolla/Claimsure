import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search } from 'lucide-react';
import { ClaimStatusBadge } from '../../components/claims/ClaimStatusBadge';
import { EmptyState } from '../../components/common/EmptyState';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationBar } from '../../components/common/PaginationBar';
import { claimService } from '../../services/claimService';
import { policyService } from '../../services/policyService';
import type { Claim, ClaimStatus, PaginationMeta } from '../../types';
import { extractApiErrorMessage, formatCurrency, formatDate } from '../../utils/formatters';

const STATUS_OPTIONS: ClaimStatus[] = [
  'DRAFT',
  'SUBMITTED',
  'UNDER_REVIEW',
  'ADDITIONAL_INFO_REQUIRED',
  'RESUBMITTED',
  'APPROVED',
  'REJECTED',
  'CANCELLED',
];

export function MyClaimsPage() {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [policyMap, setPolicyMap] = useState<Record<number, string>>({});
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<ClaimStatus | ''>('');
  const [sortBy, setSortBy] = useState<'created_at' | 'incident_date' | 'claimed_amount'>(
    'created_at'
  );
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchClaims = useCallback(
    async (page = 1) => {
      setLoading(true);
      setError(null);
      try {
        const [claimsRes, cpRes] = await Promise.all([
          claimService.listClaims({
            status: statusFilter || undefined,
            search: search.trim() || undefined,
            sort_by: sortBy,
            sort_order: sortOrder,
            page,
            page_size: 10,
          }),
          policyService.listCustomerPolicies({ page: 1, page_size: 100 }),
        ]);
        const map: Record<number, string> = {};
        for (const cp of cpRes.items) {
          map[cp.id] = cp.policy_number;
        }
        setPolicyMap(map);
        setClaims(claimsRes.items);
        setMeta(claimsRes.meta);
      } catch (err) {
        setError(extractApiErrorMessage(err, 'Failed to load claims.'));
      } finally {
        setLoading(false);
      }
    },
    [search, statusFilter, sortBy, sortOrder]
  );

  useEffect(() => {
    void fetchClaims(1);
  }, [fetchClaims]);

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">My Claims</h4>
          <p className="text-muted small mb-0">Track status, review comments, and history</p>
        </div>
        <Link to="/customer/claims/new" className="btn btn-primary btn-sm">
          + New Claim
        </Link>
      </div>

      <div className="card border-0 shadow-sm mb-3">
        <div className="card-body">
          <div className="row g-2">
            <div className="col-md-4">
              <div className="input-group input-group-sm">
                <span className="input-group-text bg-white">
                  <Search size={15} />
                </span>
                <input
                  type="text"
                  className="form-control"
                  placeholder="Search claim # or description..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
            </div>
            <div className="col-md-3">
              <select
                className="form-select form-select-sm"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value as ClaimStatus | '')}
              >
                <option value="">All Statuses</option>
                {STATUS_OPTIONS.map((st) => (
                  <option key={st} value={st}>
                    {st.replace(/_/g, ' ')}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-md-3">
              <select
                className="form-select form-select-sm"
                value={sortBy}
                onChange={(e) =>
                  setSortBy(e.target.value as 'created_at' | 'incident_date' | 'claimed_amount')
                }
              >
                <option value="created_at">Sort: Created Date</option>
                <option value="incident_date">Sort: Incident Date</option>
                <option value="claimed_amount">Sort: Claimed Amount</option>
              </select>
            </div>
            <div className="col-md-2">
              <select
                className="form-select form-select-sm"
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value as 'asc' | 'desc')}
              >
                <option value="desc">Newest / High</option>
                <option value="asc">Oldest / Low</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading claims..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={() => fetchClaims(meta.page)} />
      ) : claims.length === 0 ? (
        <EmptyState
          title="No Claims Found"
          description="No claims match your current filter criteria."
          action={
            <Link to="/customer/claims/new" className="btn btn-primary btn-sm">
              Submit a Claim
            </Link>
          }
        />
      ) : (
        <div className="card border-0 shadow-sm">
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0">
              <thead className="table-light small">
                <tr>
                  <th>Claim #</th>
                  <th>Policy #</th>
                  <th>Type</th>
                  <th>Claimed Amount</th>
                  <th>Submitted</th>
                  <th>Status</th>
                  <th className="text-end">Action</th>
                </tr>
              </thead>
              <tbody className="small">
                {claims.map((c) => (
                  <tr key={c.id}>
                    <td className="fw-semibold">{c.claim_number}</td>
                    <td>{policyMap[c.customer_policy_id] || `#${c.customer_policy_id}`}</td>
                    <td>{c.claim_type}</td>
                    <td>{formatCurrency(c.claimed_amount)}</td>
                    <td>{formatDate(c.submitted_at || c.created_at)}</td>
                    <td>
                      <ClaimStatusBadge status={c.status} />
                    </td>
                    <td className="text-end">
                      <Link
                        to={`/customer/claims/${c.id}`}
                        className="btn btn-outline-primary btn-sm"
                      >
                        View Details
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card-footer bg-white border-top">
            <PaginationBar meta={meta} onPageChange={(p) => fetchClaims(p)} />
          </div>
        </div>
      )}
    </div>
  );
}
