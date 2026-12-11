import { useCallback, useEffect, useState } from 'react';
import {
  CheckCircle2,
  Clock,
  FileText,
  Shield,
  UserCheck,
  Users,
  XCircle,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { StatCard } from '../../components/common/StatCard';
import { claimService } from '../../services/claimService';
import { policyService } from '../../services/policyService';
import { reportService } from '../../services/reportService';
import { userService } from '../../services/userService';
import type { Claim, ClaimsByDateRangeItem, DashboardStatistics } from '../../types';
import { extractApiErrorMessage, formatCurrency } from '../../utils/formatters';

const PIE_COLORS = ['#0d6efd', '#198754', '#dc3545', '#fd7e14', '#6f42c1', '#6c757d'];

export function AdminDashboardPage() {
  const [summary, setSummary] = useState<DashboardStatistics | null>(null);
  const [byDate, setByDate] = useState<ClaimsByDateRangeItem[]>([]);
  const [claims, setClaims] = useState<Claim[]>([]);
  const [counts, setCounts] = useState({
    users: 0,
    customers: 0,
    reviewers: 0,
    policies: 0,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [
        summaryRes,
        dateRes,
        allUsers,
        custUsers,
        revUsers,
        policiesRes,
        claimsRes,
      ] = await Promise.all([
        reportService.getSummary(),
        reportService.getByDateRange(),
        userService.listUsers({ page: 1, page_size: 1 }),
        userService.listUsers({ role: 'CUSTOMER', page: 1, page_size: 1 }),
        userService.listUsers({ role: 'REVIEWER', page: 1, page_size: 1 }),
        policyService.listPolicies({ page: 1, page_size: 1 }),
        claimService.listClaims({ page: 1, page_size: 100 }),
      ]);
      setSummary(summaryRes);
      setByDate(dateRes);
      setClaims(claimsRes.items);
      setCounts({
        users: allUsers.meta.total_items,
        customers: custUsers.meta.total_items,
        reviewers: revUsers.meta.total_items,
        policies: policiesRes.meta.total_items,
      });
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to load admin dashboard.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  if (loading) return <LoadingSpinner label="Loading admin analytics..." />;
  if (error || !summary) return <ErrorAlert message={error || 'Error loading metrics.'} onRetry={loadDashboard} />;

  const byTypeMap = new Map<string, number>();
  for (const c of claims) {
    byTypeMap.set(c.claim_type, (byTypeMap.get(c.claim_type) ?? 0) + 1);
  }
  const byTypeData = Array.from(byTypeMap.entries()).map(([type, count]) => ({
    type,
    count,
  }));

  const approvalVsRejection = [
    { name: 'Approved', count: summary.approved_claims },
    { name: 'Rejected', count: summary.rejected_claims },
    { name: 'Pending', count: summary.pending_claims },
  ];

  return (
    <div>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">Admin Operations Dashboard</h4>
        <p className="text-muted small mb-0">
          Platform-wide metrics across users, policies, and claims ({formatCurrency(summary.total_claimed_amount)} claimed / {formatCurrency(summary.total_approved_amount)} approved)
        </p>
      </div>

      <div className="row g-3 mb-4">
        <div className="col-sm-6 col-lg-3">
          <StatCard title="Total Users" value={counts.users} subtitle={`${counts.customers} customers`} icon={<Users size={20} />} />
        </div>
        <div className="col-sm-6 col-lg-3">
          <StatCard title="Reviewers" value={counts.reviewers} icon={<UserCheck size={20} />} accentClass="text-info bg-info-subtle" />
        </div>
        <div className="col-sm-6 col-lg-3">
          <StatCard title="Policies" value={counts.policies} icon={<Shield size={20} />} accentClass="text-primary bg-primary-subtle" />
        </div>
        <div className="col-sm-6 col-lg-3">
          <StatCard title="Total Claims" value={summary.total_claims} icon={<FileText size={20} />} accentClass="text-dark bg-secondary-subtle" />
        </div>
        <div className="col-sm-6 col-lg-4">
          <StatCard title="Pending Claims" value={summary.pending_claims} icon={<Clock size={20} />} accentClass="text-warning bg-warning-subtle" />
        </div>
        <div className="col-sm-6 col-lg-4">
          <StatCard title="Approved Claims" value={summary.approved_claims} icon={<CheckCircle2 size={20} />} accentClass="text-success bg-success-subtle" />
        </div>
        <div className="col-sm-6 col-lg-4">
          <StatCard title="Rejected Claims" value={summary.rejected_claims} icon={<XCircle size={20} />} accentClass="text-danger bg-danger-subtle" />
        </div>
      </div>

      <div className="row g-4">
        <div className="col-lg-6">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Claims by Status</h6>
            </div>
            <div className="card-body" style={{ height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.by_status}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="status" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#0d6efd" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Claims by Claim Type</h6>
            </div>
            <div className="card-body" style={{ height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={byTypeData}
                    dataKey="count"
                    nameKey="type"
                    cx="50%"
                    cy="50%"
                    outerRadius={90}
                    label
                  >
                    {byTypeData.map((entry, idx) => (
                      <Cell key={entry.type} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Claims Over Time (Incident Date)</h6>
            </div>
            <div className="card-body" style={{ height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={byDate}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="claim_date" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Line type="monotone" dataKey="count" stroke="#0d6efd" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="col-lg-6">
          <div className="card border-0 shadow-sm h-100">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Approval vs Rejection Statistics</h6>
            </div>
            <div className="card-body" style={{ height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={approvalVsRejection}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="name" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    <Cell fill="#198754" />
                    <Cell fill="#dc3545" />
                    <Cell fill="#fd7e14" />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
