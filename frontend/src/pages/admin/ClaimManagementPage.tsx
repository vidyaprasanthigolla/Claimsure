import { useCallback, useEffect, useState } from 'react';
import { Search, UserPlus } from 'lucide-react';
import { toast } from 'react-toastify';
import { ClaimStatusBadge } from '../../components/claims/ClaimStatusBadge';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationBar } from '../../components/common/PaginationBar';
import { claimService } from '../../services/claimService';
import { userService } from '../../services/userService';
import type { Claim, ClaimStatus, PaginationMeta, User } from '../../types';
import { extractApiErrorMessage, formatCurrency, formatDate } from '../../utils/formatters';

export function ClaimManagementPage() {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [reviewers, setReviewers] = useState<User[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<ClaimStatus | ''>('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [assignTarget, setAssignTarget] = useState<Claim | null>(null);
  const [selectedReviewerId, setSelectedReviewerId] = useState<string>('');
  const [assignNotes, setAssignNotes] = useState('');

  const loadClaims = useCallback(
    async (page = 1) => {
      setLoading(true);
      setError(null);
      try {
        const [claimsRes, revRes] = await Promise.all([
          claimService.listClaims({
            status: statusFilter || undefined,
            search: search.trim() || undefined,
            page,
            page_size: 10,
          }),
          userService.listUsers({ role: 'REVIEWER', is_active: true, page: 1, page_size: 100 }),
        ]);
        setClaims(claimsRes.items);
        setMeta(claimsRes.meta);
        setReviewers(revRes.items);
      } catch (err) {
        setError(extractApiErrorMessage(err, 'Failed to load claims.'));
      } finally {
        setLoading(false);
      }
    },
    [statusFilter, search]
  );

  useEffect(() => {
    void loadClaims(1);
  }, [loadClaims]);

  const handleAssignSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignTarget || !selectedReviewerId) return;
    try {
      await claimService.assignClaim({
        claim_id: assignTarget.id,
        reviewer_id: Number(selectedReviewerId),
        notes: assignNotes.trim() || undefined,
      });
      toast.success(`Claim ${assignTarget.claim_number} assigned.`);
      setAssignTarget(null);
      setSelectedReviewerId('');
      setAssignNotes('');
      await loadClaims(meta.page);
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Failed to assign claim.'));
    }
  };

  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">All Claims</h4>
        <p className="text-muted small mb-0">Monitor claims and assign them to reviewers</p>
      </div>

      <div className="card border-0 shadow-sm mb-3">
        <div className="card-body row g-2">
          <div className="col-md-5">
            <div className="input-group input-group-sm">
              <span className="input-group-text bg-white">
                <Search size={15} />
              </span>
              <input
                type="text"
                className="form-control"
                placeholder="Search by claim number or description..."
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
              <option value="SUBMITTED">SUBMITTED</option>
              <option value="UNDER_REVIEW">UNDER_REVIEW</option>
              <option value="ADDITIONAL_INFO_REQUIRED">ADDITIONAL_INFO_REQUIRED</option>
              <option value="RESUBMITTED">RESUBMITTED</option>
              <option value="APPROVED">APPROVED</option>
              <option value="REJECTED">REJECTED</option>
            </select>
          </div>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading claims..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={() => loadClaims(meta.page)} />
      ) : (
        <div className="card border-0 shadow-sm">
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0">
              <thead className="table-light small">
                <tr>
                  <th>Claim #</th>
                  <th>Customer</th>
                  <th>Type</th>
                  <th>Claimed</th>
                  <th>Reviewer</th>
                  <th>Incident</th>
                  <th>Status</th>
                  <th className="text-end">Assign</th>
                </tr>
              </thead>
              <tbody className="small">
                {claims.map((c) => {
                  const assignable = ['SUBMITTED', 'UNDER_REVIEW', 'ADDITIONAL_INFO_REQUIRED', 'RESUBMITTED'].includes(c.status);
                  return (
                    <tr key={c.id}>
                      <td className="fw-semibold">{c.claim_number}</td>
                      <td>Customer #{c.customer_id}</td>
                      <td>{c.claim_type}</td>
                      <td>{formatCurrency(c.claimed_amount)}</td>
                      <td>{c.assigned_reviewer_id ? `Reviewer #${c.assigned_reviewer_id}` : 'Unassigned'}</td>
                      <td>{formatDate(c.incident_date)}</td>
                      <td>
                        <ClaimStatusBadge status={c.status} />
                      </td>
                      <td className="text-end">
                        {assignable && (
                          <button
                            type="button"
                            className="btn btn-outline-primary btn-sm d-inline-flex align-items-center gap-1"
                            onClick={() => {
                              setAssignTarget(c);
                              setSelectedReviewerId(
                                c.assigned_reviewer_id ? String(c.assigned_reviewer_id) : ''
                              );
                            }}
                          >
                            <UserPlus size={14} /> Assign
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="card-footer bg-white border-top">
            <PaginationBar meta={meta} onPageChange={(p) => loadClaims(p)} />
          </div>
        </div>
      )}

      {assignTarget && (
        <div className="modal d-block" style={{ backgroundColor: 'rgba(15, 37, 68, 0.45)' }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content border-0 shadow">
              <div className="modal-header">
                <h5 className="modal-title fs-6 fw-bold">
                  Assign Claim {assignTarget.claim_number}
                </h5>
                <button type="button" className="btn-close" onClick={() => setAssignTarget(null)} />
              </div>
              <form onSubmit={handleAssignSubmit}>
                <div className="modal-body small">
                  <div className="mb-3">
                    <label className="form-label fw-semibold">Select Active Reviewer</label>
                    <select
                      className="form-select form-select-sm"
                      required
                      value={selectedReviewerId}
                      onChange={(e) => setSelectedReviewerId(e.target.value)}
                    >
                      <option value="">-- Choose Reviewer --</option>
                      {reviewers.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.full_name} ({r.email})
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="mb-2">
                    <label className="form-label fw-semibold">Assignment Notes</label>
                    <input
                      type="text"
                      className="form-control form-control-sm"
                      placeholder="Optional routing notes..."
                      value={assignNotes}
                      onChange={(e) => setAssignNotes(e.target.value)}
                    />
                  </div>
                </div>
                <div className="modal-footer">
                  <button type="button" className="btn btn-outline-secondary btn-sm" onClick={() => setAssignTarget(null)}>Cancel</button>
                  <button type="submit" className="btn btn-primary btn-sm">Confirm Assignment</button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
