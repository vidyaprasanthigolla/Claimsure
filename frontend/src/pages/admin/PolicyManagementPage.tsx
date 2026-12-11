import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Plus, ShieldPlus } from 'lucide-react';
import { toast } from 'react-toastify';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { PaginationBar } from '../../components/common/PaginationBar';
import { policyService } from '../../services/policyService';
import { userService } from '../../services/userService';
import type { PaginationMeta, Policy, PolicyCategory, User } from '../../types';
import { extractApiErrorMessage, formatCurrency } from '../../utils/formatters';
import {
  customerPolicyIssueSchema,
  type CustomerPolicyIssueFormValues,
  policyCreateSchema,
  type PolicyCreateFormValues,
} from '../../validations/schemas';

const CLAIM_TYPES = ['MEDICAL', 'ACCIDENT', 'PROPERTY_DAMAGE', 'THEFT', 'HOSPITALIZATION', 'OTHER'];

export function PolicyManagementPage() {
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [customers, setCustomers] = useState<User[]>([]);
  const [meta, setMeta] = useState<PaginationMeta>({
    page: 1,
    page_size: 10,
    total_items: 0,
    total_pages: 0,
  });
  const [categoryFilter, setCategoryFilter] = useState<PolicyCategory | ''>('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showIssueModal, setShowIssueModal] = useState(false);

  const policyForm = useForm<PolicyCreateFormValues>({
    resolver: zodResolver(policyCreateSchema),
    defaultValues: {
      category: 'HEALTH',
      coverage_limit: '25000.00',
      deductible_amount: '500.00',
      premium_amount: '900.00',
      duration_days: 365,
      allowed_claim_types: ['MEDICAL', 'ACCIDENT'],
      min_days_active: 0,
      require_documents: false,
    },
  });

  const issueForm = useForm<CustomerPolicyIssueFormValues>({
    resolver: zodResolver(customerPolicyIssueSchema),
    defaultValues: {
      start_date: new Date().toISOString().slice(0, 10),
    },
  });

  const loadPolicies = useCallback(
    async (page = 1) => {
      setLoading(true);
      setError(null);
      try {
        const [polRes, custRes] = await Promise.all([
          policyService.listPolicies({
            category: categoryFilter || undefined,
            search: search.trim() || undefined,
            page,
            page_size: 10,
          }),
          userService.listUsers({ role: 'CUSTOMER', page: 1, page_size: 100 }),
        ]);
        setPolicies(polRes.items);
        setMeta(polRes.meta);
        setCustomers(custRes.items);
      } catch (err) {
        setError(extractApiErrorMessage(err, 'Failed to load policies.'));
      } finally {
        setLoading(false);
      }
    },
    [categoryFilter, search]
  );

  useEffect(() => {
    void loadPolicies(1);
  }, [loadPolicies]);

  const onCreatePolicy = async (values: PolicyCreateFormValues) => {
    try {
      await policyService.createPolicy({
        policy_code: values.policy_code,
        name: values.name,
        category: values.category,
        description: values.description || undefined,
        coverage_limit: Number(values.coverage_limit).toFixed(2),
        deductible_amount: Number(values.deductible_amount).toFixed(2),
        premium_amount: Number(values.premium_amount).toFixed(2),
        duration_days: values.duration_days,
        allowed_claim_types: values.allowed_claim_types,
        eligibility_rules: {
          min_days_active: values.min_days_active,
          max_claims_per_policy: 10,
          require_documents: values.require_documents,
        },
        is_active: true,
      });
      toast.success('Policy product created.');
      setShowCreateModal(false);
      policyForm.reset();
      await loadPolicies(1);
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to create policy.'));
    }
  };

  const onIssueCustomerPolicy = async (values: CustomerPolicyIssueFormValues) => {
    try {
      await policyService.issueCustomerPolicy({
        customer_id: values.customer_id,
        policy_id: values.policy_id,
        start_date: values.start_date,
        expiry_date: values.expiry_date || undefined,
        custom_coverage_limit: values.custom_coverage_limit || undefined,
      });
      toast.success('Policy issued to customer.');
      setShowIssueModal(false);
      issueForm.reset();
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to issue policy.'));
    }
  };

  const toggleStatus = async (p: Policy) => {
    try {
      await policyService.setPolicyStatus(p.id, !p.is_active);
      toast.success(`Policy ${p.policy_code} ${p.is_active ? 'deactivated' : 'activated'}.`);
      await loadPolicies(meta.page);
    } catch (err) {
      toast.error(extractApiErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Policy Management</h4>
          <p className="text-muted small mb-0">Create policy products and issue policies to customers</p>
        </div>
        <div className="d-flex gap-2">
          <button
            type="button"
            className="btn btn-outline-primary btn-sm d-inline-flex align-items-center gap-1"
            onClick={() => setShowIssueModal(true)}
          >
            <ShieldPlus size={15} /> Issue to Customer
          </button>
          <button
            type="button"
            className="btn btn-primary btn-sm d-inline-flex align-items-center gap-1"
            onClick={() => setShowCreateModal(true)}
          >
            <Plus size={15} /> Create Policy
          </button>
        </div>
      </div>

      <div className="card border-0 shadow-sm mb-3">
        <div className="card-body row g-2">
          <div className="col-md-4">
            <input
              type="text"
              className="form-control form-control-sm"
              placeholder="Search policy code or name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="col-md-3">
            <select
              className="form-select form-select-sm"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value as PolicyCategory | '')}
            >
              <option value="">All Categories</option>
              <option value="HEALTH">HEALTH</option>
              <option value="AUTO">AUTO</option>
              <option value="HOME">HOME</option>
              <option value="LIFE">LIFE</option>
              <option value="TRAVEL">TRAVEL</option>
            </select>
          </div>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading policies..." />
      ) : error ? (
        <ErrorAlert message={error} onRetry={() => loadPolicies(meta.page)} />
      ) : (
        <div className="card border-0 shadow-sm">
          <div className="table-responsive">
            <table className="table table-hover align-middle mb-0">
              <thead className="table-light small">
                <tr>
                  <th>Code</th>
                  <th>Name</th>
                  <th>Category</th>
                  <th>Coverage Limit</th>
                  <th>Premium</th>
                  <th>Status</th>
                  <th className="text-end">Action</th>
                </tr>
              </thead>
              <tbody className="small">
                {policies.map((p) => (
                  <tr key={p.id}>
                    <td className="fw-semibold">{p.policy_code}</td>
                    <td>{p.name}</td>
                    <td>{p.category}</td>
                    <td>{formatCurrency(p.coverage_limit)}</td>
                    <td>{formatCurrency(p.premium_amount)}</td>
                    <td>
                      <span
                        className={`badge ${
                          p.is_active ? 'bg-success-subtle text-success' : 'bg-secondary-subtle text-secondary'
                        }`}
                      >
                        {p.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="text-end">
                      <button
                        type="button"
                        className={`btn btn-sm ${
                          p.is_active ? 'btn-outline-danger' : 'btn-outline-success'
                        }`}
                        onClick={() => toggleStatus(p)}
                      >
                        {p.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card-footer bg-white border-top">
            <PaginationBar meta={meta} onPageChange={(p) => loadPolicies(p)} />
          </div>
        </div>
      )}

      {showCreateModal && (
        <div className="modal d-block" style={{ backgroundColor: 'rgba(15, 37, 68, 0.45)' }}>
          <div className="modal-dialog modal-lg modal-dialog-centered">
            <div className="modal-content border-0 shadow">
              <div className="modal-header">
                <h5 className="modal-title fs-6 fw-bold">Create Insurance Policy Product</h5>
                <button type="button" className="btn-close" onClick={() => setShowCreateModal(false)} />
              </div>
              <form onSubmit={policyForm.handleSubmit(onCreatePolicy)} noValidate>
                <div className="modal-body small row g-3">
                  <div className="col-md-4">
                    <label className="form-label fw-semibold">Policy Code</label>
                    <input className="form-control form-control-sm" placeholder="HLT-2026-PRO" {...policyForm.register('policy_code')} />
                  </div>
                  <div className="col-md-5">
                    <label className="form-label fw-semibold">Name</label>
                    <input className="form-control form-control-sm" {...policyForm.register('name')} />
                  </div>
                  <div className="col-md-3">
                    <label className="form-label fw-semibold">Category</label>
                    <select className="form-select form-select-sm" {...policyForm.register('category')}>
                      <option value="HEALTH">HEALTH</option>
                      <option value="AUTO">AUTO</option>
                      <option value="HOME">HOME</option>
                      <option value="LIFE">LIFE</option>
                      <option value="TRAVEL">TRAVEL</option>
                    </select>
                  </div>
                  <div className="col-md-4">
                    <label className="form-label fw-semibold">Coverage Limit ($)</label>
                    <input type="number" step="0.01" className="form-control form-control-sm" {...policyForm.register('coverage_limit')} />
                  </div>
                  <div className="col-md-4">
                    <label className="form-label fw-semibold">Deductible ($)</label>
                    <input type="number" step="0.01" className="form-control form-control-sm" {...policyForm.register('deductible_amount')} />
                  </div>
                  <div className="col-md-4">
                    <label className="form-label fw-semibold">Premium ($)</label>
                    <input type="number" step="0.01" className="form-control form-control-sm" {...policyForm.register('premium_amount')} />
                  </div>
                  <div className="col-12">
                    <label className="form-label fw-semibold">Allowed Claim Types</label>
                    <div className="d-flex flex-wrap gap-3">
                      {CLAIM_TYPES.map((ct) => (
                        <label key={ct} className="form-check-label d-inline-flex align-items-center gap-1">
                          <input type="checkbox" className="form-check-input" value={ct} {...policyForm.register('allowed_claim_types')} />
                          <span>{ct}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                </div>
                <div className="modal-footer">
                  <button type="button" className="btn btn-outline-secondary btn-sm" onClick={() => setShowCreateModal(false)}>Cancel</button>
                  <button type="submit" className="btn btn-primary btn-sm" disabled={policyForm.formState.isSubmitting}>
                    {policyForm.formState.isSubmitting ? 'Saving...' : 'Create Policy'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}

      {showIssueModal && (
        <div className="modal d-block" style={{ backgroundColor: 'rgba(15, 37, 68, 0.45)' }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content border-0 shadow">
              <div className="modal-header">
                <h5 className="modal-title fs-6 fw-bold">Issue Policy to Customer</h5>
                <button type="button" className="btn-close" onClick={() => setShowIssueModal(false)} />
              </div>
              <form onSubmit={issueForm.handleSubmit(onIssueCustomerPolicy)} noValidate>
                <div className="modal-body small">
                  <div className="mb-2">
                    <label className="form-label fw-semibold">Customer</label>
                    <select className="form-select form-select-sm" {...issueForm.register('customer_id')}>
                      <option value="">-- Select Customer --</option>
                      {customers.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.full_name} ({c.email})
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="mb-2">
                    <label className="form-label fw-semibold">Policy Product</label>
                    <select className="form-select form-select-sm" {...issueForm.register('policy_id')}>
                      <option value="">-- Select Policy --</option>
                      {policies.filter((p) => p.is_active).map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.policy_code} — {p.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="mb-2">
                    <label className="form-label fw-semibold">Start Date</label>
                    <input type="date" className="form-control form-control-sm" {...issueForm.register('start_date')} />
                  </div>
                </div>
                <div className="modal-footer">
                  <button type="button" className="btn btn-outline-secondary btn-sm" onClick={() => setShowIssueModal(false)}>Cancel</button>
                  <button type="submit" className="btn btn-primary btn-sm" disabled={issueForm.formState.isSubmitting}>
                    Issue Policy
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
