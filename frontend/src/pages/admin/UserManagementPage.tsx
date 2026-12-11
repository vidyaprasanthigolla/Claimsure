import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Search, UserPlus } from 'lucide-react';
import { toast } from 'react-toastify';
import { ConfirmDialog } from '../../components/common/ConfirmDialog';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationBar } from '../../components/common/PaginationBar';
import { userService } from '../../services/userService';
import type { PaginationMeta, User, UserRole } from '../../types';
import { extractApiErrorMessage, formatDate } from '../../utils/formatters';
import { adminUserCreateSchema, type AdminUserCreateFormValues } from '../../validations/schemas';

export function UserManagementPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState<UserRole | ''>('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [toggleTarget, setToggleTarget] = useState<User | null>(null);
  const [busy, setBusy] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<AdminUserCreateFormValues>({
    resolver: zodResolver(adminUserCreateSchema),
    defaultValues: { role: 'REVIEWER' },
  });

  const loadUsers = useCallback(
    async (page = 1) => {
      setLoading(true);
      setError(null);
      try {
        const res = await userService.listUsers({
          role: roleFilter || undefined,
          search: search.trim() || undefined,
          page,
          page_size: 10,
        });
        setUsers(res.items);
        setMeta(res.meta);
      } catch (err) {
        setError(extractApiErrorMessage(err, 'Failed to load users.'));
      } finally {
        setLoading(false);
      }
    },
    [roleFilter, search]
  );

  useEffect(() => {
    void loadUsers(1);
  }, [loadUsers]);

  const onCreateUser = async (values: AdminUserCreateFormValues) => {
    try {
      await userService.createUser(values);
      toast.success(`User ${values.email} created.`);
      setShowCreateModal(false);
      reset();
      await loadUsers(1);
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to create user.'));
    }
  };

  const handleToggleStatus = async () => {
    if (!toggleTarget) return;
    setBusy(true);
    try {
      await userService.setUserStatus(toggleTarget.id, !toggleTarget.is_active);
      toast.success(`User status updated.`);
      setToggleTarget(null);
      await loadUsers(meta.page);
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to update user status.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">User Management</h4>
          <p className="text-muted small mb-0">Manage customers, reviewers, and administrators</p>
        </div>
        <button
          type="button"
          className="btn btn-primary btn-sm d-inline-flex align-items-center gap-1"
          onClick={() => setShowCreateModal(true)}
        >
          <UserPlus size={15} /> Create User
        </button>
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
                placeholder="Search by name or email..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>
          <div className="col-md-3">
            <select
              className="form-select form-select-sm"
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value as UserRole | '')}
            >
              <option value="">All Roles</option>
              <option value="CUSTOMER">CUSTOMER</option>
              <option value="REVIEWER">REVIEWER</option>
              <option value="ADMIN">ADMIN</option>
            </select>
          </div>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading users..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={() => loadUsers(meta.page)} />
      ) : (
        <div className="card border-0 shadow-sm">
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0">
              <thead className="table-light small">
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th className="text-end">Action</th>
                </tr>
              </thead>
              <tbody className="small">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>#{u.id}</td>
                    <td className="fw-semibold">{u.full_name}</td>
                    <td>{u.email}</td>
                    <td>
                      <span className="badge bg-light text-dark border">{u.role}</span>
                    </td>
                    <td>
                      <span
                        className={`badge ${
                          u.is_active ? 'bg-success-subtle text-success' : 'bg-secondary-subtle text-secondary'
                        }`}
                      >
                        {u.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td>{formatDate(u.created_at)}</td>
                    <td className="text-end">
                      <button
                        type="button"
                        className={`btn btn-sm ${
                          u.is_active ? 'btn-outline-danger' : 'btn-outline-success'
                        }`}
                        onClick={() => setToggleTarget(u)}
                      >
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card-footer bg-white border-top">
            <PaginationBar meta={meta} onPageChange={(p) => loadUsers(p)} />
          </div>
        </div>
      )}

      {showCreateModal && (
        <div className="modal d-block" style={{ backgroundColor: 'rgba(15, 37, 68, 0.45)' }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content border-0 shadow">
              <div className="modal-header">
                <h5 className="modal-title fs-6 fw-bold">Create User</h5>
                <button
                  type="button"
                  className="btn-close"
                  onClick={() => setShowCreateModal(false)}
                />
              </div>
              <form onSubmit={handleSubmit(onCreateUser)} noValidate>
                <div className="modal-body small">
                  <div className="mb-2">
                    <label className="form-label fw-semibold">Full Name</label>
                    <input
                      className={`form-control form-control-sm ${errors.full_name ? 'is-invalid' : ''}`}
                      {...register('full_name')}
                    />
                  </div>
                  <div className="mb-2">
                    <label className="form-label fw-semibold">Email</label>
                    <input
                      type="email"
                      className={`form-control form-control-sm ${errors.email ? 'is-invalid' : ''}`}
                      {...register('email')}
                    />
                  </div>
                  <div className="mb-2">
                    <label className="form-label fw-semibold">Password</label>
                    <input
                      type="password"
                      className={`form-control form-control-sm ${errors.password ? 'is-invalid' : ''}`}
                      {...register('password')}
                    />
                    {errors.password && (
                      <div className="invalid-feedback">{errors.password.message}</div>
                    )}
                  </div>
                  <div className="mb-2">
                    <label className="form-label fw-semibold">Role</label>
                    <select className="form-select form-select-sm" {...register('role')}>
                      <option value="CUSTOMER">CUSTOMER</option>
                      <option value="REVIEWER">REVIEWER</option>
                      <option value="ADMIN">ADMIN</option>
                    </select>
                  </div>
                </div>
                <div className="modal-footer">
                  <button
                    type="button"
                    className="btn btn-outline-secondary btn-sm"
                    onClick={() => setShowCreateModal(false)}
                  >
                    Cancel
                  </button>
                  <button type="submit" className="btn btn-primary btn-sm" disabled={isSubmitting}>
                    {isSubmitting ? 'Creating...' : 'Create User'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        isOpen={Boolean(toggleTarget)}
        title="Confirm User Status Change"
        message={`Are you sure you want to ${toggleTarget?.is_active ? 'deactivate' : 'activate'} ${toggleTarget?.email}?`}
        confirmLabel={toggleTarget?.is_active ? 'Deactivate' : 'Activate'}
        confirmVariant={toggleTarget?.is_active ? 'danger' : 'success'}
        isSubmitting={busy}
        onConfirm={handleToggleStatus}
        onCancel={() => setToggleTarget(null)}
      />
    </div>
  );
}
