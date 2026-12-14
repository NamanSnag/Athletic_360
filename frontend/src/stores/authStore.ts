import { create } from 'zustand';

import { queryClient } from '@/lib/queryClient';
import { tokenStorage } from '@/lib/tokenStorage';
import type { ProfileType, RoleAssignmentSummary } from '@/lib/types';

export interface ActiveRoleContext {
  role: string;
  roleCode?: string;
  organizationId: string | null;
  organizationName: string | null;
  organizationLevel?: string | null;
}

export interface SessionUser {
  id: string;
  displayName: string;
  email?: string;
  isEmailVerified?: boolean;
  status?: string;
}

export interface PendingOtpChallenge {
  challengeToken: string;
  purpose: 'signup_email_otp';
  expiresInSeconds: number;
  maskedEmail: string;
  message: string;
  issuedAtMs: number;
}

const ADMIN_ROLE_CODES = new Set([
  'super_admin',
  'federation_admin',
  'association_admin',
  'club_admin',
]);

export function hasAdminRole(roles: ActiveRoleContext[]): boolean {
  return roles.some(
    (r) =>
      (r.roleCode && ADMIN_ROLE_CODES.has(r.roleCode)) ||
      r.role === 'Super Admin' ||
      r.role.endsWith('Admin'),
  );
}

export function isSuperAdminRole(roles: ActiveRoleContext[]): boolean {
  return roles.some((r) => r.roleCode === 'super_admin' || r.role === 'Super Admin');
}

interface AuthState {
  accessToken: string | null;
  user: SessionUser | null;
  roles: ActiveRoleContext[];
  activeContext: ActiveRoleContext | null;
  requiresProfileSetup: boolean;
  profileType: ProfileType | null;
  pendingOtpChallenge: PendingOtpChallenge | null;
  sessionGeneration: number;
  setSession: (payload: {
    accessToken: string;
    user: SessionUser;
    roles?: ActiveRoleContext[];
    activeContext?: ActiveRoleContext | null;
    requiresProfileSetup?: boolean;
    profileType?: ProfileType | null;
  }) => void;
  syncUserContext: (
    payload: {
      user: SessionUser;
      roles: ActiveRoleContext[];
      activeContext: ActiveRoleContext | null;
      requiresProfileSetup: boolean;
      profileType: ProfileType | null;
    },
    expectedGeneration: number,
  ) => void;
  setAccessToken: (accessToken: string, expectedGeneration: number) => void;
  setActiveContext: (context: ActiveRoleContext) => void;
  setProfileState: (requiresProfileSetup: boolean, profileType: ProfileType | null) => void;
  setPendingOtpChallenge: (challenge: PendingOtpChallenge | null) => void;
  clearSession: () => Promise<void>;
}

export function mapRoleSummary(role: RoleAssignmentSummary): ActiveRoleContext {
  return {
    role: role.role_name,
    roleCode: role.role_code,
    organizationId: role.organization_id,
    organizationName: role.organization_name,
    organizationLevel: role.organization_level,
  };
}

export const useAuthStore = create<AuthState>((set, get) => ({
  accessToken: null,
  user: null,
  roles: [],
  activeContext: null,
  requiresProfileSetup: false,
  profileType: null,
  pendingOtpChallenge: null,
  sessionGeneration: 0,

  setSession: ({
    accessToken,
    user,
    roles = [],
    activeContext = null,
    requiresProfileSetup = false,
    profileType = null,
  }) => {
    const prevUserId = get().user?.id;
    if (prevUserId !== user.id) {
      queryClient.clear();
    }
    set((state) => ({
      accessToken,
      user,
      roles,
      activeContext,
      requiresProfileSetup,
      profileType,
      pendingOtpChallenge: null,
      sessionGeneration: state.sessionGeneration + 1,
    }));
  },

  syncUserContext: (payload, expectedGeneration) =>
    set((state) => {
      if (state.sessionGeneration !== expectedGeneration || !state.accessToken) {
        return state;
      }
      return {
        user: payload.user,
        roles: payload.roles,
        activeContext: payload.activeContext,
        requiresProfileSetup: payload.requiresProfileSetup,
        profileType: payload.profileType,
      };
    }),

  setAccessToken: (accessToken, expectedGeneration) =>
    set((state) =>
      state.sessionGeneration === expectedGeneration ? { accessToken } : state,
    ),

  setActiveContext: (activeContext) =>
    set((state) => ({
      activeContext,
      sessionGeneration: state.sessionGeneration + 1,
    })),

  setProfileState: (requiresProfileSetup, profileType) =>
    set(() => ({
      requiresProfileSetup,
      profileType,
    })),

  setPendingOtpChallenge: (pendingOtpChallenge) =>
    set(() => ({
      pendingOtpChallenge,
    })),

  clearSession: async () => {
    set((state) => ({
      accessToken: null,
      user: null,
      roles: [],
      activeContext: null,
      requiresProfileSetup: false,
      profileType: null,
      pendingOtpChallenge: null,
      sessionGeneration: state.sessionGeneration + 1,
    }));
    queryClient.clear();
    await tokenStorage.clearRefreshToken();
  },
}));
