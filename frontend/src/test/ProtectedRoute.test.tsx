import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { ProtectedRoute } from '../routes/ProtectedRoute';

describe('ProtectedRoute', () => {
  it('redirects unauthenticated users to /login', async () => {
    sessionStorage.clear();
    render(
      <MemoryRouter initialEntries={['/customer/dashboard']}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<div>Login Screen</div>} />
            <Route element={<ProtectedRoute />}>
              <Route path="/customer/dashboard" element={<div>Private Dashboard</div>} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText('Login Screen')).toBeInTheDocument();
  });
});
