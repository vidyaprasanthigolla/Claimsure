import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Upload } from 'lucide-react';
import { toast } from 'react-toastify';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { claimService } from '../../services/claimService';
import { policyService } from '../../services/policyService';
import type { ClaimType, CustomerPolicy } from '../../types';
import { extractApiErrorMessage, formatBytes, formatCurrency } from '../../utils/formatters';
import {
  ALLOWED_FILE_EXTENSIONS,
  claimCreateSchema,
  type ClaimCreateFormValues,
  validateUploadFile,
} from '../../validations/schemas';

const CLAIM_TYPES: ClaimType[] = [
  'MEDICAL',
  'ACCIDENT',
  'PROPERTY_DAMAGE',
  'THEFT',
  'HOSPITALIZATION',
  'NATURAL_DISASTER',
  'OTHER',
];

export function SubmitClaimPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const preselectedPolicyId = searchParams.get('policyId');

  const [policies, setPolicies] = useState<CustomerPolicy[]>([]);
  const [loadingPolicies, setLoadingPolicies] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [fileError, setFileError] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState<number>(0);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ClaimCreateFormValues>({
    resolver: zodResolver(claimCreateSchema),
    defaultValues: {
      customer_policy_id: preselectedPolicyId ? Number(preselectedPolicyId) : undefined,
      claim_type: 'MEDICAL',
      submit_immediately: true,
    },
  });

  useEffect(() => {
    const loadPolicies = async () => {
      try {
        const res = await policyService.listCustomerPolicies({
          status: 'ACTIVE',
          page: 1,
          page_size: 50,
        });
        setPolicies(res.items);
      } catch (err) {
        setLoadError(extractApiErrorMessage(err, 'Failed to load active policies.'));
      } finally {
        setLoadingPolicies(false);
      }
    };
    void loadPolicies();
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFileError(null);
    const selected = Array.from(e.target.files || []);
    for (const file of selected) {
      const errMsg = validateUploadFile(file);
      if (errMsg) {
        setFileError(errMsg);
        return;
      }
    }
    setFiles(selected);
  };

  const onSubmit = async (values: ClaimCreateFormValues) => {
    setSubmitError(null);
    setUploadProgress(0);
    try {
      const claim = await claimService.createClaim({
        customer_policy_id: values.customer_policy_id,
        claim_type: values.claim_type,
        title: values.title,
        incident_location: values.incident_location,
        claimed_amount: Number(values.claimed_amount).toFixed(2),
        incident_date: values.incident_date,
        description: values.description,
        submit_immediately: values.submit_immediately,
      });

      if (files.length > 0) {
        for (let i = 0; i < files.length; i++) {
          await claimService.uploadDocument(claim.id, files[i], 'SUPPORTING_DOCUMENT', (pct) => {
            setUploadProgress(Math.round(((i + pct / 100) / files.length) * 100));
          });
        }
      }

      toast.success(
        values.submit_immediately
          ? `Claim ${claim.claim_number} submitted successfully.`
          : `Draft ${claim.claim_number} saved.`
      );
      navigate(`/customer/claims/${claim.id}`);
    } catch (err) {
      setSubmitError(extractApiErrorMessage(err, 'Failed to submit claim.'));
    }
  };

  if (loadingPolicies) return <LoadingSpinner label="Loading active policies..." />;
  if (loadError) return <ErrorAlert message={loadError} />;

  return (
    <div style={{ maxWidth: '760px' }}>
      <div className="mb-4">
        <h4 className="fw-bold mb-1">Submit New Insurance Claim</h4>
        <p className="text-muted small mb-0">
          Provide incident details and attach supporting documentation
        </p>
      </div>

      {submitError && <ErrorAlert message={submitError} />}

      <div className="card border-0 shadow-sm">
        <div className="card-body p-4">
          <form onSubmit={handleSubmit(onSubmit)} noValidate>
            <div className="mb-3">
              <label htmlFor="claim-policy" className="form-label small fw-semibold">
                Select Policy
              </label>
              <select
                id="claim-policy"
                className={`form-select ${errors.customer_policy_id ? 'is-invalid' : ''}`}
                {...register('customer_policy_id')}
              >
                <option value="">-- Select an active policy --</option>
                {policies.map((cp) => (
                  <option key={cp.id} value={cp.id}>
                    {cp.policy_number} — {cp.policy?.name} (Limit:{' '}
                    {formatCurrency(cp.custom_coverage_limit ?? cp.policy?.coverage_limit)})
                  </option>
                ))}
              </select>
              {errors.customer_policy_id && (
                <div className="invalid-feedback">{errors.customer_policy_id.message}</div>
              )}
            </div>

            <div className="row g-3 mb-3">
              <div className="col-md-7">
                <label htmlFor="claim-title" className="form-label small fw-semibold">
                  Claim Title
                </label>
                <input
                  id="claim-title"
                  type="text"
                  className={`form-control ${errors.title ? 'is-invalid' : ''}`}
                  placeholder="e.g., Outpatient Clinic Visit"
                  {...register('title')}
                />
                {errors.title && <div className="invalid-feedback">{errors.title.message}</div>}
              </div>
              <div className="col-md-5">
                <label htmlFor="incident-location" className="form-label small fw-semibold">
                  Incident Location
                </label>
                <input
                  id="incident-location"
                  type="text"
                  className={`form-control ${errors.incident_location ? 'is-invalid' : ''}`}
                  placeholder="City / Hospital / Address"
                  {...register('incident_location')}
                />
                {errors.incident_location && (
                  <div className="invalid-feedback">{errors.incident_location.message}</div>
                )}
              </div>
            </div>

            <div className="row g-3 mb-3">
              <div className="col-md-4">
                <label htmlFor="claim-type" className="form-label small fw-semibold">
                  Claim Type
                </label>
                <select
                  id="claim-type"
                  className={`form-select ${errors.claim_type ? 'is-invalid' : ''}`}
                  {...register('claim_type')}
                >
                  {CLAIM_TYPES.map((ct) => (
                    <option key={ct} value={ct}>
                      {ct.replace(/_/g, ' ')}
                    </option>
                  ))}
                </select>
                {errors.claim_type && (
                  <div className="invalid-feedback">{errors.claim_type.message}</div>
                )}
              </div>

              <div className="col-md-4">
                <label htmlFor="claim-amount" className="form-label small fw-semibold">
                  Claimed Amount (USD)
                </label>
                <input
                  id="claim-amount"
                  type="number"
                  step="0.01"
                  min="0.01"
                  className={`form-control ${errors.claimed_amount ? 'is-invalid' : ''}`}
                  placeholder="1250.00"
                  {...register('claimed_amount')}
                />
                {errors.claimed_amount && (
                  <div className="invalid-feedback">{errors.claimed_amount.message}</div>
                )}
              </div>

              <div className="col-md-4">
                <label htmlFor="incident-date" className="form-label small fw-semibold">
                  Incident Date
                </label>
                <input
                  id="incident-date"
                  type="date"
                  className={`form-control ${errors.incident_date ? 'is-invalid' : ''}`}
                  {...register('incident_date')}
                />
                {errors.incident_date && (
                  <div className="invalid-feedback">{errors.incident_date.message}</div>
                )}
              </div>
            </div>

            <div className="mb-3">
              <label htmlFor="claim-desc" className="form-label small fw-semibold">
                Incident Description
              </label>
              <textarea
                id="claim-desc"
                rows={4}
                className={`form-control ${errors.description ? 'is-invalid' : ''}`}
                placeholder="Describe what happened, location, and medical/repair details..."
                {...register('description')}
              />
              {errors.description && (
                <div className="invalid-feedback">{errors.description.message}</div>
              )}
            </div>

            <div className="mb-3">
              <label htmlFor="claim-files" className="form-label small fw-semibold">
                Supporting Documents (Optional)
              </label>
              <input
                id="claim-files"
                type="file"
                multiple
                className={`form-control ${fileError ? 'is-invalid' : ''}`}
                accept={ALLOWED_FILE_EXTENSIONS.join(',')}
                onChange={handleFileChange}
              />
              <div className="form-text">
                Allowed: {ALLOWED_FILE_EXTENSIONS.join(', ')} (Max 5 MB per file).
              </div>
              {fileError && <div className="text-danger small mt-1">{fileError}</div>}
              {files.length > 0 && (
                <ul className="list-group list-group-flush mt-2 border rounded">
                  {files.map((f) => (
                    <li
                      key={f.name}
                      className="list-group-item d-flex justify-content-between small py-2"
                    >
                      <span>{f.name}</span>
                      <span className="text-muted">{formatBytes(f.size)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {uploadProgress > 0 && uploadProgress < 100 && (
              <div className="progress mb-3" style={{ height: '6px' }}>
                <div
                  className="progress-bar"
                  role="progressbar"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            )}

            <div className="form-check mb-4">
              <input
                id="submit-immediately"
                type="checkbox"
                className="form-check-input"
                {...register('submit_immediately')}
              />
              <label htmlFor="submit-immediately" className="form-check-label small">
                Submit immediately for eligibility verification and reviewer assignment
              </label>
            </div>

            <div className="d-flex gap-2">
              <button
                type="submit"
                className="btn btn-primary d-inline-flex align-items-center gap-2"
                disabled={isSubmitting || policies.length === 0}
              >
                <Upload size={16} />
                <span>{isSubmitting ? 'Submitting...' : 'Submit Claim'}</span>
              </button>
              <button
                type="button"
                className="btn btn-outline-secondary"
                onClick={() => navigate('/customer/claims')}
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
