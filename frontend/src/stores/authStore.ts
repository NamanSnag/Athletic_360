import { queryClient } from '@/lib/queryClient';
import { tokenStorage } from '@/lib/tokenStorage';
import { create } from 'zustand';

export interface ActiveRoleContext {
  role: string;
  organizationId: string | null;
  organizationName: string | null;
}

export interface SessionUser {
  id: string;
  displayName: string;
}

interface AuthState {
  accessToken: string | null;
  user: SessionUser | null;
  activeContext: ActiveRoleContext | null;
  sessionGeneration: number;
  setSession: (payload: {
    accessToken: string;
    user: SessionUser;
    activeContext?: ActiveRoleContext | null;
  }) => void;
  setActiveContext: (context: ActiveRoleContext) => void;
  clearSession: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  user: null,
  activeContext: null,
  sessionGeneration: 0,

  setSession: ({ accessToken, user, activeContext = null }) =>
    set((state) => ({
      accessToken,
      user,
      activeContext,
      sessionGeneration: state.sessionGeneration + 1,
    })),

  setActiveContext: (activeContext) =>
    set((state) => ({
      activeContext,
      sessionGeneration: state.sessionGeneration + 1,
    })),

  clearSession: async () => {
    set((state) => ({
      accessToken: null,
      user: null,
      activeContext: null,
      sessionGeneration: state.sessionGeneration + 1,
    }));
    queryClient.clear();
    await tokenStorage.clearRefreshToken();
  },
}));
