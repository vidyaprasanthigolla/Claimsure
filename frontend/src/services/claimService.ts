import { api } from './api';
import type {
  Claim,
  ClaimAssignment,
  ClaimDocument,
  ClaimHistory,
  ClaimStatus,
  ClaimType,
  EligibilityCheckResult,
  MessageResponse,
  Notification,
  PaginatedResponse,
} from '../types';

export interface ClaimListParams {
  status?: ClaimStatus;
  claim_type?: ClaimType;
  date_from?: string;
  date_to?: string;
  search?: string;
  sort_by?: 'created_at' | 'incident_date' | 'claimed_amount' | 'status';
  sort_order?: 'asc' | 'desc';
  page?: number;
  page_size?: number;
}

export interface ClaimCreatePayload {
  customer_policy_id: number;
  claim_type: ClaimType;
  title?: string;
  incident_location?: string;
  claimed_amount: string;
  incident_date: string;
  description: string;
  submit_immediately: boolean;
}

export interface ClaimDecisionPayload {
  decision: 'UNDER_REVIEW' | 'ADDITIONAL_INFO_REQUIRED' | 'APPROVED' | 'REJECTED';
  approved_amount?: string;
  reviewer_notes?: string;
  rejection_reason?: string;
}

export const claimService = {
  async createClaim(payload: ClaimCreatePayload): Promise<Claim> {
    const { data } = await api.post<Claim>('/claims', payload);
    return data;
  },

  async listClaims(params: ClaimListParams = {}): Promise<PaginatedResponse<Claim>> {
    const { data } = await api.get<PaginatedResponse<Claim>>('/claims', { params });
    return data;
  },

  async getClaim(claimId: number): Promise<Claim> {
    const { data } = await api.get<Claim>(`/claims/${claimId}`);
    return data;
  },

  async submitDraftClaim(claimId: number): Promise<Claim> {
    const { data } = await api.post<Claim>(`/claims/${claimId}/submit`);
    return data;
  },

  async checkEligibility(claimId: number): Promise<EligibilityCheckResult> {
    const { data } = await api.post<EligibilityCheckResult>(
      `/claims/${claimId}/check-eligibility`
    );
    return data;
  },

  async decideClaim(claimId: number, payload: ClaimDecisionPayload): Promise<Claim> {
    const { data } = await api.post<Claim>(`/claims/${claimId}/decision`, payload);
    return data;
  },

  async resubmitClaim(
    claimId: number,
    payload: { claimed_amount?: string; description?: string; comment?: string }
  ): Promise<Claim> {
    const { data } = await api.post<Claim>(`/claims/${claimId}/resubmit`, payload);
    return data;
  },

  async reconsiderClaim(claimId: number, reason: string): Promise<Claim> {
    const { data } = await api.post<Claim>(`/claims/${claimId}/reconsider`, { reason });
    return data;
  },

  async cancelClaim(claimId: number): Promise<Claim> {
    const { data } = await api.post<Claim>(`/claims/${claimId}/cancel`);
    return data;
  },

  async getClaimHistory(claimId: number): Promise<ClaimHistory[]> {
    const { data } = await api.get<ClaimHistory[]>(`/claims/${claimId}/history`);
    return data;
  },

  async uploadDocument(
    claimId: number,
    file: File,
    documentType = 'SUPPORTING_DOCUMENT',
    onProgress?: (percent: number) => void
  ): Promise<ClaimDocument> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', documentType);
    const { data } = await api.post<ClaimDocument>(`/documents/claims/${claimId}`, formData, {
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
    return data;
  },

  async listDocuments(claimId: number): Promise<ClaimDocument[]> {
    const { data } = await api.get<ClaimDocument[]>(`/documents/claims/${claimId}`);
    return data;
  },

  async downloadDocumentBlob(documentId: number): Promise<Blob> {
    const { data } = await api.get<Blob>(`/documents/${documentId}/download`, {
      responseType: 'blob',
    });
    return data;
  },

  async deleteDocument(documentId: number): Promise<void> {
    await api.delete(`/documents/${documentId}`);
  },

  async assignClaim(payload: {
    claim_id: number;
    reviewer_id: number;
    notes?: string;
  }): Promise<ClaimAssignment> {
    const { data } = await api.post<ClaimAssignment>('/assignments', payload);
    return data;
  },

  async listMyAssignedClaims(params: {
    status?: ClaimStatus;
    page?: number;
    page_size?: number;
  } = {}): Promise<PaginatedResponse<Claim>> {
    const { data } = await api.get<PaginatedResponse<Claim>>('/assignments/my-claims', {
      params,
    });
    return data;
  },

  async getAssignmentHistory(claimId: number): Promise<ClaimAssignment[]> {
    const { data } = await api.get<ClaimAssignment[]>(
      `/assignments/claims/${claimId}/history`
    );
    return data;
  },

  async listNotifications(params: {
    unread_only?: boolean;
    page?: number;
    page_size?: number;
  } = {}): Promise<PaginatedResponse<Notification>> {
    const { data } = await api.get<PaginatedResponse<Notification>>('/notifications', {
      params,
    });
    return data;
  },

  async markNotificationRead(notificationId: number): Promise<Notification> {
    const { data } = await api.patch<Notification>(`/notifications/${notificationId}/read`);
    return data;
  },

  async markAllNotificationsRead(): Promise<MessageResponse> {
    const { data } = await api.post<MessageResponse>('/notifications/read-all');
    return data;
  },
};
