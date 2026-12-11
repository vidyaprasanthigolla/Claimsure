import { api } from './api';
import type { PaginatedResponse, User, UserRole } from '../types';

export const userService = {
  async listUsers(params: {
    role?: UserRole;
    is_active?: boolean;
    search?: string;
    page?: number;
    page_size?: number;
  } = {}): Promise<PaginatedResponse<User>> {
    const { data } = await api.get<PaginatedResponse<User>>('/users', { params });
    return data;
  },

  async createUser(payload: {
    email: string;
    full_name: string;
    phone?: string;
    password: string;
    role: UserRole;
  }): Promise<User> {
    const { data } = await api.post<User>('/users', payload);
    return data;
  },

  async setUserStatus(userId: number, isActive: boolean): Promise<User> {
    const { data } = await api.patch<User>(`/users/${userId}/status`, {
      is_active: isActive,
    });
    return data;
  },
};
