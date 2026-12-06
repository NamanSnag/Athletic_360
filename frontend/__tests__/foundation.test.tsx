import { render, screen } from '@testing-library/react-native';
import React from 'react';

import { Badge } from '@/components/Badge';
import { createApiClient } from '@/lib/apiClient';
import { useAuthStore } from '@/stores/authStore';
import { colors, spacing, theme, ThemeProvider } from '@/theme';

describe('Athletic_360 Frontend Foundation', () => {
  beforeEach(async () => {
    await useAuthStore.getState().clearSession();
  });

  it('provides unified navy/teal theme tokens', () => {
    expect(colors.primary).toBe('#0F2942');
    expect(colors.accent).toBe('#0D9488');
    expect(theme.spacing).toEqual(spacing);
  });

  it('renders verification status badges cleanly', async () => {
    await render(
      <ThemeProvider>
        <Badge label="Verified" variant="verified" />
      </ThemeProvider>,
    );
    expect(screen.getByText('Verified')).toBeTruthy();
  });

  it('increments sessionGeneration and clears user on clearSession', async () => {
    const initialGen = useAuthStore.getState().sessionGeneration;
    useAuthStore.getState().setSession({
      accessToken: 'tok-1',
      user: { id: 'u1', displayName: 'Asha' },
      activeContext: { role: 'Player', organizationId: null, organizationName: null },
    });
    expect(useAuthStore.getState().sessionGeneration).toBe(initialGen + 1);
    expect(useAuthStore.getState().accessToken).toBe('tok-1');

    await useAuthStore.getState().clearSession();
    expect(useAuthStore.getState().accessToken).toBeNull();
    expect(useAuthStore.getState().user).toBeNull();
    expect(useAuthStore.getState().sessionGeneration).toBe(initialGen + 2);
  });

  it('deduplicates concurrent 401 token refreshes with single-flight lock', async () => {
    let refreshCalls = 0;
    let currentToken = 'expired-token';
    const generation = 1;

    const originalFetch = globalThis.fetch;
    globalThis.fetch = jest.fn(async (_url: string | URL | Request, init?: RequestInit) => {
      const authHeader = new Headers(init?.headers).get('Authorization');
      if (authHeader === 'Bearer fresh-token') {
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }
      return new Response(JSON.stringify({ code: 'unauthorized', message: 'Expired' }), {
        status: 401,
      });
    }) as jest.Mock;

    try {
      const client = createApiClient({
        getAccessToken: () => currentToken,
        getGeneration: () => generation,
        refreshAccessToken: async () => {
          refreshCalls += 1;
          await new Promise((resolve) => setTimeout(resolve, 20));
          currentToken = 'fresh-token';
          return currentToken;
        },
        onUnauthorized: async () => {},
      });

      const [res1, res2] = await Promise.all([
        client.request<{ ok: boolean }>('/api/v1/sports'),
        client.request<{ ok: boolean }>('/api/v1/sports'),
      ]);

      expect(res1.ok).toBe(true);
      expect(res2.ok).toBe(true);
      expect(refreshCalls).toBe(1);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });
});
