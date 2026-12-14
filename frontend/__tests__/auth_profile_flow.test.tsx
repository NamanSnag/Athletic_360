import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import LoginScreen from '@/app/(auth)/login';
import SignupScreen from '@/app/(auth)/signup';
import VerifyOtpScreen from '@/app/(auth)/verify-otp';
import ApprovalsScreen from '@/app/(protected)/approvals';
import ProfileScreen from '@/app/(protected)/profile';
import { OtpCountdown } from '@/components/OtpCountdown';
import { hydrateSessionOnce } from '@/lib/api';
import { queryClient } from '@/lib/queryClient';
import { useAuthStore } from '@/stores/authStore';
import { ThemeProvider } from '@/theme';

const mockPush = jest.fn();
const mockReplace = jest.fn();
const mockSecureSet = jest.fn(async () => undefined);
const mockSecureGet = jest.fn<Promise<string | null>, []>(async () => null);
const mockSecureDelete = jest.fn(async () => undefined);

jest.mock('expo-router', () => ({
  useRouter: () => ({
    push: mockPush,
    replace: mockReplace,
  }),
  usePathname: () => '/profile',
}));

jest.mock('expo-secure-store', () => ({
  getItemAsync: () => mockSecureGet(),
  setItemAsync: () => mockSecureSet(),
  deleteItemAsync: () => mockSecureDelete(),
}));

const activeQueryClients: QueryClient[] = [];
const TEST_METRICS = {
  frame: { x: 0, y: 0, width: 1280, height: 800 },
  insets: { top: 0, left: 0, right: 0, bottom: 0 },
};

async function renderWithProviders(ui: React.ReactElement) {
  const qc = new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0 },
      mutations: { retry: false, gcTime: 0 },
    },
  });
  activeQueryClients.push(qc);
  return render(
    <SafeAreaProvider initialMetrics={TEST_METRICS}>
      <QueryClientProvider client={qc}>
        <ThemeProvider>{ui}</ThemeProvider>
      </QueryClientProvider>
    </SafeAreaProvider>,
  );
}

