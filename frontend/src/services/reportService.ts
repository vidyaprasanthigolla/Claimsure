import { api } from './api';
import type {
  AuditLog,
  ClaimStatus,
  ClaimsByDateRangeItem,
  DashboardStatistics,
  PaginatedResponse,
  ReviewerWorkloadItem,
} from '../types';

export const reportService = {
  async getSummary(params: { date_from?: string; date_to?: string } = {}): Promise<DashboardStatistics> {
    const { data } = await api.get<DashboardStatistics>('/reports/summary', { params });
    return data;
  },

  async getByDateRange(params: {
    date_from?: string;
    date_to?: string;
  } = {}): Promise<ClaimsByDateRangeItem[]> {
    const { data } = await api.get<ClaimsByDateRangeItem[]>('/reports/by-date-range', {
      params,
    });
    return data;
  },

  async getReviewerWorkload(): Promise<ReviewerWorkloadItem[]> {
    const { data } = await api.get<ReviewerWorkloadItem[]>('/reports/reviewer-workload');
    return data;
  },

  async exportCsv(params: {
    status?: ClaimStatus;
    date_from?: string;
    date_to?: string;
  } = {}): Promise<Blob> {
    const { data } = await api.get<Blob>('/reports/export/csv', {
      params,
      responseType: 'blob',
    });
    return data;
  },

  async listAuditLogs(params: {
    action?: string;
    entity_type?: string;
    page?: number;
    page_size?: number;
  } = {}): Promise<PaginatedResponse<AuditLog>> {
    const { data } = await api.get<PaginatedResponse<AuditLog>>('/reports/audit-logs', {
      params,
    });
    return data;
  },
};
