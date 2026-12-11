import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { reportService } from '../../services/reportService';
import type { ReviewerWorkloadItem } from '../../types';
import { extractApiErrorMessage } from '../../utils/formatters';

export function ReviewerManagementPage() {
  const [workload, setWorkload] = useState<ReviewerWorkloadItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadWorkload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await reportService.getReviewerWorkload();
      setWorkload(data);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to load reviewer workload.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadWorkload();
  }, [loadWorkload]);

  if (loading) return <LoadingSpinner label="Loading reviewer workload..." />;
  if (error) return <ErrorAlert message={error} onRetry={loadWorkload} />;

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Reviewer Management &amp; Workload</h4>
          <p className="text-muted small mb-0">Monitor reviewer capacity and active assignments</p>
        </div>
        <Link to="/admin/claims" className="btn btn-primary btn-sm">
          Assign Claims
        </Link>
      </div>

      <div className="card border-0 shadow-sm">
        <div className="table-responsive">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light small">
              <tr>
                <th>Reviewer</th>
                <th>Email</th>
                <th>Assigned Total</th>
                <th>Under Review</th>
                <th>Approved</th>
                <th>Rejected</th>
              </tr>
            </thead>
            <tbody className="small">
              {workload.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-4 text-muted">
                    No reviewers found.
                  </td>
                </tr>
              ) : (
                workload.map((w) => (
                  <tr key={w.reviewer_id}>
                    <td className="fw-semibold">{w.reviewer_name}</td>
                    <td>{w.reviewer_email}</td>
                    <td>{w.assigned_total}</td>
                    <td>{w.under_review_count}</td>
                    <td className="text-success fw-semibold">{w.approved_count}</td>
                    <td className="text-danger fw-semibold">{w.rejected_count}</td>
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