describe('Auth, 2-Min OTP, Profile Onboarding & Hierarchical Approvals', () => {
  const originalFetch = globalThis.fetch;

  beforeEach(async () => {
    jest.clearAllMocks();
    await useAuthStore.getState().clearSession();
  });

  afterEach(async () => {
    await cleanup();
    globalThis.fetch = originalFetch;
    while (activeQueryClients.length > 0) {
      activeQueryClients.pop()?.clear();
    }
  });

  it('signs up, stores 2-minute OTP challenge in memory, verifies OTP, and routes to /profile', async () => {
    globalThis.fetch = jest.fn(async (url: string | URL | Request) => {
      const target = String(url);
      if (target.endsWith('/api/v1/auth/signup')) {
        return new Response(
          JSON.stringify({
            challenge_token: 'chal-tok-1234567890',
            purpose: 'signup_email_otp',
            expires_in_seconds: 120,
            masked_email: 'a***v@example.com',
            message: 'OTP sent',
          }),
          { status: 201 },
        );
      }
      if (target.endsWith('/api/v1/auth/verify-otp')) {
        return new Response(
          JSON.stringify({
            access_token: 'jwt-access-123',
            token_type: 'bearer',
            expires_in: 900,
            user: {
              id: 'u1',
              email: 'aarav@example.com',
              display_name: 'Aarav',
              is_email_verified: true,
              status: 'active',
            },
            roles: [],
            active_context: null,
            requires_profile_setup: true,
            profile_type: null,
            refresh_token: 'mob-refresh-123',
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ detail: 'Not found' }), { status: 404 });
    }) as jest.Mock;

    await renderWithProviders(<SignupScreen />);

    await fireEvent.changeText(screen.getByTestId('signup-name'), 'Aarav');
    await fireEvent.changeText(screen.getByTestId('signup-email'), 'aarav@example.com');
    await fireEvent.changeText(screen.getByTestId('signup-password'), 'StrongPass123');
    await fireEvent.changeText(screen.getByTestId('signup-confirm-password'), 'StrongPass123');
    await fireEvent.press(screen.getByText('Register & Send OTP'));

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith('/verify-otp');
    });
    expect(useAuthStore.getState().pendingOtpChallenge?.expiresInSeconds).toBe(120);

    await cleanup();
    await renderWithProviders(<VerifyOtpScreen />);
    expect(screen.getByText(/a\*\*\*v@example\.com/)).toBeTruthy();

    await fireEvent.changeText(screen.getByTestId('otp-code-input'), '654321');
    await fireEvent.press(screen.getByText('Verify OTP & Continue'));

    await waitFor(() => {
      expect(mockReplace).toHaveBeenCalledWith('/profile');
    });
    expect(mockSecureSet).toHaveBeenCalled();
    expect(useAuthStore.getState().accessToken).toBe('jwt-access-123');
    expect(useAuthStore.getState().pendingOtpChallenge).toBeNull();
  });

  it('marks OTP countdown expired after 2-minute window elapses', async () => {
    const onExpire = jest.fn();
    await render(
      <ThemeProvider>
        <OtpCountdown
          issuedAtMs={Date.now() - 125_000}
          expiresInSeconds={120}
          onExpireChange={onExpire}
        />
      </ThemeProvider>,
    );
    expect(screen.getByText('Expired (00:00)')).toBeTruthy();
    expect(onExpire).toHaveBeenCalledWith(true);
  });

  it('logs in directly with email and password, stores JWT in store, and routes to /profile', async () => {
    globalThis.fetch = jest.fn(async () =>
      new Response(
        JSON.stringify({
          access_token: 'jwt-login-123',
          token_type: 'bearer',
          expires_in: 900,
          user: {
            id: 'u-login',
            email: 'user@example.com',
            display_name: 'Riya',
            is_email_verified: true,
            status: 'active',
          },
          roles: [],
          active_context: null,
          requires_profile_setup: true,
          profile_type: null,
          refresh_token: 'mob-refresh-login',
        }),
        { status: 200 },
      ),
    ) as jest.Mock;

    await renderWithProviders(<LoginScreen />);
    await fireEvent.changeText(screen.getByTestId('login-email'), 'user@example.com');
    await fireEvent.changeText(screen.getByTestId('login-password'), 'StrongPass123');
    await fireEvent.press(screen.getByRole('button', { name: 'Sign In' }));

    await waitFor(() => {
      expect(mockReplace).toHaveBeenCalledWith('/profile');
    });
    expect(mockPush).not.toHaveBeenCalledWith('/verify-otp');
    expect(mockSecureSet).toHaveBeenCalled();
    expect(useAuthStore.getState().accessToken).toBe('jwt-login-123');
    expect(useAuthStore.getState().user?.displayName).toBe('Riya');
  });

  it('restores persistent JWT session across app reload via refresh token', async () => {
    mockSecureGet.mockResolvedValueOnce('stored-refresh-token');
    globalThis.fetch = jest.fn(async (url: string | URL | Request) => {
      const target = String(url);
      if (target.endsWith('/api/v1/auth/refresh')) {
        return new Response(
          JSON.stringify({
            access_token: 'jwt-restored-123',
            token_type: 'bearer',
            expires_in: 900,
            refresh_token: 'rotated-refresh-token',
          }),
          { status: 200 },
        );
      }
      if (target.endsWith('/api/v1/auth/me')) {
        return new Response(
          JSON.stringify({
            user: {
              id: 'u-restored',
              email: 'riya@example.com',
              display_name: 'Riya',
              is_email_verified: true,
              status: 'active',
            },
            roles: [],
            active_context: null,
            requires_profile_setup: false,
            profile_type: 'player',
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({}), { status: 404 });
    }) as jest.Mock;

    const restored = await hydrateSessionOnce();
    expect(restored).toBe(true);
    expect(useAuthStore.getState().accessToken).toBe('jwt-restored-123');
    expect(useAuthStore.getState().user?.email).toBe('riya@example.com');
    expect(mockSecureSet).toHaveBeenCalled();
  });

  it('renders Rollball player fields and switches Association hierarchy approver labels', async () => {
    useAuthStore.getState().setSession({
      accessToken: 'jwt-1',
      user: { id: 'u1', displayName: 'Aarav', email: 'aarav@example.com' },
      requiresProfileSetup: true,
    });

    globalThis.fetch = jest.fn(async (url: string | URL | Request) => {
      const target = String(url);
      if (target.endsWith('/api/v1/directory/states')) {
        return new Response(
          JSON.stringify([
            { id: 'state-mh', country_code: 'IN', code: 'MH', name: 'Maharashtra' },
          ]),
          { status: 200 },
        );
      }
      if (target.endsWith('/api/v1/profiles/me')) {
        return new Response(
          JSON.stringify({ player_profile: null, coach_profile: null, organizations: [] }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify([]), { status: 200 });
    }) as jest.Mock;

    await renderWithProviders(<ProfileScreen />);

    await waitFor(() => {
      expect(screen.getByTestId('player-height')).toBeTruthy();
    });
    expect(screen.getByTestId('player-weight')).toBeTruthy();
    expect(screen.getByTestId('side-lefty')).toBeTruthy();
    expect(screen.getByTestId('side-righty')).toBeTruthy();
    expect(screen.getByTestId('pos-forward')).toBeTruthy();
    expect(screen.getByTestId('pos-goalie')).toBeTruthy();
    expect(screen.getByTestId('pos-defender')).toBeTruthy();
    expect(screen.getByTestId('pos-snatcher')).toBeTruthy();

    await fireEvent.press(screen.getByTestId('role-tab-association'));
    expect(screen.getByText('Approving STATE Association')).toBeTruthy();
  });

  it('clears queryClient on cross-user setSession and submits player profile with feedback preserved', async () => {
    queryClient.setQueryData(['profiles', 'me', 'u1'], { old: true });
    useAuthStore.getState().setSession({
      accessToken: 'jwt-u1',
      user: { id: 'u1', displayName: 'User One', email: 'u1@example.com' },
    });
    useAuthStore.getState().setSession({
      accessToken: 'jwt-u2',
      user: { id: 'u2', displayName: 'User Two', email: 'u2@example.com' },
    });
    expect(queryClient.getQueryData(['profiles', 'me', 'u1'])).toBeUndefined();

    const fetchMock = jest.fn(async (url: string | URL | Request, init?: RequestInit) => {
      const target = String(url);
      if (target.endsWith('/api/v1/directory/states')) {
        return new Response(
          JSON.stringify([{ id: 'state-mh', country_code: 'IN', code: 'MH', name: 'Maharashtra' }]),
          { status: 200 },
        );
      }
      if (target.endsWith('/api/v1/directory/organizations?state_id=state-mh')) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (target.endsWith('/api/v1/profiles/me')) {
        return new Response(
          JSON.stringify({ player_profile: null, coach_profile: null, organizations: [] }),
          { status: 200 },
        );
      }
      if (target.endsWith('/api/v1/profiles/player') && init?.method === 'PUT') {
        return new Response(
          JSON.stringify({
            id: 'p-1',
            user_id: 'u2',
            full_name: 'User Two',
            date_of_birth: '2000-01-01',
            gender: 'male',
            phone: null,
            height_cm: 175,
            weight_kg: 68,
            dominant_side: 'lefty',
            playing_positions: ['forward', 'goalie'],
            primary_position: 'forward',
            jersey_number: 9,
            bio: null,
            is_minor: false,
            guardian_name: null,
            guardian_consent: false,
            state_id: 'state-mh',
            state_name: 'Maharashtra',
            approver_org_id: null,
            approver_label: 'Platform Super Admin',
            verification_status: 'pending',
            rejection_reason: null,
            reviewed_at: null,
            created_at: '2026-12-11T00:00:00Z',
          }),
          { status: 200 },
        );
      }
      if (target.endsWith('/api/v1/auth/me')) {
        return new Response(
          JSON.stringify({
            user: {
              id: 'u2',
              email: 'u2@example.com',
              display_name: 'User Two',
              is_email_verified: true,
              status: 'active',
            },
            roles: [],
            active_context: null,
            requires_profile_setup: false,
            profile_type: 'player',
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });
    globalThis.fetch = fetchMock as jest.Mock;

    await renderWithProviders(<ProfileScreen />);

    await waitFor(() => {
      expect(screen.getByTestId('player-height')).toBeTruthy();
    });

    await fireEvent.changeText(screen.getByTestId('player-dob'), '2000-01-01');
    await fireEvent.changeText(screen.getByTestId('player-height'), '175');
    await fireEvent.changeText(screen.getByTestId('player-weight'), '68');
    await fireEvent.changeText(screen.getByTestId('player-jersey'), 'abc');
    await fireEvent.press(screen.getByTestId('side-lefty'));
    await fireEvent.press(screen.getByTestId('pos-goalie'));
    await fireEvent.press(screen.getByTestId('player-state-select'));
    await fireEvent.press(screen.getByText('Maharashtra'));
    await fireEvent.press(screen.getByText('Submit Player Profile'));

    expect(screen.getByTestId('profile-error')).toBeTruthy();

    await fireEvent.changeText(screen.getByTestId('player-jersey'), '9');
    await fireEvent.press(screen.getByText('Submit Player Profile'));

    await waitFor(() => {
      expect(screen.getByTestId('profile-success')).toBeTruthy();
    });
  });

  it('loads approvals queue and submits organization approval and rejection decisions', async () => {
    useAuthStore.getState().setSession({
      accessToken: 'jwt-admin',
      user: { id: 'admin-1', displayName: 'Super Admin' },
      roles: [
        {
          role: 'Super Admin',
          roleCode: 'super_admin',
          organizationId: null,
          organizationName: null,
        },
      ],
    });

    const fetchMock = jest.fn(async (url: string | URL | Request) => {
      const target = String(url);
      if (target.includes('/api/v1/approvals/queue')) {
        return new Response(
          JSON.stringify({
            organizations: [
              {
                id: 'org-1',
                name: 'Pune Rollball Club',
                org_type_code: 'club',
                org_type_name: 'Club / Academy',
                state_id: 'state-mh',
                state_name: 'Maharashtra',
                parent_org_id: 'state-org-1',
                approver_label: 'Maharashtra Rollball Association (State Association)',
                registration_number: null,
                city: 'Pune',
                contact_email: 'pune@club.in',
                contact_phone: null,
                verification_status: 'pending',
                rejection_reason: null,
                reviewed_at: null,
                created_at: '2026-12-11T00:00:00Z',
              },
            ],
            players: [],
            coaches: [],
          }),
          { status: 200 },
        );
      }
      if (target.endsWith('/api/v1/approvals/organizations/org-1/decision')) {
        return new Response(
          JSON.stringify({
            target_type: 'organization',
            target_id: 'org-1',
            verification_status: 'verified',
            reason: null,
            reviewed_at: '2026-12-11T01:00:00Z',
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });
    globalThis.fetch = fetchMock as jest.Mock;

    await renderWithProviders(<ApprovalsScreen />);

    await waitFor(() => {
      expect(screen.getByText('Pune Rollball Club')).toBeTruthy();
    });

    await fireEvent.press(screen.getByText('Approve'));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining('/api/v1/approvals/organizations/org-1/decision'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({ decision: 'approved' }),
        }),
      );
    });

    await fireEvent.press(screen.getByText('Reject'));
    await fireEvent.changeText(
      screen.getByPlaceholderText('Explain why this application is rejected'),
      'Missing registration proof',
    );
    await fireEvent.press(screen.getByText('Confirm Rejection'));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining('/api/v1/approvals/organizations/org-1/decision'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            decision: 'rejected',
            reason: 'Missing registration proof',
          }),
        }),
      );
    });
  });
});
