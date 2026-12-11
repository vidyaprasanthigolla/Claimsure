import { api } from './api';
import type { MessageResponse, TokenResponse, User } from '../types';

export interface RegisterPayload {
  email: string;
  full_name: string;
  phone?: string | null;
  password: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export const authService = {
  async register(payload: RegisterPayload): Promise<User> {
    const { data } = await api.post<User>('/auth/register', payload);
    return data;
  },

  async login(payload: LoginPayload): Promise<TokenResponse> {
    const { data } = await api.post<TokenResponse>('/auth/login', payload);
    return data;
  },

  async getCurrentUser(): Promise<User> {
    const { data } = await api.get<User>('/auth/me');
    return data;
  },

  async updateProfile(payload: { full_name?: string; phone?: string | null }): Promise<User> {
    const { data } = await api.put<User>('/auth/me', payload);
    return data;
  },

  async changePassword(payload: {
    current_password: string;
    new_password: string;
  }): Promise<MessageResponse> {
    const { data } = await api.post<MessageResponse>('/auth/change-password', payload);
    return data;
  },

  async logout(): Promise<void> {
    await api.post('/auth/logout');
  },
};
