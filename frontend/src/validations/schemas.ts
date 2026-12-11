import { z } from 'zod';

export const ALLOWED_FILE_EXTENSIONS = ['.pdf', '.png', '.jpg', '.jpeg', '.txt'];
export const MAX_UPLOAD_SIZE_BYTES = 5 * 1024 * 1024; // 5 MB

export const loginSchema = z.object({
  email: z.string().trim().email('Enter a valid email address.'),
  password: z.string().min(1, 'Password is required.'),
});

export const registerSchema = z
  .object({
    full_name: z.string().trim().min(2, 'Full name must be at least 2 characters.').max(150),
    email: z.string().trim().email('Enter a valid email address.'),
    phone: z
      .string()
      .trim()
      .optional()
      .refine(
        (val) => !val || /^[+\d\s\-()]{7,30}$/.test(val),
        'Phone number contains invalid characters.'
      ),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters.')
      .max(128)
      .refine(
        (val) => /[a-zA-Z]/.test(val) && /\d/.test(val),
        'Password must include at least one letter and one digit.'
      ),
    confirmPassword: z.string().min(1, 'Please confirm your password.'),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Passwords do not match.',
    path: ['confirmPassword'],
  });

export const claimCreateSchema = z.object({
  customer_policy_id: z.coerce.number().int().positive('Select a valid policy.'),
  claim_type: z.enum([
    'MEDICAL',
    'ACCIDENT',
    'PROPERTY_DAMAGE',
    'THEFT',
    'HOSPITALIZATION',
    'NATURAL_DISASTER',
    'OTHER',
  ]),
  title: z.string().trim().min(3, 'Claim title must be at least 3 characters.').max(200),
  incident_location: z
    .string()
    .trim()
    .min(2, 'Incident location must be at least 2 characters.')
    .max(255),
  claimed_amount: z
    .string()
    .trim()
    .refine((val) => {
      const n = Number(val);
      return !Number.isNaN(n) && n > 0;
    }, 'Claimed amount must be greater than 0.'),
  incident_date: z
    .string()
    .min(1, 'Incident date is required.')
    .refine((val) => {
      const today = new Date().toISOString().slice(0, 10);
      return val <= today;
    }, 'Incident date cannot be in the future.'),
  description: z
    .string()
    .trim()
    .min(10, 'Description must be at least 10 characters.')
    .max(4000),
  submit_immediately: z.boolean().default(true),
});

export const claimDecisionSchema = z
  .object({
    decision: z.enum(['UNDER_REVIEW', 'ADDITIONAL_INFO_REQUIRED', 'APPROVED', 'REJECTED']),
    approved_amount: z.string().trim().optional(),
    reviewer_notes: z.string().trim().max(2000).optional(),
    rejection_reason: z.string().trim().max(2000).optional(),
  })
  .superRefine((data, ctx) => {
    if (data.decision === 'REJECTED' && (!data.rejection_reason || !data.rejection_reason.trim())) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: 'Rejection reason is mandatory when rejecting a claim.',
        path: ['rejection_reason'],
      });
    }
    if (
      data.decision === 'ADDITIONAL_INFO_REQUIRED' &&
      (!data.reviewer_notes || !data.reviewer_notes.trim())
    ) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: 'Reviewer notes are mandatory when requesting additional information.',
        path: ['reviewer_notes'],
      });
    }
    if (data.decision === 'APPROVED' && data.approved_amount && data.approved_amount.trim()) {
      const n = Number(data.approved_amount);
      if (Number.isNaN(n) || n <= 0) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          message: 'Approved amount must be greater than 0.',
          path: ['approved_amount'],
        });
      }
    }
  });

export const policyCreateSchema = z
  .object({
    policy_code: z
      .string()
      .trim()
      .min(3, 'Policy code must be at least 3 characters.')
      .max(50),
    name: z.string().trim().min(3, 'Policy name must be at least 3 characters.').max(150),
    category: z.enum(['HEALTH', 'AUTO', 'HOME', 'LIFE', 'TRAVEL']),
    description: z.string().trim().max(2000).optional(),
    coverage_limit: z.string().refine((v) => Number(v) > 0, 'Coverage limit must be > 0.'),
    deductible_amount: z.string().refine((v) => Number(v) >= 0, 'Deductible must be >= 0.'),
    premium_amount: z.string().refine((v) => Number(v) > 0, 'Premium must be > 0.'),
    duration_days: z.coerce.number().int().min(1).max(3650),
    allowed_claim_types: z.array(z.string()).min(1, 'Select at least one allowed claim type.'),
    min_days_active: z.coerce.number().int().min(0).max(3650).default(0),
    require_documents: z.boolean().default(false),
  })
  .refine((data) => Number(data.deductible_amount) < Number(data.coverage_limit), {
    message: 'Deductible must be strictly less than coverage limit.',
    path: ['deductible_amount'],
  });

export const adminUserCreateSchema = z.object({
  full_name: z.string().trim().min(2).max(150),
  email: z.string().trim().email(),
  phone: z.string().trim().optional(),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters.')
    .refine((val) => /[a-zA-Z]/.test(val) && /\d/.test(val), 'Include letter + digit.'),
  role: z.enum(['CUSTOMER', 'REVIEWER', 'ADMIN']),
});

export const customerPolicyIssueSchema = z
  .object({
    customer_id: z.coerce.number().int().positive('Select a customer.'),
    policy_id: z.coerce.number().int().positive('Select a policy product.'),
    start_date: z.string().min(1, 'Start date is required.'),
    expiry_date: z.string().optional(),
    custom_coverage_limit: z.string().optional(),
  })
  .refine(
    (data) => !data.expiry_date || data.expiry_date >= data.start_date,
    { message: 'Expiry date cannot be earlier than start date.', path: ['expiry_date'] }
  );

export function validateUploadFile(file: File): string | null {
  const dotIdx = file.name.lastIndexOf('.');
  const ext = dotIdx >= 0 ? file.name.slice(dotIdx).toLowerCase() : '';
  if (!ALLOWED_FILE_EXTENSIONS.includes(ext)) {
    return `Unsupported file type "${ext || 'unknown'}". Allowed: ${ALLOWED_FILE_EXTENSIONS.join(', ')}`;
  }
  if (file.size === 0) {
    return `File "${file.name}" is empty.`;
  }
  if (file.size > MAX_UPLOAD_SIZE_BYTES) {
    return `File "${file.name}" exceeds the 5 MB maximum upload size.`;
  }
  return null;
}

export type LoginFormValues = z.infer<typeof loginSchema>;
export type RegisterFormValues = z.infer<typeof registerSchema>;
export type ClaimCreateFormValues = z.infer<typeof claimCreateSchema>;
export type ClaimDecisionFormValues = z.infer<typeof claimDecisionSchema>;
export type PolicyCreateFormValues = z.infer<typeof policyCreateSchema>;
export type AdminUserCreateFormValues = z.infer<typeof adminUserCreateSchema>;
export type CustomerPolicyIssueFormValues = z.infer<typeof customerPolicyIssueSchema>;
