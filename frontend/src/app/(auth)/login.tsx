import { useRouter } from 'expo-router';
import React from 'react';
import { Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ScreenContainer } from '@/components/ScreenContainer';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

export default function LoginPlaceholderScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();
  const setSession = useAuthStore((s) => s.setSession);

  const handlePreviewSession = () => {
    setSession({
      accessToken: 'phase0-preview-only',
      user: { id: 'preview', displayName: 'Pilot Preview User' },
      activeContext: {
        role: 'Platform Admin',
        organizationId: null,
        organizationName: 'Athletic_360 Pilot',
      },
    });
    router.replace('/dashboard');
  };

  return (
    <AppShell title="Sign In" subtitle="Phase 1 Auth Shell (FR-0101–FR-0108)">
      <ScreenContainer>
        <Card style={{ gap: spacing.md, maxWidth: 480 }}>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
            <Text style={[typography.h2, { color: colors.primary }]}>Account Access</Text>
            <Badge label="Phase 1 Target" variant="pending" />
          </View>
          <Text style={[typography.body, { color: colors.textSecondary }]}>
            Full registration, OTP verification, Argon2id sign-in, and multi-role context switching
            are scheduled in Phase 1 (P1.1-BE – P1.3-FE).
          </Text>
          <Button label="Preview Protected Workspace Shell" onPress={handlePreviewSession} />
        </Card>
      </ScreenContainer>
    </AppShell>
  );
}
