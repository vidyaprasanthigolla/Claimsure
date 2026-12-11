import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { LoginPage } from '../pages/auth/LoginPage';
import { authService } from '../services/authService';

describe('LoginPage', () => {
  it('displays validation errors when submitted empty', async () => {
    render(
      <MemoryRouter initialEntries={['/login']}>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByText(/enter a valid email address/i)).toBeInTheDocument();
    expect(await screen.findByText(/password is required/i)).toBeInTheDocument();
  });

  it('logs in customer and redirects to customer dashboard', async () => {
    vi.spyOn(authService, 'login').mockResolvedValueOnce({
      access_token: 'mock-jwt-token',
      token_type: 'bearer',
      expires_in_minutes: 60,
      user: {
        id: 1,
        email: 'customer@claimsure.example.com',
        full_name: 'Jordan Taylor',
        phone: null,
        role: 'CUSTOMER',
        is_active: true,
        created_at: '2026-12-10T00:00:00Z',
        updated_at: '2026-12-10T00:00:00Z',
      },
    });

    render(
      <MemoryRouter initialEntries={['/login']}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/customer/dashboard" element={<div>Customer Dashboard Mock</div>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'customer@claimsure.example.com' },
    });
    fireEvent.change(screen.getByLabelText(/^password$/i), {
      target: { value: 'CustomerPass123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByText('Customer Dashboard Mock')).toBeInTheDocument();
    });
    sessionStorage.clear();
  });
});
