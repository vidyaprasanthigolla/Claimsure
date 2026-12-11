import { useCallback, useEffect, useState } from 'react';
import { Download } from 'lucide-react';
import { toast } from 'react-toastify';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { StatCard } from '../../components/common/StatCard';
import { reportService } from '../../services/reportService';
import type {
  ClaimsByDateRangeItem,
  DashboardStatistics,
  ReviewerWorkloadItem,
} from '../../types';
import { extractApiErrorMessage, formatCurrency, formatDate } from '../../utils/formatters';

export function ReportsPage() {
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [summary, setSummary] = useState<DashboardStatistics | null>(null);
  const [byDate, setByDate] = useState<ClaimsByDateRangeItem[]>([]);
  const [workload, setWorkload] = useState<ReviewerWorkloadItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = {
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      };
      const [sumRes, dateRes, workRes] = await Promise.all([
        reportService.getSummary(params),
        reportService.getByDateRange(params),
        reportService.getReviewerWorkload(),
      ]);
      setSummary(sumRes);
      setByDate(dateRes);
      setWorkload(workRes);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to load reports.'));
    } finally {
      setLoading(false);
    }
  }, [dateFrom, dateTo]);

  useEffect(() => {
    void loadReports();
  }, [loadReports]);

  const handleExportCsv = async () => {
    try {
      const blob = await reportService.exportCsv({
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'claims_report.csv';
      a.click();
      URL.revokeObjectURL(url);
      toast.success('CSV report downloaded.');
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'CSV export failed.'));
    }
  };

  if (loading) return <LoadingSpinner label="Generating reports..." />;
  if (error || !summary) return <ErrorAlert message={error || 'Failed to load.'} onRetry={loadReports} />;

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Reports &amp; Analytics</h4>
          <p className="text-muted small mb-0">Financial totals, date-range metrics, and CSV export</p>
        </div>
        <button
          type="button"
          className="btn btn-primary btn-sm d-inline-flex align-items-center gap-2"
          onClick={handleExportCsv}
        >
          <Download size={15} /> Export CSV
        </button>
      </div>

      <div className="card border-0 shadow-sm mb-4">
        <div className="card-body row g-2 align-items-end">
          <div className="col-md-3">
            <label className="form-label small fw-semibold">From Incident Date</label>
            <input
              type="date"
              className="form-control form-control-sm"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
            />
          </div>
          <div className="col-md-3">
            <label className="form-label small fw-semibold">To Incident Date</label>
            <input
              type="date"
              className="form-control form-control-sm"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
            />
          </div>
          <div className="col-md-3">
            <button
              type="button"
              className="btn btn-outline-secondary btn-sm"
              onClick={() => {
                setDateFrom('');
                setDateTo('');
              }}
            >
              Clear Filters
            </button>
          </div>
        </div>
      </div>

      <div className="row g-3 mb-4">
        <div className="col-md-3">
          <StatCard title="Total Claims" value={summary.total_claims} icon={<span />} />
        </div>
        <div className="col-md-3">
          <StatCard title="Total Claimed" value={formatCurrency(summary.total_claimed_amount)} icon={<span />} />
        </div>
        <div className="col-md-3">
          <StatCard title="Total Approved" value={formatCurrency(summary.total_approved_amount)} icon={<span />} />
        </div>
        <div className="col-md-3">
          <StatCard title="Reviewers Tracked" value={workload.length} icon={<span />} />
        </div>
      </div>

      <div className="card border-0 shadow-sm">
        <div className="card-header bg-white border-bottom py-3">
          <h6 className="fw-semibold mb-0">Claims by Incident Date</h6>
        </div>
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light small">
              <tr>
                <th>Date</th>
                <th>Claim Count</th>
                <th>Total Claimed Amount</th>
              </tr>
            </thead>
            <tbody className="small">
              {byDate.length === 0 ? (
                <tr>
                  <td colSpan={3} className="text-center py-4 text-muted">
                    No claims in selected date range.
                  </td>
                </tr>
              ) : (
                byDate.map((row) => (
                  <tr key={row.claim_date}>
                    <td>{formatDate(row.claim_date)}</td>
                    <td>{row.count}</td>
                    <td>{formatCurrency(row.total_claimed_amount)}</td>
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
