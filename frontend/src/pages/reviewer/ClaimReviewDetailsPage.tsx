import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Download, ShieldAlert, XCircle } from 'lucide-react';
import { toast } from 'react-toastify';
import { ClaimStatusBadge } from '../../components/claims/ClaimStatusBadge';
import { ClaimTimeline } from '../../components/claims/ClaimTimeline';
import { ConfirmDialog } from '../../components/common/ConfirmDialog';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { claimService } from '../../services/claimService';
import { policyService } from '../../services/policyService';
import type {
  Claim,
  ClaimDocument,
  ClaimHistory,
  CustomerPolicy,
  EligibilityCheckResult,
} from '../../types';
import {
  extractApiErrorMessage,
  formatBytes,
  formatCurrency,
  formatDate,
} from '../../utils/formatters';
import { claimDecisionSchema, type ClaimDecisionFormValues } from '../../validations/schemas';

export function ClaimReviewDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const claimId = Number(id);

  const [claim, setClaim] = useState<Claim | null>(null);
  const [policy, setPolicy] = useState<CustomerPolicy | null>(null);
  const [documents, setDocuments] = useState<ClaimDocument[]>([]);
  const [history, setHistory] = useState<ClaimHistory[]>([]);
  const [eligibility, setEligibility] = useState<EligibilityCheckResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pendingDecision, setPendingDecision] = useState<ClaimDecisionFormValues | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    watch,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ClaimDecisionFormValues>({
    resolver: zodResolver(claimDecisionSchema),
    defaultValues: {
      decision: 'APPROVED',
    },
  });

  const selectedDecision = watch('decision');

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const claimData = await claimService.getClaim(claimId);
      const [cpData, docsData, histData] = await Promise.all([
        policyService.getCustomerPolicy(claimData.customer_policy_id),
        claimService.listDocuments(claimId),
        claimService.getClaimHistory(claimId),
      ]);
      setClaim(claimData);
      setPolicy(cpData);
      setDocuments(docsData);
      setHistory(histData);
      if (claimData.eligibility_summary?.outcomes) {
        setEligibility({
          eligible: Boolean(claimData.eligibility_passed),
          checked_at: claimData.eligibility_summary.checked_at || claimData.updated_at,
          outcomes: claimData.eligibility_summary.outcomes,
        });
      }
      reset({
        decision: 'APPROVED',
        approved_amount: claimData.claimed_amount,
        reviewer_notes: '',
        rejection_reason: '',
      });
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to load claim for review.'));
    } finally {
      setLoading(false);
    }
  }, [claimId, reset]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleRunEligibility = async () => {
    try {
      const res = await claimService.checkEligibility(claimId);
      setEligibility(res);
      toast.info(res.eligible ? 'All eligibility checks passed.' : 'Some eligibility checks failed.');
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Eligibility check failed.'));
    }
  };

  const handleDownload = async (doc: ClaimDocument) => {
    try {
      const blob = await claimService.downloadDocumentBlob(doc.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = doc.original_filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to download document.'));
    }
  };

  const confirmAndSubmitDecision = async () => {
    if (!pendingDecision) return;
    setSubmitting(true);
    try {
      await claimService.decideClaim(claimId, {
        decision: pendingDecision.decision,
        approved_amount:
          pendingDecision.decision === 'APPROVED' && pendingDecision.approved_amount
            ? Number(pendingDecision.approved_amount).toFixed(2)
            : undefined,
        reviewer_notes: pendingDecision.reviewer_notes || undefined,
        rejection_reason: pendingDecision.rejection_reason || undefined,
      });
      toast.success(`Decision "${pendingDecision.decision}" recorded.`);
      setPendingDecision(null);
      await loadAll();
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Failed to submit decision.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading claim review..." />;
  if (error || !claim) return <ErrorAlert message={error || 'Claim not found.'} onRetry={loadAll} />;

  const isDecidable = ['SUBMITTED', 'UNDER_REVIEW', 'RESUBMITTED'].includes(claim.status);

  return (
    <div>
      <div className="mb-3">
        <Link to="/reviewer/claims" className="text-decoration-none small d-inline-flex align-items-center gap-1">
          <ArrowLeft size={15} /> Back to Assigned Claims
        </Link>
      </div>

      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">Review: {claim.claim_number}</h4>
          <span className="text-muted small">
            Customer #{claim.customer_id} &middot; Incident {formatDate(claim.incident_date)}
          </span>
        </div>
        <ClaimStatusBadge status={claim.status} />
      </div>

      <div className="row g-4">
        <div className="col-lg-7">
          <div className="card border-0 shadow-sm mb-4">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Claim &amp; Policy Summary</h6>
            </div>
            <div className="card-body small">
              <div className="row g-3 mb-3">
                <div className="col-sm-6">
                  <div className="text-muted">Policy Number</div>
                  <div className="fw-semibold">{policy?.policy_number ?? `#${claim.customer_policy_id}`}</div>
                </div>
                <div className="col-sm-6">
                  <div className="text-muted">Coverage Limit</div>
                  <div className="fw-semibold">
                    {formatCurrency(policy?.custom_coverage_limit ?? policy?.policy?.coverage_limit)}
                  </div>
                </div>
                <div className="col-sm-6">
                  <div className="text-muted">Claim Type</div>
                  <div className="fw-semibold">{claim.claim_type}</div>
                </div>
                <div className="col-sm-6">
                  <div className="text-muted">Claimed Amount</div>
                  <div className="fw-semibold">{formatCurrency(claim.claimed_amount)}</div>
                </div>
              </div>
              <div className="text-muted">Incident Description</div>
              <p className="mb-0">{claim.description}</p>
            </div>
          </div>

          <div className="card border-0 shadow-sm mb-4">
            <div className="card-header bg-white border-bottom py-3 d-flex justify-content-between align-items-center">
              <h6 className="fw-semibold mb-0">Eligibility Validation Results</h6>
              <button
                type="button"
                className="btn btn-outline-primary btn-sm"
                onClick={handleRunEligibility}
              >
                Re-run Checks
              </button>
            </div>
            <div className="card-body small">
              {eligibility && eligibility.outcomes.length > 0 ? (
                <ul className="list-group list-group-flush">
                  {eligibility.outcomes.map((o) => (
                    <li
                      key={o.rule}
                      className="list-group-item d-flex align-items-start gap-2 px-0"
                    >
                      {o.passed ? (
                        <CheckCircle2 size={16} className="text-success mt-1 flex-shrink-0" />
                      ) : (
                        <XCircle size={16} className="text-danger mt-1 flex-shrink-0" />
                      )}
                      <div>
                        <div className="fw-semibold">{o.rule}</div>
                        <div className="text-muted">{o.message}</div>
                      </div>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="text-muted">
                  Baseline eligibility status:{' '}
                  <strong>{claim.eligibility_passed ? 'Passed' : 'Not Passed'}</strong>
                </div>
              )}
            </div>
          </div>

          <div className="card border-0 shadow-sm">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Supporting Documents ({documents.length})</h6>
            </div>
            <div className="card-body p-0">
              {documents.length === 0 ? (
                <div className="p-4 text-center text-muted small">No documents attached.</div>
              ) : (
                <ul className="list-group list-group-flush">
                  {documents.map((doc) => (
                    <li
                      key={doc.id}
                      className="list-group-item d-flex align-items-center justify-content-between small"
                    >
                      <div>
                        <div className="fw-semibold">{doc.original_filename}</div>
                        <div className="text-muted">
                          {doc.document_type} &middot; {formatBytes(doc.file_size_bytes)}
                        </div>
                      </div>
                      <button
                        type="button"
                        className="btn btn-outline-secondary btn-sm"
                        onClick={() => handleDownload(doc)}
                      >
                        <Download size={14} /> Download
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>

        <div className="col-lg-5">
          {isDecidable ? (
            <div className="card border-0 shadow-sm mb-4">
              <div className="card-header bg-white border-bottom py-3 d-flex align-items-center gap-2">
                <ShieldAlert size={17} className="text-primary" />
                <h6 className="fw-semibold mb-0">Submit Review Decision</h6>
              </div>
              <div className="card-body">
                <form
                  onSubmit={handleSubmit((vals) => setPendingDecision(vals))}
                  noValidate
                >
                  <div className="mb-3">
                    <label className="form-label small fw-semibold">Decision</label>
                    <select className="form-select form-select-sm" {...register('decision')}>
                      <option value="APPROVED">Approve Claim</option>
                      <option value="REJECTED">Reject Claim</option>
                      <option value="ADDITIONAL_INFO_REQUIRED">Request Additional Info</option>
                      <option value="UNDER_REVIEW">Mark Under Review</option>
                    </select>
                  </div>

                  {selectedDecision === 'APPROVED' && (
                    <div className="mb-3">
                      <label className="form-label small fw-semibold">Approved Amount (USD)</label>
                      <input
                        type="number"
                        step="0.01"
                        className={`form-control form-control-sm ${
                          errors.approved_amount ? 'is-invalid' : ''
                        }`}
                        {...register('approved_amount')}
                      />
                      {errors.approved_amount && (
                        <div className="invalid-feedback">{errors.approved_amount.message}</div>
                      )}
                    </div>
                  )}

                  {selectedDecision === 'REJECTED' && (
                    <div className="mb-3">
                      <label className="form-label small fw-semibold">
                        Rejection Reason <span className="text-danger">*</span>
                      </label>
                      <textarea
                        rows={3}
                        className={`form-control form-control-sm ${
                          errors.rejection_reason ? 'is-invalid' : ''
                        }`}
                        placeholder="Mandatory explanation for rejecting the claim..."
                        {...register('rejection_reason')}
                      />
                      {errors.rejection_reason && (
                        <div className="invalid-feedback">{errors.rejection_reason.message}</div>
                      )}
                    </div>
                  )}

                  <div className="mb-3">
                    <label className="form-label small fw-semibold">
                      Reviewer Notes{' '}
                      {selectedDecision === 'ADDITIONAL_INFO_REQUIRED' && (
                        <span className="text-danger">*</span>
                      )}
                    </label>
                    <textarea
                      rows={3}
                      className={`form-control form-control-sm ${
                        errors.reviewer_notes ? 'is-invalid' : ''
                      }`}
                      placeholder="Add evaluation notes or requested documentation..."
                      {...register('reviewer_notes')}
                    />
                    {errors.reviewer_notes && (
                      <div className="invalid-feedback">{errors.reviewer_notes.message}</div>
                    )}
                  </div>

                  <button type="submit" className="btn btn-primary btn-sm w-100">
                    Record Decision
                  </button>
                </form>
              </div>
            </div>
          ) : (
            <div className="alert alert-info small mb-4">
              This claim is currently in <strong>{claim.status}</strong> status and cannot be decided right now.
            </div>
          )}

          <div className="card border-0 shadow-sm">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Claim History</h6>
            </div>
            <div className="card-body">
              <ClaimTimeline history={history} />
            </div>
          </div>
        </div>
      </div>

      <ConfirmDialog
        isOpen={Boolean(pendingDecision)}
        title="Confirm Claim Decision"
        message={`Are you sure you want to set claim ${claim.claim_number} to ${pendingDecision?.decision}?`}
        confirmLabel="Confirm Decision"
        confirmVariant={pendingDecision?.decision === 'REJECTED' ? 'danger' : 'primary'}
        isSubmitting={submitting}
        onConfirm={confirmAndSubmitDecision}
        onCancel={() => setPendingDecision(null)}
      />
    </div>
  );
}
