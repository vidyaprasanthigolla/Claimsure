import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { EmptyState } from '../../components/common/EmptyState';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationBar } from '../../components/common/PaginationBar';
import { policyService } from '../../services/policyService';
import type { CustomerPolicy, PaginationMeta } from '../../types';
import { extractApiErrorMessage, formatCurrency, formatDate } from '../../utils/formatters';

export function MyPoliciesPage() {
  const [policies, setPolicies] = useState<CustomerPolicy[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [selected, setSelected] = useState<CustomerPolicy | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchPolicies = useCallback(async (page = 1) => {
    setLoading(true);
    setError(null);
    try {
      const res = await policyService.listCustomerPolicies({ page, page_size: 10 });
      setPolicies(res.items);
      setMeta(res.meta);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to load your policies.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchPolicies(1);
  }, [fetchPolicies]);

  if (loading) return <LoadingSpinner label="Loading your policies..." />;
  if (error) return <ErrorAlert message={error} onRetry={() => fetchPolicies(meta.page)} />;

  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">My Insurance Policies</h4>
        <p className="text-muted small mb-0">
          View active coverage limits, validity periods, and eligible claim types
        </p>
      </div>

      {policies.length === 0 ? (
        <EmptyState
          title="No Policies Assigned"
          description="You do not have any active insurance policies yet. Contact an administrator to enroll."
        />
      ) : (
        <div className="card border-0 shadow-sm">
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0">
              <thead className="table-light small">
                <tr>
                  <th>Policy Number</th>
                  <th>Product Name</th>
                  <th>Category</th>
                  <th>Coverage Limit</th>
                  <th>Start Date</th>
                  <th>Expiry Date</th>
                  <th>Status</th>
                  <th className="text-end">Actions</th>
                </tr>
              </thead>
              <tbody className="small">
                {policies.map((cp) => (
                  <tr key={cp.id}>
                    <td className="fw-semibold">{cp.policy_number}</td>
                    <td>{cp.policy?.name ?? `Policy #${cp.policy_id}`}</td>
                    <td>{cp.policy?.category ?? '—'}</td>
                    <td>
                      {formatCurrency(
                        cp.custom_coverage_limit ?? cp.policy?.coverage_limit ?? '0'
                      )}
                    </td>
                    <td>{formatDate(cp.start_date)}</td>
                    <td>{formatDate(cp.expiry_date)}</td>
                    <td>
                      <span
                        className={`badge ${
                          cp.status === 'ACTIVE'
                            ? 'bg-success-subtle text-success'
                            : 'bg-secondary-subtle text-secondary'
                        }`}
                      >
                        {cp.status}
                      </span>
                    </td>
                    <td className="text-end">
                      <button
                        type="button"
                        className="btn btn-outline-primary btn-sm me-2"
                        onClick={() => setSelected(cp)}
                      >
                        Details
                      </button>
                      {cp.status === 'ACTIVE' && (
                        <Link
                          to={`/customer/claims/new?policyId=${cp.id}`}
                          className="btn btn-primary btn-sm"
                        >
                          File Claim
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card-footer bg-white border-top">
            <PaginationBar meta={meta} onPageChange={(p) => fetchPolicies(p)} />
          </div>
        </div>
      )}

      {selected && (
        <div
          className="modal d-block"
          style={{ backgroundColor: 'rgba(15, 37, 68, 0.45)' }}
          role="dialog"
        >
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content border-0 shadow">
              <div className="modal-header">
                <h5 className="modal-title fs-6 fw-bold">
                  Policy Details: {selected.policy_number}
                </h5>
                <button
                  type="button"
                  className="btn-close"
                  onClick={() => setSelected(null)}
                />
              </div>
              <div className="modal-body small">
                <p>
                  <strong>Product:</strong> {selected.policy?.name} (
                  {selected.policy?.policy_code})
                </p>
                <p>
                  <strong>Description:</strong>{' '}
                  {selected.policy?.description || 'No description provided.'}
                </p>
                <p>
                  <strong>Effective Coverage:</strong>{' '}
                  {formatCurrency(
                    selected.custom_coverage_limit ?? selected.policy?.coverage_limit
                  )}
                </p>
                <p>
                  <strong>Deductible:</strong>{' '}
                  {formatCurrency(selected.policy?.deductible_amount)}
                </p>
                <p>
                  <strong>Allowed Claim Types:</strong>{' '}
                  {selected.policy?.allowed_claim_types.join(', ') || '—'}
                </p>
                <p className="mb-0">
                  <strong>Validity:</strong> {formatDate(selected.start_date)} to{' '}
                  {formatDate(selected.expiry_date)}
                </p>
              </div>
              <div className="modal-footer">
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => setSelected(null)}
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
