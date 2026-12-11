import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Link, useNavigate } from 'react-router-dom';
import { UserPlus } from 'lucide-react';
import { toast } from 'react-toastify';
import { AuthLayout } from '../../layouts/AuthLayout';
import { authService } from '../../services/authService';
import { extractApiErrorMessage } from '../../utils/formatters';
import { registerSchema, type RegisterFormValues } from '../../validations/schemas';

export function RegisterPage() {
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      await authService.register({
        full_name: values.full_name,
        email: values.email,
        phone: values.phone || null,
        password: values.password,
      });
      toast.success('Registration successful! Please sign in.');
      navigate('/login', { replace: true });
    } catch (err) {
      setServerError(extractApiErrorMessage(err, 'Registration failed.'));
    }
  };

  return (
    <AuthLayout>
      <h4 className="fw-bold text-dark mb-1">Create Customer Account</h4>
      <p className="text-muted small mb-4">Register to manage policies and submit claims</p>

      {serverError && (
        <div className="alert alert-danger py-2 small" role="alert">
          {serverError}
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} noValidate>
        <div className="mb-3">
          <label htmlFor="reg-name" className="form-label small fw-semibold">
            Full Name
          </label>
          <input
            id="reg-name"
            type="text"
            className={`form-control ${errors.full_name ? 'is-invalid' : ''}`}
            placeholder="Jordan Taylor"
            {...register('full_name')}
          />
          {errors.full_name && (
            <div className="invalid-feedback">{errors.full_name.message}</div>
          )}
        </div>

        <div className="mb-3">
          <label htmlFor="reg-email" className="form-label small fw-semibold">
            Email Address
          </label>
          <input
            id="reg-email"
            type="email"
            className={`form-control ${errors.email ? 'is-invalid' : ''}`}
            placeholder="jordan@example.com"
            {...register('email')}
          />
          {errors.email && <div className="invalid-feedback">{errors.email.message}</div>}
        </div>

        <div className="mb-3">
          <label htmlFor="reg-phone" className="form-label small fw-semibold">
            Phone (Optional)
          </label>
          <input
            id="reg-phone"
            type="text"
            className={`form-control ${errors.phone ? 'is-invalid' : ''}`}
            placeholder="+1-555-0102"
            {...register('phone')}
          />
          {errors.phone && <div className="invalid-feedback">{errors.phone.message}</div>}
        </div>

        <div className="mb-3">
          <label htmlFor="reg-password" className="form-label small fw-semibold">
            Password
          </label>
          <input
            id="reg-password"
            type="password"
            className={`form-control ${errors.password ? 'is-invalid' : ''}`}
            placeholder="At least 8 chars (letters + numbers)"
            {...register('password')}
          />
          {errors.password && (
            <div className="invalid-feedback">{errors.password.message}</div>
          )}
        </div>

        <div className="mb-4">
          <label htmlFor="reg-confirm" className="form-label small fw-semibold">
            Confirm Password
          </label>
          <input
            id="reg-confirm"
            type="password"
            className={`form-control ${errors.confirmPassword ? 'is-invalid' : ''}`}
            placeholder="Re-enter password"
            {...register('confirmPassword')}
          />
          {errors.confirmPassword && (
            <div className="invalid-feedback">{errors.confirmPassword.message}</div>
          )}
        </div>

        <button
          type="submit"
          className="btn btn-primary w-100 d-flex align-items-center justify-content-center gap-2"
          disabled={isSubmitting}
        >
          <UserPlus size={16} />
          <span>{isSubmitting ? 'Creating account...' : 'Register'}</span>
        </button>
      </form>

      <div className="text-center mt-4 small text-muted">
        Already have an account?{' '}
        <Link to="/login" className="fw-semibold text-decoration-none">
          Sign in
        </Link>
      </div>
    </AuthLayout>
  );
}
