import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Download, Send, Trash2, Upload } from 'lucide-react';
import { toast } from 'react-toastify';
import { ClaimStatusBadge } from '../../components/claims/ClaimStatusBadge';
import { ClaimTimeline } from '../../components/claims/ClaimTimeline';
import { ConfirmDialog } from '../../components/common/ConfirmDialog';
import { ErrorAlert } from '../../components/common/ErrorAlert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { claimService } from '../../services/claimService';
import { policyService } from '../../services/policyService';
import type { Claim, ClaimDocument, ClaimHistory, CustomerPolicy } from '../../types';
import {
  extractApiErrorMessage,
  formatBytes,
  formatCurrency,
  formatDate,
} from '../../utils/formatters';
import { ALLOWED_FILE_EXTENSIONS, validateUploadFile } from '../../validations/schemas';

export function ClaimDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const claimId = Number(id);

  const [claim, setClaim] = useState<Claim | null>(null);
  const [policy, setPolicy] = useState<CustomerPolicy | null>(null);
  const [documents, setDocuments] = useState<ClaimDocument[]>([]);
  const [history, setHistory] = useState<ClaimHistory[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [resubmitComment, setResubmitComment] = useState('');
  const [actionBusy, setActionBusy] = useState(false);
  const [confirmCancelOpen, setConfirmCancelOpen] = useState(false);
  const [deleteDocTarget, setDeleteDocTarget] = useState<ClaimDocument | null>(null);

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
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to load claim details.'));
    } finally {
      setLoading(false);
    }
  }, [claimId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const errMsg = validateUploadFile(file);
    if (errMsg) {
      toast.error(errMsg);
      return;
    }
    setActionBusy(true);
    try {
      await claimService.uploadDocument(claimId, file);
      toast.success(`Uploaded ${file.name}`);
      await loadAll();
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Document upload failed.'));
    } finally {
      setActionBusy(false);
      e.target.value = '';
    }
  };

  const handleDownload = async (doc: ClaimDocument) => {
    try {
      const blob = await claimService.downloadDocumentBlob(doc.id);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = doc.original_filename;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to download document.'));
    }
  };

  const handleDeleteDocument = async () => {
    if (!deleteDocTarget) return;
    setActionBusy(true);
    try {
      await claimService.deleteDocument(deleteDocTarget.id);
      toast.success('Document removed.');
      setDeleteDocTarget(null);
      await loadAll();
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to delete document.'));
    } finally {
      setActionBusy(false);
    }
  };

  const handleSubmitDraft = async () => {
    setActionBusy(true);
    try {
      await claimService.submitDraftClaim(claimId);
      toast.success('Claim submitted for review.');
      await loadAll();
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to submit draft.'));
    } finally {
      setActionBusy(false);
    }
  };

  const handleResubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionBusy(true);
    try {
      await claimService.resubmitClaim(claimId, {
        comment: resubmitComment.trim() || 'Additional information provided.',
      });
      toast.success('Claim resubmitted successfully.');
      setResubmitComment('');
      await loadAll();
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to resubmit claim.'));
    } finally {
      setActionBusy(false);
    }
  };

  const handleCancelClaim = async () => {
    setActionBusy(true);
    try {
      await claimService.cancelClaim(claimId);
      toast.info('Claim cancelled.');
      setConfirmCancelOpen(false);
      await loadAll();
    } catch (err) {
      toast.error(extractApiErrorMessage(err, 'Unable to cancel claim.'));
    } finally {
      setActionBusy(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading claim details..." />;
  if (error || !claim) return <ErrorAlert message={error || 'Claim not found.'} onRetry={loadAll} />;

  const canCancel = ['DRAFT', 'SUBMITTED', 'ADDITIONAL_INFO_REQUIRED'].includes(claim.status);

  return (
    <div>
      <div className="mb-3">
        <Link to="/customer/claims" className="text-decoration-none small d-inline-flex align-items-center gap-1">
          <ArrowLeft size={15} /> Back to My Claims
        </Link>
      </div>

      <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
        <div>
          <h4 className="fw-bold mb-1">{claim.claim_number}</h4>
          <span className="text-muted small">Incident Date: {formatDate(claim.incident_date)}</span>
        </div>
        <div className="d-flex align-items-center gap-2">
          <ClaimStatusBadge status={claim.status} />
          {claim.status === 'DRAFT' && (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={actionBusy}
              onClick={handleSubmitDraft}
            >
              Submit Draft
            </button>
          )}
          {canCancel && (
            <button
              type="button"
              className="btn btn-outline-danger btn-sm"
              disabled={actionBusy}
              onClick={() => setConfirmCancelOpen(true)}
            >
              Cancel Claim
            </button>
          )}
        </div>
      </div>

      {claim.status === 'ADDITIONAL_INFO_REQUIRED' && (
        <div className="alert alert-warning border-warning mb-4">
          <h6 className="fw-bold mb-1">Additional Information Requested</h6>
          <p className="small mb-3">{claim.reviewer_notes || 'Please upload requested details.'}</p>
          <form onSubmit={handleResubmit} className="d-flex flex-wrap gap-2">
            <input
              type="text"
              className="form-control form-control-sm flex-grow-1"
              placeholder="Add response note for the reviewer..."
              value={resubmitComment}
              onChange={(e) => setResubmitComment(e.target.value)}
            />
            <button type="submit" className="btn btn-warning btn-sm d-inline-flex align-items-center gap-1" disabled={actionBusy}>
              <Send size={14} /> Resubmit Claim
            </button>
          </form>
        </div>
      )}

      {claim.status === 'REJECTED' && claim.rejection_reason && (
        <div className="alert alert-danger mb-4">
          <h6 className="fw-bold mb-1">Rejection Reason</h6>
          <p className="small mb-0">{claim.rejection_reason}</p>
        </div>
      )}

      <div className="row g-4">
        <div className="col-lg-7">
          <div className="card border-0 shadow-sm mb-4">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Claim &amp; Policy Details</h6>
            </div>
            <div className="card-body small">
              <div className="row g-3 mb-3">
                <div className="col-sm-6">
                  <div className="text-muted">Policy Number</div>
                  <div className="fw-semibold">{policy?.policy_number ?? `#${claim.customer_policy_id}`}</div>
                </div>
                <div className="col-sm-6">
                  <div className="text-muted">Claim Type</div>
                  <div className="fw-semibold">{claim.claim_type}</div>
                </div>
                <div className="col-sm-6">
                  <div className="text-muted">Claimed Amount</div>
                  <div className="fw-semibold">{formatCurrency(claim.claimed_amount)}</div>
                </div>
                <div className="col-sm-6">
                  <div className="text-muted">Approved Amount</div>
                  <div className="fw-semibold">
                    {claim.approved_amount ? formatCurrency(claim.approved_amount) : '—'}
                  </div>
                </div>
              </div>
              <div className="mb-2">
                <div className="text-muted">Description</div>
                <div>{claim.description}</div>
              </div>
              {claim.reviewer_notes && (
                <div className="mt-3 p-2 bg-light rounded">
                  <div className="text-muted fw-semibold">Reviewer Notes</div>
                  <div>{claim.reviewer_notes}</div>
                </div>
              )}
            </div>
          </div>

          <div className="card border-0 shadow-sm">
            <div className="card-header bg-white border-bottom py-3 d-flex align-items-center justify-content-between">
              <h6 className="fw-semibold mb-0">Supporting Documents ({documents.length})</h6>
              <label className="btn btn-outline-primary btn-sm mb-0 d-inline-flex align-items-center gap-1">
                <Upload size={14} /> Upload File
                <input
                  type="file"
                  hidden
                  accept={ALLOWED_FILE_EXTENSIONS.join(',')}
                  onChange={handleUpload}
                  disabled={actionBusy}
                />
              </label>
            </div>
            <div className="card-body p-0">
              {documents.length === 0 ? (
                <div className="p-4 text-center text-muted small">No documents uploaded.</div>
              ) : (
                <ul className="list-group list-group-flush">
                  {documents.map((doc) => (
                    <li
                      key={doc.id}
                      className="list-group-item d-flex align-items-center justify-content-between gap-2 small"
                    >
                      <div>
                        <div className="fw-semibold">{doc.original_filename}</div>
                        <div className="text-muted">
                          {doc.document_type} &middot; {formatBytes(doc.file_size_bytes)}
                        </div>
                      </div>
                      <div className="d-flex gap-2">
                        <button
                          type="button"
                          className="btn btn-outline-secondary btn-sm"
                          onClick={() => handleDownload(doc)}
                        >
                          <Download size={14} />
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline-danger btn-sm"
                          onClick={() => setDeleteDocTarget(doc)}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>

        <div className="col-lg-5">
          <div className="card border-0 shadow-sm">
            <div className="card-header bg-white border-bottom py-3">
              <h6 className="fw-semibold mb-0">Claim Timeline</h6>
            </div>
            <div className="card-body">
              <ClaimTimeline history={history} />
            </div>
          </div>
        </div>
      </div>

      <ConfirmDialog
        isOpen={confirmCancelOpen}
        title="Cancel Claim"
        message={`Are you sure you want to cancel claim ${claim.claim_number}? This action cannot be undone.`}
        confirmLabel="Yes, Cancel Claim"
        confirmVariant="danger"
        isSubmitting={actionBusy}
        onConfirm={handleCancelClaim}
        onCancel={() => setConfirmCancelOpen(false)}
      />

      <ConfirmDialog
        isOpen={Boolean(deleteDocTarget)}
        title="Delete Document"
        message={`Remove "${deleteDocTarget?.original_filename}" from this claim?`}
        confirmLabel="Delete"
        confirmVariant="danger"
        isSubmitting={actionBusy}
        onConfirm={handleDeleteDocument}
        onCancel={() => setDeleteDocTarget(null)}
      />
    </div>
  );
}
