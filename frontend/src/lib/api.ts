import { Platform } from 'react-native';

import { queryClient } from '@/lib/queryClient';
import { mapRoleSummary, useAuthStore } from '@/stores/authStore';
import { createApiClient } from './apiClient';
import { env } from './env';
import { tokenStorage } from './tokenStorage';
import type {
  ApprovalDecisionResponse,
  ApprovalQueueResponse,
  AssociationSubmitRequest,
  AuthSessionResponse,
  CoachProfileResponse,
  CoachProfileUpsertRequest,
  CreateTournamentRequest,
  MeResponse,
  MyProfilesResponse,
  OrganizationDirectoryItem,
  OrganizationSubmissionResponse,
  OrganizationTypeSummary,
  OtpChallengeResponse,
  PlayerProfileResponse,
  PlayerProfileUpsertRequest,
  RoleAssignmentSummary,
  StateSummary,
  TokenRefreshResponse,
  TournamentStatus,
  TournamentSummary,
  VerificationStatus,
} from './types';

const REFRESH_TIMEOUT_MS = 15_000;

export function getClientType(): 'web' | 'mobile' {
  return Platform.OS === 'web' ? 'web' : 'mobile';
}

async function fetchRefreshedToken(): Promise<TokenRefreshResponse | null> {
  const clientType = getClientType();
  let storedRefresh: string | null = null;
  if (clientType === 'mobile') {
    storedRefresh = await tokenStorage.getRefreshToken();
    if (!storedRefresh) {
      return null;
    }
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REFRESH_TIMEOUT_MS);
  try {
    const response = await fetch(`${env.apiUrl}/api/v1/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      signal: controller.signal,
      body: JSON.stringify({
        refresh_token: storedRefresh,
        client_type: clientType,
      }),
    });
    if (!response.ok) {
      return null;
    }
    const data = (await response.json()) as TokenRefreshResponse;
    if (clientType === 'mobile' && data.refresh_token) {
      await tokenStorage.setRefreshToken(data.refresh_token);
    }
    return data;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export async function refreshAccessTokenRequest(): Promise<string | null> {
  const generation = useAuthStore.getState().sessionGeneration;
  const data = await fetchRefreshedToken();
  if (!data || useAuthStore.getState().sessionGeneration !== generation) {
    return null;
  }
  useAuthStore.getState().setAccessToken(data.access_token, generation);
  return data.access_token;
}

export const api = createApiClient({
  getAccessToken: () => useAuthStore.getState().accessToken,
  getGeneration: () => useAuthStore.getState().sessionGeneration,
  refreshAccessToken: refreshAccessTokenRequest,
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

export const authApi = {
  signup: (payload: { email: string; password: string; display_name: string }) =>
    api.request<OtpChallengeResponse>('/api/v1/auth/signup', {
      method: 'POST',
      body: JSON.stringify(payload),
      skipAuthRefresh: true,
    }),

  login: (payload: { email: string; password: string }) =>
    api.request<AuthSessionResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({
        ...payload,
        client_type: getClientType(),
      }),
      skipAuthRefresh: true,
    }),

  resendOtp: (challenge_token: string) =>
    api.request<OtpChallengeResponse>('/api/v1/auth/resend-otp', {
      method: 'POST',
      body: JSON.stringify({ challenge_token }),
      skipAuthRefresh: true,
    }),

  verifyOtp: (payload: { challenge_token: string; otp_code: string }) =>
    api.request<AuthSessionResponse>('/api/v1/auth/verify-otp', {
      method: 'POST',
      body: JSON.stringify({
        ...payload,
        client_type: getClientType(),
      }),
      skipAuthRefresh: true,
    }),

  me: (overrideAccessToken?: string) =>
    api.request<MeResponse>('/api/v1/auth/me', {
      ...(overrideAccessToken
        ? {
            headers: { Authorization: `Bearer ${overrideAccessToken}` },
            skipAuthRefresh: true,
          }
        : {}),
    }),

  switchContext: (payload: { role_code: string; organization_id: string | null }) =>
    api.request<RoleAssignmentSummary>('/api/v1/auth/context', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  logout: async () => {
    const clientType = getClientType();
    const refreshToken = clientType === 'mobile' ? await tokenStorage.getRefreshToken() : null;
    try {
      await api.request<void>('/api/v1/auth/logout', {
        method: 'POST',
        body: JSON.stringify({ refresh_token: refreshToken }),
        skipAuthRefresh: true,
      });
    } catch {
      // Clear local session even if backend logout fails.
    } finally {
      await useAuthStore.getState().clearSession();
    }
  },
};

export async function applyAuthSession(session: AuthSessionResponse): Promise<void> {
  if (getClientType() === 'mobile' && session.refresh_token) {
    await tokenStorage.setRefreshToken(session.refresh_token);
  }
  queryClient.clear();
  const roles = session.roles.map(mapRoleSummary);
  useAuthStore.getState().setSession({
    accessToken: session.access_token,
    user: {
      id: session.user.id,
      displayName: session.user.display_name,
      email: session.user.email,
      isEmailVerified: session.user.is_email_verified,
      status: session.user.status,
    },
    roles,
    activeContext: session.active_context ? mapRoleSummary(session.active_context) : roles[0] ?? null,
    requiresProfileSetup: session.requires_profile_setup,
    profileType: session.profile_type,
  });
}

export async function restoreSessionFromRefresh(): Promise<boolean> {
  const generation = useAuthStore.getState().sessionGeneration;
  const tokenData = await fetchRefreshedToken();
  if (!tokenData || useAuthStore.getState().sessionGeneration !== generation) {
    return false;
  }
  try {
    const me = await authApi.me(tokenData.access_token);
    if (useAuthStore.getState().sessionGeneration !== generation) {
      return false;
    }
    const roles = me.roles.map(mapRoleSummary);
    useAuthStore.getState().setSession({
      accessToken: tokenData.access_token,
      user: {
        id: me.user.id,
        displayName: me.user.display_name,
        email: me.user.email,
        isEmailVerified: me.user.is_email_verified,
        status: me.user.status,
      },
      roles,
      activeContext: me.active_context ? mapRoleSummary(me.active_context) : roles[0] ?? null,
      requiresProfileSetup: me.requires_profile_setup,
      profileType: me.profile_type,
    });
    return true;
  } catch {
    await useAuthStore.getState().clearSession();
    return false;
  }
}

let hydrationPromise: Promise<boolean> | null = null;

export function hydrateSessionOnce(): Promise<boolean> {
  if (useAuthStore.getState().accessToken) {
    return Promise.resolve(true);
  }
  if (!hydrationPromise) {
    hydrationPromise = restoreSessionFromRefresh().finally(() => {
      hydrationPromise = null;
    });
  }
  return hydrationPromise;
}

export const directoryApi = {
  listStates: () => api.request<StateSummary[]>('/api/v1/directory/states'),
  listOrganizationTypes: () =>
    api.request<OrganizationTypeSummary[]>('/api/v1/directory/organization-types'),
  listOrganizations: (params?: { stateId?: string; level?: string; parentOrgId?: string }) => {
    const query = new URLSearchParams();
    if (params?.stateId) query.set('state_id', params.stateId);
    if (params?.level) query.set('level', params.level);
    if (params?.parentOrgId) query.set('parent_org_id', params.parentOrgId);
    const qs = query.toString();
    return api.request<OrganizationDirectoryItem[]>(
      `/api/v1/directory/organizations${qs ? `?${qs}` : ''}`,
    );
  },
};

export const profilesApi = {
  getMyProfiles: () => api.request<MyProfilesResponse>('/api/v1/profiles/me'),
  savePlayer: (payload: PlayerProfileUpsertRequest) =>
    api.request<PlayerProfileResponse>('/api/v1/profiles/player', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  saveCoach: (payload: CoachProfileUpsertRequest) =>
    api.request<CoachProfileResponse>('/api/v1/profiles/coach', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  submitAssociation: (payload: AssociationSubmitRequest) =>
    api.request<OrganizationSubmissionResponse>('/api/v1/profiles/association', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  resubmitAssociation: (orgId: string, payload: AssociationSubmitRequest) =>
    api.request<OrganizationSubmissionResponse>(`/api/v1/profiles/association/${orgId}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
};

export const approvalsApi = {
  getQueue: (statusFilter: VerificationStatus = 'pending') =>
    api.request<ApprovalQueueResponse>(
      `/api/v1/approvals/queue?status_filter=${statusFilter}`,
    ),
  decideOrganization: (
    orgId: string,
    payload: { decision: 'approved' | 'rejected'; reason?: string },
  ) =>
    api.request<ApprovalDecisionResponse>(`/api/v1/approvals/organizations/${orgId}/decision`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  decideProfile: (
    profileType: 'player' | 'coach',
    profileId: string,
    payload: { decision: 'approved' | 'rejected'; reason?: string },
  ) =>
    api.request<ApprovalDecisionResponse>(
      `/api/v1/approvals/profiles/${profileType}/${profileId}/decision`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
    ),
};

export const tournamentsApi = {
  list: (statusFilter?: TournamentStatus) =>
    api.request<TournamentSummary[]>(
      statusFilter ? `/api/v1/tournaments?status=${statusFilter}` : '/api/v1/tournaments',
    ),
  create: (payload: CreateTournamentRequest) =>
    api.request<TournamentSummary>('/api/v1/tournaments', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateStatus: (tournamentId: string, status: TournamentStatus) =>
    api.request<TournamentSummary>(`/api/v1/tournaments/${tournamentId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
};
