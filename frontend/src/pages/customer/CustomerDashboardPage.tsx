import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  Clock,
  FilePlus2,
  FileText,
  Shield,
  XCircle,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ClaimStatusBadge } from '../../components/claims/ClaimStatusBadge';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { StatCard } from '../../components/common/StatCard';
import { claimService } from '../../services/claimService';
import { policyService } from '../../services/policyService';
import type { Claim } from '../../types';
import { extractApiErrorMessage, formatCurrency, formatDate } from '../../utils/formatters';

const PENDING_STATUSES = new Set([
  'SUBMITTED',
  'UNDER_REVIEW',
  'ADDITIONAL_INFO_REQUIRED',
  'RESUBMITTED',
]);

export function CustomerDashboardPage() {
  const [claims, setClaims] = useState<Claim[]>([]);
  const [totalPolicies, setTotalPolicies] = useState(0);
  const [totalClaims, setTotalClaims] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [policiesRes, claimsRes] = await Promise.all([
        policyService.listCustomerPolicies({ page: 1, page_size: 1 }),
        claimService.listClaims({ page: 1, page_size: 100 }),
      ]);
      setTotalPolicies(policiesRes.meta.total_items);
      setTotalClaims(claimsRes.meta.total_items);
      setClaims(claimsRes.items);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to load dashboard.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  if (loading) return <LoadingSpinner label="Loading customer dashboard..." />;
  if (error) return <ErrorAlert message={error} onRetry={loadData} />;

  const pendingCount = claims.filter((c) => PENDING_STATUSES.has(c.status)).length;
  const approvedCount = claims.filter((c) => c.status === 'APPROVED').length;
  const rejectedCount = claims.filter((c) => c.status === 'REJECTED').length;

  const statusChartData = [
    { status: 'Pending', count: pendingCount },
    { status: 'Approved', count: approvedCount },
    { status: 'Rejected', count: rejectedCount },
    { status: 'Draft', count: claims.filter((c) => c.status === 'DRAFT').length },
  ];

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Customer Dashboard</h4>
          <p className="text-muted small mb-0">Overview of your insurance policies and claims</p>
        </div>
        <Link to="/customer/claims/new" className="btn btn-primary btn-sm d-inline-flex align-items-center gap-2">
          <FilePlus2 size={16} />
          <span>Submit New Claim</span>
        </Link>
      </div>

      <div className="row g-3 mb-4">
        <div className="col-sm-6 col-xl">
          <StatCard
            title="My Policies"
            value={totalPolicies}
            icon={<Shield size={20} />}
            accentClass="text-primary bg-primary-subtle"
          />
        </div>
        <div className="col-sm-6 col-xl">
          <StatCard
            title="Total Claims"
            value={totalClaims}
            icon={<FileText size={20} />}
            accentClass="text-info bg-info-subtle"
          />
        </div>
        <div className="col-sm-6 col-xl">
          <StatCard
            title="Pending"
            value={pendingCount}
            icon={<Clock size={20} />}
            accentClass="text-warning bg-warning-subtle"
          />
        </div>
        <div className="col-sm-6 col-xl">
          <StatCard
            title="Approved"
            value={approvedCount}
            icon={<CheckCircle2 size={20} />}
            accentClass="text-success bg-success-subtle"
          />
        </div>
        <div className="col-sm-6 col-xl">
          <StatCard
            title="Rejected"
            value={rejectedCount}
            icon={<XCircle size={20} />}
            accentClass="text-danger bg-danger-subtle"
          />
        </div>
      </div>

      <div className="row g-4">
        <div className="col-lg-5">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Claims by Status</h6>
            </div>
            <div className="card-body" style={{ height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={statusChartData}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="status" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#0d6efd" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="col-lg-7">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-header bg-white border-bottom py-3 d-flex align-items-center justify-content-between">
              <h6 className="fw-semibold mb-0">Recent Claim Activity</h6>
              <Link to="/customer/claims" className="small text-decoration-none">
                View all
              </Link>
            </div>
            <div className="card-body p-0">
              {claims.length === 0 ? (
                <div className="p-4 text-center text-muted small">
                  No claims submitted yet.
                </div>
              ) : (
                <div className="table-responsive">
                  <table className="table table-hover align-middle mb-0">
                    <thead className="table-light small">
                      <tr>
                        <th>Claim #</th>
                        <th>Type</th>
                        <th>Amount</th>
                        <th>Incident</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody className="small">
                      {claims.slice(0, 6).map((claim) => (
                        <tr key={claim.id}>
                          <td>
                            <Link
                              to={`/customer/claims/${claim.id}`}
                              className="fw-semibold text-decoration-none"
                            >
                              {claim.claim_number}
                            </Link>
                          </td>
                          <td>{claim.claim_type}</td>
                          <td>{formatCurrency(claim.claimed_amount)}</td>
                          <td>{formatDate(claim.incident_date)}</td>
                          <td>
                            <ClaimStatusBadge status={claim.status} />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
