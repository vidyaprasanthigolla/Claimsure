import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCheck } from 'lucide-react';
import { toast } from 'react-toastify';
import { EmptyState } from '../../components/common/EmptyState';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationBar } from '../../components/common/PaginationBar';
import { claimService } from '../../services/claimService';
import type { Notification, PaginationMeta } from '../../types';
import { extractApiErrorMessage, formatDateTime } from '../../utils/formatters';

export function NotificationsPage() {
  const [items, setItems] = useState<Notification[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 15,
    total_items: 0,
    total_pages: 0,
  });
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadNotifications = useCallback(
    async (page = 1) => {
      setLoading(true);
      setError(null);
      try {
        const res = await claimService.listNotifications({
          unread_only: unreadOnly,
          page,
          page_size: 15,
        });
        setItems(res.items);
        setMeta(res.meta);
      } catch (err) {
        setError(extractApiErrorMessage(err, 'Failed to load notifications.'));
      } finally {
        setLoading(false);
      }
    },
    [unreadOnly]
  );

  useEffect(() => {
    void loadNotifications(1);
  }, [loadNotifications]);

  const handleMarkRead = async (id: number) => {
    try {
      await claimService.markNotificationRead(id);
      await loadNotifications(meta.page);
    } catch (err) {
      toast.error(extractApiErrorMessage(err));
    }
  };

  const handleMarkAllRead = async () => {
    try {
      const res = await claimService.markAllNotificationsRead();
      toast.success(res.message);
      await loadNotifications(1);
    } catch (err) {
      toast.error(extractApiErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Notifications</h4>
          <p className="text-muted small mb-0">Claim status updates and reviewer requests</p>
        </div>
        <div className="d-flex align-items-center gap-2">
          <div className="form-check form-switch mb-0">
            <input
              id="unread-toggle"
              type="checkbox"
              className="form-check-input"
              checked={unreadOnly}
              onChange={(e) => setUnreadOnly(e.target.checked)}
            />
            <label htmlFor="unread-toggle" className="form-check-label small">
              Unread only
            </label>
          </div>
          <button
            type="button"
            className="btn btn-outline-primary btn-sm d-inline-flex align-items-center gap-1"
            onClick={handleMarkAllRead}
          >
            <CheckCheck size={15} /> Mark all read
          </button>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading notifications..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={() => loadNotifications(meta.page)} />
      ) : items.length === 0 ? (
        <EmptyState
          title="No Notifications"
          description="You are all caught up on claim updates."
        />
      ) : (
        <div className="card border-0 shadow-sm">
          <div className="list-group list-group-flush">
            {items.map((n) => (
              <div
                key={n.id}
                className={`list-group-item p-3 ${n.is_read ? 'bg-white' : 'bg-primary-subtle bg-opacity-25'}`}
              >
                <div className="d-flex flex-wrap justify-content-between gap-2 mb-1">
                  <div className="d-flex align-items-center gap-2">
                    <strong className="small">{n.title}</strong>
                    {!n.is_read && <span className="badge bg-primary">New</span>}
                  </div>
                  <small className="text-muted">{formatDateTime(n.created_at)}</small>
                </div>
                <p className="small text-secondary mb-2">{n.message}</p>
                <div className="d-flex gap-2">
                  {n.claim_id && (
                    <Link
                      to={`/customer/claims/${n.claim_id}`}
                      className="btn btn-outline-secondary btn-sm"
                    >
                      View Claim
                    </Link>
                  )}
                  {!n.is_read && (
                    <button
                      type="button"
                      className="btn btn-outline-primary btn-sm"
                      onClick={() => handleMarkRead(n.id)}
                    >
                      Mark Read
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
          <div className="card-footer bg-white border-top">
            <PaginationBar meta={meta} onPageChange={(p) => loadNotifications(p)} />
          </div>
        </div>
      )}
    </div>
  );
}
