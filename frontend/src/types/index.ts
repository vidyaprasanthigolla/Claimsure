export type UserRole = 'CUSTOMER' | 'REVIEWER' | 'ADMIN';

export type PolicyCategory = 'HEALTH' | 'AUTO' | 'HOME' | 'LIFE' | 'TRAVEL';

export type CustomerPolicyStatus = 'ACTIVE' | 'EXPIRED' | 'CANCELLED' | 'SUSPENDED';

export type ClaimStatus =
  | 'DRAFT'
  | 'SUBMITTED'
  | 'UNDER_REVIEW'
  | 'ADDITIONAL_INFO_REQUIRED'
  | 'RESUBMITTED'
  | 'APPROVED'
  | 'REJECTED'
  | 'CANCELLED';

export type ClaimType =
  | 'MEDICAL'
  | 'ACCIDENT'
  | 'PROPERTY_DAMAGE'
  | 'THEFT'
  | 'HOSPITALIZATION'
  | 'NATURAL_DISASTER'
  | 'OTHER';

export type NotificationType =
  | 'CLAIM_SUBMITTED'
  | 'REVIEWER_ASSIGNED'
  | 'ADDITIONAL_INFO_REQUIRED'
  | 'CLAIM_RESUBMITTED'
  | 'CLAIM_APPROVED'
  | 'CLAIM_REJECTED'
  | 'GENERAL';

export interface PaginationMeta {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  meta: PaginationMeta;
}

export interface MessageResponse {
  success: boolean;
  message: string;
}

export interface ApiErrorDetail {
  field?: string;
  message: string;
  type?: string;
}

export interface ApiErrorResponse {
  success: false;
  error: {
    code: string;
    message: string;
    details: ApiErrorDetail[] | string[] | null;
    request_id: string;
  };
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: User;
}

export interface EligibilityRulesConfig {
  min_days_active: number;
  max_claims_per_policy: number | null;
  require_documents: boolean;
}

export interface Policy {
  id: number;
  policy_code: string;
  name: string;
  category: PolicyCategory;
  description: string | null;
  coverage_limit: string;
  deductible_amount: string;
  premium_amount: string;
  duration_days: number;
  allowed_claim_types: string[];
  eligibility_rules: Partial<EligibilityRulesConfig>;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CustomerPolicy {
  id: number;
  policy_number: string;
  customer_id: number;
  policy_id: number;
  start_date: string;
  expiry_date: string;
  custom_coverage_limit: string | null;
  status: CustomerPolicyStatus;
  created_at: string;
  updated_at: string;
  policy: Policy | null;
}

export interface EligibilityRuleOutcome {
  rule: string;
  passed: boolean;
  message: string;
}

export interface EligibilityCheckResult {
  eligible: boolean;
  checked_at: string;
  outcomes: EligibilityRuleOutcome[];
}

export interface Claim {
  id: number;
  claim_number: string;
  customer_id: number;
  customer_policy_id: number;
  assigned_reviewer_id: number | null;
  claim_type: ClaimType;
  title: string | null;
  incident_location: string | null;
  claimed_amount: string;
  approved_amount: string | null;
  incident_date: string;
  description: string;
  status: ClaimStatus;
  eligibility_passed: boolean;
  eligibility_summary: {
    eligible?: boolean;
    checked_at?: string;
    outcomes?: EligibilityRuleOutcome[];
  } | null;
  reviewer_notes: string | null;
  rejection_reason: string | null;
  submitted_at: string | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ClaimHistory {
  id: number;
  claim_id: number;
  changed_by_id: number;
  from_status: string | null;
  to_status: string;
  action: string;
  comment: string | null;
  created_at: string;
}

export interface ClaimDocument {
  id: number;
  claim_id: number;
  uploaded_by_id: number;
  original_filename: string;
  stored_filename: string;
  content_type: string;
  file_extension: string;
  file_size_bytes: number;
  sha256_checksum: string;
  document_type: string;
  created_at: string;
}

export interface ClaimAssignment {
  id: number;
  claim_id: number;
  reviewer_id: number;
  assigned_by_id: number;
  notes: string | null;
  is_active: boolean;
  assigned_at: string;
  unassigned_at: string | null;
}

export interface Notification {
  id: number;
  user_id: number;
  claim_id: number | null;
  notification_type: NotificationType;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface ClaimsByStatusItem {
  status: string;
  count: number;
  total_claimed_amount: string;
  total_approved_amount: string;
}

export interface ClaimsByDateRangeItem {
  claim_date: string;
  count: number;
  total_claimed_amount: string;
}

export interface ReviewerWorkloadItem {
  reviewer_id: number;
  reviewer_name: string;
  reviewer_email: string;
  assigned_total: number;
  under_review_count: number;
  approved_count: number;
  rejected_count: number;
}

export interface DashboardStatistics {
  total_claims: number;
  pending_claims: number;
  approved_claims: number;
  rejected_claims: number;
  total_claimed_amount: string;
  total_approved_amount: string;
  by_status: ClaimsByStatusItem[];
}

export interface AuditLog {
  id: number;
  user_id: number | null;
  action: string;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown> | null;
  ip_address: string | null;
  request_id: string | null;
  created_at: string;
}
