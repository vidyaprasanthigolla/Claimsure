import { api } from './api';
import type {
  CustomerPolicy,
  CustomerPolicyStatus,
  PaginatedResponse,
  Policy,
  PolicyCategory,
} from '../types';

export interface PolicyListParams {
  category?: PolicyCategory;
  is_active?: boolean;
  search?: string;
  page?: number;
  page_size?: number;
}

export interface PolicyCreatePayload {
  policy_code: string;
  name: string;
  category: PolicyCategory;
  description?: string;
  coverage_limit: string;
  deductible_amount: string;
  premium_amount: string;
  duration_days: number;
  allowed_claim_types: string[];
  eligibility_rules: {
    min_days_active: number;
    max_claims_per_policy: number | null;
    require_documents: boolean;
  };
  is_active: boolean;
}

export interface PolicyUpdatePayload {
  name?: string;
  category?: PolicyCategory;
  description?: string;
  coverage_limit?: string;
  deductible_amount?: string;
  premium_amount?: string;
  duration_days?: number;
  allowed_claim_types?: string[];
  is_active?: boolean;
}

export interface CustomerPolicyCreatePayload {
  customer_id: number;
  policy_id: number;
  start_date: string;
  expiry_date?: string;
  custom_coverage_limit?: string;
}

export const policyService = {
  async listPolicies(params: PolicyListParams = {}): Promise<PaginatedResponse<Policy>> {
    const { data } = await api.get<PaginatedResponse<Policy>>('/policies', { params });
    return data;
  },

  async createPolicy(payload: PolicyCreatePayload): Promise<Policy> {
    const { data } = await api.post<Policy>('/policies', payload);
    return data;
  },

  async updatePolicy(policyId: number, payload: PolicyUpdatePayload): Promise<Policy> {
    const { data } = await api.patch<Policy>(`/policies/${policyId}`, payload);
    return data;
  },

  async setPolicyStatus(policyId: number, isActive: boolean): Promise<Policy> {
    const { data } = await api.patch<Policy>(`/policies/${policyId}/status`, {
      is_active: isActive,
    });
    return data;
  },

  async listCustomerPolicies(params: {
    customer_id?: number;
    status?: CustomerPolicyStatus;
    page?: number;
    page_size?: number;
  } = {}): Promise<PaginatedResponse<CustomerPolicy>> {
    const { data } = await api.get<PaginatedResponse<CustomerPolicy>>(
      '/customer-policies',
      { params }
    );
    return data;
  },

  async getCustomerPolicy(id: number): Promise<CustomerPolicy> {
    const { data } = await api.get<CustomerPolicy>(`/customer-policies/${id}`);
    return data;
  },

  async issueCustomerPolicy(payload: CustomerPolicyCreatePayload): Promise<CustomerPolicy> {
    const { data } = await api.post<CustomerPolicy>('/customer-policies', payload);
    return data;
  },
};
