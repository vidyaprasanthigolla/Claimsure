import { useCallback, useEffect, useState } from 'react';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationBar } from '../../components/common/PaginationBar';
import { reportService } from '../../services/reportService';
import type { AuditLog, PaginationMeta } from '../../types';
import { extractApiErrorMessage, formatDateTime } from '../../utils/formatters';

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 25,
    total_items: 0,
    total_pages: 0,
  });
  const [entityType, setEntityType] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadLogs = useCallback(
    async (page = 1) => {
      setLoading(true);
      setError(null);
      try {
        const res = await reportService.listAuditLogs({
          entity_type: entityType.trim() || undefined,
          page,
          page_size: 25,
        });
        setLogs(res.items);
        setMeta(res.meta);
      } catch (err) {
        setError(extractApiErrorMessage(err, 'Failed to load audit logs.'));
      } finally {
        setLoading(false);
      }
    },
    [entityType]
  );

  useEffect(() => {
    void loadLogs(1);
  }, [loadLogs]);

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Security &amp; Audit Logs</h4>
          <p className="text-muted small mb-0">Immutable operational trail across the platform</p>
        </div>
        <select
          className="form-select form-select-sm w-auto"
          value={entityType}
          onChange={(e) => setEntityType(e.target.value)}
        >
          <option value="">All Entities</option>
          <option value="User">User</option>
          <option value="Policy">Policy</option>
          <option value="CustomerPolicy">CustomerPolicy</option>
          <option value="Claim">Claim</option>
          <option value="ClaimDocument">ClaimDocument</option>
          <option value="ClaimAssignment">ClaimAssignment</option>
        </select>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading audit logs..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={() => loadLogs(meta.page)} />
      ) : (
        <div className="card border-0 shadow-sm">
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0">
              <thead className="table-light small">
                <tr>
                  <th>Timestamp</th>
                  <th>User ID</th>
                  <th>Action</th>
                  <th>Entity</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody className="small">
                {logs.map((log) => (
                  <tr key={log.id}>
                    <td className="text-nowrap">{formatDateTime(log.created_at)}</td>
                    <td>{log.user_id ? `#${log.user_id}` : 'System'}</td>
                    <td>
                      <code>{log.action}</code>
                    </td>
                    <td>
                      {log.entity_type} #{log.entity_id}
                    </td>
                    <td>
                      <code className="text-muted">
                        {log.details ? JSON.stringify(log.details) : '—'}
                      </code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card-footer bg-white border-top">
            <PaginationBar meta={meta} onPageChange={(p) => loadLogs(p)} />
          </div>
        </div>
      )}
    </div>
  );
}
