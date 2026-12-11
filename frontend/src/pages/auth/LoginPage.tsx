import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, LogIn } from 'lucide-react';
import { toast } from 'react-toastify';
import { AuthLayout } from '../../layouts/AuthLayout';
import { getRoleHomePath, useAuth } from '../../context/AuthContext';
import { extractApiErrorMessage } from '../../utils/formatters';
import { loginSchema, type LoginFormValues } from '../../validations/schemas';

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      const user = await login(values);
      toast.success(`Welcome back, ${user.full_name}`);
      navigate(getRoleHomePath(user.role), { replace: true });
    } catch (err) {
      setServerError(extractApiErrorMessage(err, 'Unable to sign in.'));
    }
  };

  return (
    <AuthLayout>
      <h4 className="fw-bold text-dark mb-1">Sign In</h4>
      <p className="text-muted small mb-4">Access your ClaimSure account</p>

      {serverError && (
        <div className="alert alert-danger py-2 small" role="alert">
          {serverError}
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} noValidate>
        <div className="mb-3">
          <label htmlFor="login-email" className="form-label small fw-semibold">
            Email Address
          </label>
          <input
            id="login-email"
            type="email"
            className={`form-control ${errors.email ? 'is-invalid' : ''}`}
            placeholder="name@example.com"
            {...register('email')}
          />
          {errors.email && <div className="invalid-feedback">{errors.email.message}</div>}
        </div>

        <div className="mb-4">
          <label htmlFor="login-password" className="form-label small fw-semibold">
            Password
          </label>
          <div className="input-group">
            <input
              id="login-password"
              type={showPassword ? 'text' : 'password'}
              className={`form-control ${errors.password ? 'is-invalid' : ''}`}
              placeholder="Enter password"
              {...register('password')}
            />
            <button
              type="button"
              className="btn btn-outline-secondary"
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              onClick={() => setShowPassword((prev) => !prev)}
            >
              {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
            {errors.password && (
              <div className="invalid-feedback">{errors.password.message}</div>
            )}
          </div>
        </div>

        <button
          type="submit"
          className="btn btn-primary w-100 d-flex align-items-center justify-content-center gap-2"
          disabled={isSubmitting}
        >
          <LogIn size={16} />
          <span>{isSubmitting ? 'Signing in...' : 'Sign In'}</span>
        </button>
      </form>

      <div className="text-center mt-4 small text-muted">
        New customer?{' '}
        <Link to="/register" className="fw-semibold text-decoration-none">
          Create an account
        </Link>
      </div>
    </AuthLayout>
  );
}
