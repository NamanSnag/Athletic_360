import { useAuthStore } from '@/stores/authStore';
import { createApiClient } from './apiClient';

export const api = createApiClient({
  getAccessToken: () => useAuthStore.getState().accessToken,
  getGeneration: () => useAuthStore.getState().sessionGeneration,
  // Phase 1 (P1.1-BE / P1.3-FE) wires POST /api/v1/auth/refresh here.
  refreshAccessToken: async () => null,
  onUnauthorized: async () => {
    await useAuthStore.getState().clearSession();
  },
});

export interface HealthStatus {
  status: 'ok';
  service: string;
  version: string;
  environment: string;
}

export interface SportSummary {
  id: string;
  code: string;
  name: string;
  is_active: boolean;
  rule_version: string;
}

export const systemApi = {
  getHealth: () => api.request<HealthStatus>('/health', { skipAuthRefresh: true }),
  listSports: () => api.request<SportSummary[]>('/api/v1/sports', { skipAuthRefresh: true }),
};
